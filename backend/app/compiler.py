"""Programmatic MoviePy 2.x timeline composer + FFmpeg final mastering."""

from __future__ import annotations

import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Optional

import numpy as np
from PIL import Image
from moviepy import CompositeVideoClip, ImageClip, VideoClip, VideoFileClip, concatenate_videoclips, vfx

from app.audio_mix import build_sfx_bus, master_video_audio
from app.config import ASPECT_DIMENSIONS
from app.image_prep import extract_poster_frame
from app.motion_fx import (
    build_scene_caption_overlays,
    render_chapter_pill_png,
    render_progress_bar_png,
    render_stat_callout_png,
    render_title_card_png,
)
from app.schemas import RenderOptions, SceneSpec, StoryboardDraft, WordTiming
from app.tts import write_combined_srt


@dataclass
class PreparedSceneAsset:
    """Resolved local assets for a single scene ready for timeline assembly."""

    spec: SceneSpec
    audio_path: Path
    audio_duration: float
    word_timings: list[WordTiming]
    visual_path: Path
    is_video: bool


def _ease_in_out(t: float) -> float:
    return t * t * (3.0 - 2.0 * t)


def _make_ken_burns_clip(
    image_path: Path,
    target_size: tuple[int, int],
    duration: float,
    motion: str,
) -> VideoClip:
    """Create a smooth sub-pixel Ken Burns VideoClip from an overscanned graded image."""
    w, h = target_size
    base = Image.open(image_path).convert("RGB")
    bw, bh = base.size

    def make_frame(t: float) -> np.ndarray:
        p = _ease_in_out(min(1.0, max(0.0, t / max(duration, 0.01))))
        if motion == "zoom_in":
            scale = 1.0 - 0.10 * p  # crop shrinks -> zooms in
            cw, ch = bw * scale, bh * scale
            x0, y0 = (bw - cw) * 0.5, (bh - ch) * 0.5
        elif motion == "zoom_out":
            scale = 0.90 + 0.10 * p
            cw, ch = bw * scale, bh * scale
            x0, y0 = (bw - cw) * 0.5, (bh - ch) * 0.5
        elif motion == "pan_left":
            cw, ch = bw * 0.90, bh * 0.90
            x0 = (bw - cw) * (1.0 - p)
            y0 = (bh - ch) * 0.5
        elif motion == "pan_right":
            cw, ch = bw * 0.90, bh * 0.90
            x0 = (bw - cw) * p
            y0 = (bh - ch) * 0.5
        else:
            cw, ch = bw * 0.92, bh * 0.92
            x0, y0 = (bw - cw) * 0.5, (bh - ch) * 0.5

        cropped = base.transform(
            (w, h),
            Image.Transform.EXTENT,
            (x0, y0, x0 + cw, y0 + ch),
            resample=Image.Resampling.BILINEAR,
        )
        return np.asarray(cropped)

    clip = VideoClip(make_frame, duration=duration).with_fps(24)
    # Keep reference so caller can close underlying PIL image when done
    clip._pil_source = base  # type: ignore[attr-defined]
    return clip


def _make_scrim_png(target_size: tuple[int, int], out_png: Path) -> Path:
    """Create a reusable transparent bottom gradient scrim for stock video clips."""
    w, h = target_size
    arr = np.zeros((h, w, 4), dtype=np.uint8)
    start = int(h * 0.65)
    alpha = np.linspace(0, 115, h - start, dtype=np.uint8)[:, None]
    arr[start:, :, 3] = alpha
    Image.fromarray(arr, mode="RGBA").save(out_png, format="PNG")
    return out_png


def _prepare_stock_video_clip(
    video_path: Path,
    target_size: tuple[int, int],
    duration: float,
    scrim_png: Path,
    opened_clips: list,
) -> VideoClip:
    """Normalize stock video to target aspect/size, strip audio, loop/trim to exact duration."""
    tw, th = target_size
    raw = VideoFileClip(str(video_path)).without_audio()
    opened_clips.append(raw)

    if raw.duration and raw.duration < duration:
        clip = raw.with_effects([vfx.Loop(duration=duration)])
    else:
        clip = raw.subclipped(0, duration)

    # Cover-scale to target dimensions then center-crop
    scale = max(tw / clip.w, th / clip.h)
    resized = clip.resized(scale)
    cropped = resized.cropped(
        x_center=resized.w / 2,
        y_center=resized.h / 2,
        width=tw,
        height=th,
    )
    scrim = ImageClip(str(scrim_png)).with_duration(duration)
    opened_clips.extend([resized, cropped, scrim])
    comp = CompositeVideoClip([cropped, scrim], size=(tw, th)).with_duration(duration)
    opened_clips.append(comp)
    return comp


