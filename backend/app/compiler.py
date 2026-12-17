"""Programmatic MoviePy 2.x timeline composer + fast RGBA overlay blitter + FFmpeg mastering."""

from __future__ import annotations

import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Optional

import numpy as np
from PIL import Image
from moviepy import VideoClip, VideoFileClip, concatenate_videoclips, vfx

from app.audio_mix import build_sfx_bus, master_video_audio
from app.config import ASPECT_DIMENSIONS
from app.image_prep import extract_poster_frame
from app.motion_fx import (
    build_scene_caption_overlays,
    render_chapter_pill_png,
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


@dataclass
class _OverlaySpan:
    """Pre-decoded RGBA overlay positioned on a scene canvas."""

    rgb: np.ndarray    # (oh, ow, 3) float32
    alpha: np.ndarray  # (oh, ow, 1) float32 in [0, 1]
    x: int
    y: int
    w: int
    h: int
    start: float
    end: float
    fade_in: float = 0.0
    fade_out: float = 0.0


def _load_overlay_span(
    png_path: Path,
    canvas_size: tuple[int, int],
    pos: tuple[str | int, int],
    start: float,
    end: float,
    fade_in: float = 0.0,
    fade_out: float = 0.0,
) -> _OverlaySpan:
    cw, ch = canvas_size
    with Image.open(png_path) as im:
        rgba = np.asarray(im.convert("RGBA"), dtype=np.float32)
    oh, ow = rgba.shape[:2]
    px = (cw - ow) // 2 if pos[0] == "center" else int(pos[0])
    py = int(pos[1])
    px = max(0, min(cw - ow, px))
    py = max(0, min(ch - oh, py))
    return _OverlaySpan(
        rgb=rgba[:, :, :3],
        alpha=rgba[:, :, 3:4] / 255.0,
        x=px,
        y=py,
        w=ow,
        h=oh,
        start=start,
        end=end,
        fade_in=fade_in,
        fade_out=fade_out,
    )


def _blit_overlays(frame: np.ndarray, t: float, overlays: list[_OverlaySpan]) -> np.ndarray:
    """Alpha-blend only active overlays within their tight bounding boxes (fast NumPy slice)."""
    out: np.ndarray | None = None
    for ov in overlays:
        if not (ov.start <= t <= ov.end):
            continue
        opacity = 1.0
        if ov.fade_in > 0 and (t - ov.start) < ov.fade_in:
            opacity *= max(0.0, (t - ov.start) / ov.fade_in)
        if ov.fade_out > 0 and (ov.end - t) < ov.fade_out:
            opacity *= max(0.0, (ov.end - t) / ov.fade_out)
        if opacity <= 0.01:
            continue

        if out is None:
            out = frame.copy()
        a = ov.alpha if opacity >= 0.99 else (ov.alpha * opacity)
        roi = out[ov.y : ov.y + ov.h, ov.x : ov.x + ov.w].astype(np.float32)
        blended = roi * (1.0 - a) + ov.rgb * a
        out[ov.y : ov.y + ov.h, ov.x : ov.x + ov.w] = np.clip(blended, 0, 255).astype(np.uint8)
    return out if out is not None else frame


def _ease_in_out(t: float) -> float:
    return t * t * (3.0 - 2.0 * t)


def _normalize_stock_video_ffmpeg(
    raw_video: Path,
    norm_video: Path,
    target_size: tuple[int, int],
    duration: float,
) -> Path:
    """Pre-scale, cover-crop, loop if shorter, and lock to 24 FPS in fast native C via FFmpeg."""
    tw, th = target_size
    vf = f"scale={tw}:{th}:force_original_aspect_ratio=increase,crop={tw}:{th},fps=24"
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-stream_loop",
            "-1",
            "-i",
            str(raw_video),
            "-t",
            f"{duration:.3f}",
            "-vf",
            vf,
            "-an",
            "-c:v",
            "libx264",
            "-preset",
            "ultrafast",
            "-crf",
            "17",
            "-pix_fmt",
            "yuv420p",
            str(norm_video),
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    return norm_video


def _make_scene_clip(
    asset: PreparedSceneAsset,
    target_size: tuple[int, int],
    duration: float,
    overlays: list[_OverlaySpan],
    fx_dir: Path,
    opened_clips: list,
    pil_sources: list[Image.Image],
) -> VideoClip:
    """Build one flat VideoClip for a scene (Ken Burns or normalized stock video + RGBA overlays)."""
    tw, th = target_size
    scrim_start = int(th * 0.65)
    scrim_mult = np.linspace(1.0, 0.56, th - scrim_start, dtype=np.float32)[:, None, None]

    if asset.is_video:
        norm_mp4 = _normalize_stock_video_ffmpeg(
            asset.visual_path,
            fx_dir / f"norm_s{asset.spec.scene_number}.mp4",
            target_size,
            duration,
        )
        vclip = VideoFileClip(str(norm_mp4)).without_audio()
        opened_clips.append(vclip)

        def make_frame(t: float) -> np.ndarray:
            frame = vclip.get_frame(min(t, max(0.0, (vclip.duration or duration) - 0.04))).copy()
            frame[scrim_start:] = (frame[scrim_start:].astype(np.float32) * scrim_mult).astype(np.uint8)
            return _blit_overlays(frame, t, overlays)

        clip = VideoClip(make_frame, duration=duration).with_fps(24)
        opened_clips.append(clip)
        return clip

    base = Image.open(asset.visual_path).convert("RGB")
    pil_sources.append(base)
    bw, bh = base.size
    motion = asset.spec.camera_motion

    def make_kb_frame(t: float) -> np.ndarray:
        p = _ease_in_out(min(1.0, max(0.0, t / max(duration, 0.01))))
        if motion == "zoom_in":
            scale = 1.0 - 0.10 * p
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
            (tw, th),
            Image.Transform.EXTENT,
            (x0, y0, x0 + cw, y0 + ch),
            resample=Image.Resampling.BILINEAR,
        )
        return _blit_overlays(np.asarray(cropped), t, overlays)

    clip = VideoClip(make_kb_frame, duration=duration).with_fps(24)
    opened_clips.append(clip)
    return clip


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
        scene_clips: list = []
        scene_durations: list[float] = []

        for idx, asset in enumerate(scene_assets):
            scene_dur = round(asset.audio_duration + tail_pad, 3)
            scene_durations.append(scene_dur)
            if progress_cb:
                progress_cb(f"Preparing scene {asset.spec.scene_number} motion layers ({scene_dur:.1f}s)")

            overlays: list[_OverlaySpan] = []

            # 1. Opening Hook Title Card on Scene 1
            if idx == 0 and options.motion_preset in ("kinetic_shorts", "minimal_editorial"):
                title_png = render_title_card_png(storyboard.title, target_size, fx_dir / "title_card.png")
                title_end = min(scene_dur - 0.15, 2.75)
                overlays.append(
                    _load_overlay_span(
                        title_png,
                        target_size,
                        ("center", int(th * 0.14)),
                        start=0.15,
                        end=title_end,
                        fade_in=0.22,
                        fade_out=0.28,
                    )
                )

            # 2. Top-left Chapter Pill
            if options.motion_preset != "clean_cinema" and asset.spec.chapter_label:
                chap_png = render_chapter_pill_png(
                    asset.spec.scene_number,
                    asset.spec.chapter_label,
                    target_size,
                    fx_dir / f"chap_{asset.spec.scene_number}.png",
                )
                chap_start = 0.12 if idx > 0 else 0.30
                chap_end = min(scene_dur - 0.15, chap_start + 2.4)
                overlays.append(
                    _load_overlay_span(
                        chap_png,
                        target_size,
                        (28, 28),
                        start=chap_start,
                        end=chap_end,
                        fade_in=0.18,
                        fade_out=0.22,
                    )
                )

            # 3. Dynamic Stat Callout Badge
            if asset.spec.callout_stat and options.motion_preset in ("kinetic_shorts", "minimal_editorial"):
                stat_png = render_stat_callout_png(
                    asset.spec.callout_stat,
                    asset.spec.callout_label,
                    target_size,
                    fx_dir / f"stat_{asset.spec.scene_number}.png",
                )
                stat_w = Image.open(stat_png).width
                stat_start = min(0.55, scene_dur * 0.22)
                stat_end = min(scene_dur - 0.15, stat_start + 2.4)
                overlays.append(
                    _load_overlay_span(
                        stat_png,
                        target_size,
                        (tw - stat_w - 28, int(th * 0.24)),
                        start=stat_start,
                        end=stat_end,
                        fade_in=0.20,
                        fade_out=0.24,
                    )
                )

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
                    overlays.append(
                        _load_overlay_span(
                            png_path,
                            target_size,
                            ("center", cap_y),
                            start=c_start,
                            end=max(c_start + 0.06, c_end),
                        )
                    )

            scene_clip = _make_scene_clip(
                asset=asset,
                target_size=target_size,
                duration=scene_dur,
                overlays=overlays,
                fx_dir=fx_dir,
                opened_clips=opened_clips,
                pil_sources=pil_sources,
            )

            if options.transition == "crossfade" and idx > 0:
                scene_clip = scene_clip.with_effects([vfx.CrossFadeIn(overlap)])
            elif options.transition == "slide" and idx > 0:
                scene_clip = scene_clip.with_effects([vfx.SlideIn(overlap, "right")])
            elif options.transition == "fade_black":
                scene_clip = scene_clip.with_effects([vfx.FadeIn(0.22), vfx.FadeOut(0.22)])

            opened_clips.append(scene_clip)
            scene_clips.append(scene_clip)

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

        # 5. Global Bottom Lime Progress Bar (direct numpy slice)
        if options.motion_preset != "clean_cinema":
            def _with_bar(t: float) -> np.ndarray:
                frame = timeline.get_frame(t).copy()
                px = max(1, min(tw, int(round(tw * min(1.0, t / max(total_duration, 0.01))))))
                frame[-5:, :px] = (193, 242, 97)
                return frame

            final_visual = VideoClip(_with_bar, duration=total_duration).with_fps(24)
            opened_clips.append(final_visual)
        else:
            final_visual = timeline

        if progress_cb:
            progress_cb("Encoding visual timeline at 24 FPS...")

        raw_mp4 = workspace_dir / "raw_visual.mp4"
        final_visual.write_videofile(
            str(raw_mp4),
            fps=24,
            codec="libx264",
            preset="ultrafast",
            threads=4,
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