def _build_narration_wav(
    scene_assets: list[PreparedSceneAsset],
    scene_offsets: list[float],
    total_duration: float,
    out_wav: Path,
) -> Path:
    """Place each scene's narration MP3 at its exact timeline offset using FFmpeg."""
    inputs = ["-f", "lavfi", "-t", f"{total_duration:.3f}", "-i", "anullsrc=r=44100:cl=stereo"]
    filters: list[str] = []
    mix_labels = ["[0:a]"]

    for idx, (asset, offset) in enumerate(zip(scene_assets, scene_offsets), start=1):
        inputs.extend(["-i", str(asset.audio_path)])
        delay_ms = max(0, int(round(offset * 1000)))
        filters.append(
            f"[{idx}:a]aformat=sample_rates=44100:channel_layouts=stereo,"
            f"adelay={delay_ms}|{delay_ms}[vo{idx}]"
        )
        mix_labels.append(f"[vo{idx}]")

    filter_complex = (
        ";".join(filters)
        + f";{''.join(mix_labels)}amix=inputs={len(mix_labels)}:duration=first:normalize=0[out]"
    )
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            *inputs,
            "-filter_complex",
            filter_complex,
            "-map",
            "[out]",
            "-ar",
            "44100",
            "-ac",
            "2",
            str(out_wav),
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    return out_wav


def compile_video(
    storyboard: StoryboardDraft,
    scene_assets: list[PreparedSceneAsset],
    options: RenderOptions,
    workspace_dir: Path,
    out_mp4: Path,
    out_srt: Optional[Path],
    out_poster: Path,
    bgm_path: Optional[Path],
    progress_cb: Optional[Callable[[str], None]] = None,
) -> dict:
    """Assemble scenes, motion graphics, captions, transitions, and mastered audio into MP4."""
    target_size = ASPECT_DIMENSIONS[options.aspect_ratio]
    tw, th = target_size
    fx_dir = workspace_dir / "fx"
    fx_dir.mkdir(parents=True, exist_ok=True)

    overlap = 0.35 if options.transition in ("crossfade", "slide") else 0.0
    tail_pad = 0.42 if overlap > 0 else 0.25

    opened_clips: list = []
    pil_sources: list[Image.Image] = []

    try:
        scrim_png = _make_scrim_png(target_size, fx_dir / "scrim.png")
        scene_clips: list = []
        scene_durations: list[float] = []

        for idx, asset in enumerate(scene_assets):
            scene_dur = round(asset.audio_duration + tail_pad, 3)
            scene_durations.append(scene_dur)
            if progress_cb:
                progress_cb(f"Composing scene {asset.spec.scene_number} motion layers ({scene_dur:.1f}s)")

            if asset.is_video:
                base_clip = _prepare_stock_video_clip(
                    asset.visual_path, target_size, scene_dur, scrim_png, opened_clips
                )
            else:
                base_clip = _make_ken_burns_clip(
                    asset.visual_path, target_size, scene_dur, asset.spec.camera_motion
                )
                opened_clips.append(base_clip)
                if hasattr(base_clip, "_pil_source"):
                    pil_sources.append(base_clip._pil_source)  # type: ignore[attr-defined]

            layers: list = [base_clip]

            # 1. Opening Hook Title Card on Scene 1
            if idx == 0 and options.motion_preset in ("kinetic_shorts", "minimal_editorial"):
                title_png = render_title_card_png(storyboard.title, target_size, fx_dir / "title_card.png")
                title_dur = min(2.6, max(1.2, scene_dur - 0.3))
                title_clip = (
                    ImageClip(str(title_png))
                    .with_start(0.15)
                    .with_duration(title_dur)
                    .with_position(("center", int(th * 0.14)))
                    .with_effects([vfx.CrossFadeIn(0.25), vfx.CrossFadeOut(0.3)])
                )
                opened_clips.append(title_clip)
                layers.append(title_clip)

            # 2. Top-left Chapter Pill
            if options.motion_preset != "clean_cinema" and asset.spec.chapter_label:
                chap_png = render_chapter_pill_png(
                    asset.spec.scene_number,
                    asset.spec.chapter_label,
                    target_size,
                    fx_dir / f"chap_{asset.spec.scene_number}.png",
                )
                chap_dur = min(2.5, max(1.1, scene_dur - 0.3))
                chap_clip = (
                    ImageClip(str(chap_png))
                    .with_start(0.12 if idx > 0 else 0.35)
                    .with_duration(chap_dur)
                    .with_position((28, 28))
                    .with_effects([vfx.CrossFadeIn(0.2), vfx.CrossFadeOut(0.25)])
                )
                opened_clips.append(chap_clip)
                layers.append(chap_clip)

            # 3. Dynamic Stat Callout Badge
            if asset.spec.callout_stat and options.motion_preset in ("kinetic_shorts", "minimal_editorial"):
                stat_png = render_stat_callout_png(
                    asset.spec.callout_stat,
                    asset.spec.callout_label,
                    target_size,
                    fx_dir / f"stat_{asset.spec.scene_number}.png",
                )
                stat_start = min(0.6, scene_dur * 0.25)
                stat_dur = max(1.0, min(2.4, scene_dur - stat_start - 0.25))
                stat_clip = (
                    ImageClip(str(stat_png))
                    .with_start(stat_start)
                    .with_duration(stat_dur)
                    .with_position((tw - Image.open(stat_png).width - 28, int(th * 0.24)))
                    .with_effects([vfx.CrossFadeIn(0.22), vfx.CrossFadeOut(0.25)])
                )
                opened_clips.append(stat_clip)
                layers.append(stat_clip)

            # 4. Word-Highlighted Kinetic Captions
            if options.captions_enabled:
                cap_spans = build_scene_caption_overlays(
                    asset.word_timings,
                    target_size,
                    options.motion_preset,
                    scene_dur,
                    fx_dir,
                    asset.spec.scene_number,
                )
                cap_y = int(th * (0.81 if th > tw else 0.80))
                for png_path, c_start, c_end in cap_spans:
                    c_clip = (
                        ImageClip(str(png_path))
                        .with_start(c_start)
                        .with_duration(max(0.06, c_end - c_start))
                        .with_position(("center", cap_y))
                    )
                    opened_clips.append(c_clip)
                    layers.append(c_clip)

            scene_comp = CompositeVideoClip(layers, size=target_size).with_duration(scene_dur)
            if options.transition == "crossfade" and idx > 0:
                scene_comp = scene_comp.with_effects([vfx.CrossFadeIn(overlap)])
            elif options.transition == "slide" and idx > 0:
                scene_comp = scene_comp.with_effects([vfx.SlideIn(overlap, "right")])
            elif options.transition == "fade_black":
                scene_comp = scene_comp.with_effects([vfx.FadeIn(0.25), vfx.FadeOut(0.25)])

            opened_clips.append(scene_comp)
            scene_clips.append(scene_comp)

        # Compute exact global start offset of each scene on the concatenated timeline
        scene_offsets: list[float] = []
        cursor = 0.0
        for idx, dur in enumerate(scene_durations):
            scene_offsets.append(cursor)
            cursor += dur - (overlap if overlap > 0 and idx < len(scene_durations) - 1 else 0.0)

        timeline = concatenate_videoclips(
            scene_clips,
            padding=-overlap if overlap > 0 else 0,
            method="compose",
        )
        opened_clips.append(timeline)
        total_duration = float(timeline.duration)

        # 5. Global Bottom Lime Progress Bar
        if options.motion_preset != "clean_cinema":
            bar_png = render_progress_bar_png(tw, fx_dir / "progress_bar.png", height=5)
            bar_clip = (
                ImageClip(str(bar_png))
                .with_duration(total_duration)
                .with_position(lambda t: (int(-tw + tw * min(1.0, t / max(total_duration, 0.01))), th - 5))
            )
            opened_clips.append(bar_clip)
            final_visual = CompositeVideoClip([timeline, bar_clip], size=target_size).with_duration(total_duration)
            opened_clips.append(final_visual)
        else:
            final_visual = timeline

        if progress_cb:
            progress_cb("Rendering visual timeline at 24 FPS...")

        raw_mp4 = workspace_dir / "raw_visual.mp4"
        final_visual.write_videofile(
            str(raw_mp4),
            fps=24,
            codec="libx264",
            preset="fast",
            audio=False,
            ffmpeg_params=["-pix_fmt", "yuv420p"],
            logger=None,
        )

        if progress_cb:
            progress_cb("Mastering voiceover, ducked BGM, and transition SFX...")

        narration_wav = workspace_dir / "narration_full.wav"
        _build_narration_wav(scene_assets, scene_offsets, total_duration, narration_wav)

        sfx_wav = build_sfx_bus(
            cut_timestamps=scene_offsets[1:],
            total_duration=total_duration,
            sfx_enabled=options.sfx_enabled,
            out_wav=workspace_dir / "sfx_bus.wav",
        )

        master_video_audio(
            raw_video_mp4=raw_mp4,
            narration_wav=narration_wav,
            bgm_path=bgm_path,
            sfx_wav=sfx_wav,
            total_duration=total_duration,
            bgm_volume=options.bgm_volume,
            final_mp4=out_mp4,
        )

        if options.captions_enabled and out_srt is not None:
            write_combined_srt(
                [(offset, a.word_timings) for offset, a in zip(scene_offsets, scene_assets)],
                out_srt,
            )

        extract_poster_frame(out_mp4, out_poster, at_sec=min(1.2, total_duration * 0.3))

        return {
            "duration": round(total_duration, 2),
            "resolution": f"{tw}x{th}",
            "fps": 24,
            "file_size_bytes": out_mp4.stat().st_size,
        }
    finally:
        for clip in reversed(opened_clips):
            try:
                clip.close()
            except Exception:
                pass
        for im in pil_sources:
            try:
                im.close()
            except Exception:
                pass
