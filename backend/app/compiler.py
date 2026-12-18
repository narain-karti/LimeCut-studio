"""Low-RAM per-scene MoviePy 2.x composer + tight RGBA blitter + single-pass FFmpeg mastering."""

from __future__ import annotations

import gc
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Optional

import numpy as np
from PIL import Image
from moviepy import VideoClip, VideoFileClip, vfx

from app.audio_mix import assemble_scenes_and_master, build_sfx_bus, mix_timed_tracks
from app.config import IS_LOW_MEM, get_target_dimensions
from app.image_prep import extract_poster_frame
from app.motion_fx import (
    build_scene_caption_overlays,
    render_chapter_pill_png,
    render_cinema_hud_png,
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
    """Pre-decoded uint8 RGBA overlay positioned on a scene canvas (4x less RAM than float32)."""

    rgb: np.ndarray    # (oh, ow, 3) uint8
    alpha: np.ndarray  # (oh, ow, 1) uint8
    x: int
    y: int
    w: int
    h: int
    start: float
    end: float
    fade_in: float = 0.0
    fade_out: float = 0.0
    slide_x: int = 0
    slide_y: int = 0


def _load_overlay_span(
    png_path: Path,
    canvas_size: tuple[int, int],
    pos: tuple[str | int, int],
    start: float,
    end: float,
    fade_in: float = 0.0,
    fade_out: float = 0.0,
    slide_x: int = 0,
    slide_y: int = 0,
) -> _OverlaySpan:
    cw, ch = canvas_size
    with Image.open(png_path) as im:
        rgba = np.asarray(im.convert("RGBA"), dtype=np.uint8)
    oh, ow = rgba.shape[:2]
    px = (cw - ow) // 2 if pos[0] == "center" else int(pos[0])
    py = int(pos[1])
    px = max(0, min(cw - ow, px))
    py = max(0, min(ch - oh, py))
    return _OverlaySpan(
        rgb=rgba[:, :, :3].copy(),
        alpha=rgba[:, :, 3:4].copy(),
        x=px,
        y=py,
        w=ow,
        h=oh,
        start=start,
        end=end,
        fade_in=fade_in,
        fade_out=fade_out,
        slide_x=slide_x,
        slide_y=slide_y,
    )


def _blit_overlays(frame: np.ndarray, t: float, overlays: list[_OverlaySpan]) -> np.ndarray:
    """Alpha-blend active overlays with smooth cubic ease-out slide-in within canvas bounds."""
    out: np.ndarray | None = None
    fh, fw = frame.shape[:2]
    for ov in overlays:
        if not (ov.start <= t <= ov.end):
            continue
        opacity = 1.0
        slide_prog = 0.0
        if ov.fade_in > 0 and (t - ov.start) < ov.fade_in:
            u = max(0.0, (t - ov.start) / ov.fade_in)
            opacity *= u
            slide_prog = (1.0 - u) ** 3
        if ov.fade_out > 0 and (ov.end - t) < ov.fade_out:
            u = max(0.0, (ov.end - t) / ov.fade_out)
            opacity *= u
        if opacity <= 0.01:
            continue

        dx = int(round(ov.x + ov.slide_x * slide_prog))
        dy = int(round(ov.y + ov.slide_y * slide_prog))
        x0, y0 = max(0, dx), max(0, dy)
        x1, y1 = min(fw, dx + ov.w), min(fh, dy + ov.h)
        if x1 <= x0 or y1 <= y0:
            continue
        sx0, sy0 = x0 - dx, y0 - dy
        sx1, sy1 = sx0 + (x1 - x0), sy0 + (y1 - y0)

        if out is None:
            out = frame.copy()
        a = (ov.alpha[sy0:sy1, sx0:sx1].astype(np.float32) / 255.0) * opacity
        roi = out[y0:y1, x0:x1].astype(np.float32)
        blended = roi * (1.0 - a) + ov.rgb[sy0:sy1, sx0:sx1].astype(np.float32) * a
        out[y0:y1, x0:x1] = np.clip(blended, 0, 255).astype(np.uint8)
    return out if out is not None else frame


def _ease_in_out(t: float) -> float:
    return t * t * (3.0 - 2.0 * t)


def _normalize_stock_video_ffmpeg(
    raw_video: Path,
    norm_video: Path,
    target_size: tuple[int, int],
    duration: float,
    clip_start_sec: float = 0.0,
    fps: int = 24,
    high_spec: bool = False,
) -> Path:
    """Pre-scale, cover-crop, grade, loop if shorter, and lock to target FPS via FFmpeg."""
    tw, th = target_size
    vf = f"scale={tw}:{th}:force_original_aspect_ratio=increase:flags=lanczos,crop={tw}:{th},fps={fps}"
    if high_spec:
        vf += ",eq=contrast=1.07:saturation=1.14:brightness=-0.01,unsharp=5:5:0.45:3:3:0.0"

    seek_args = ["-ss", f"{clip_start_sec:.3f}"] if clip_start_sec > 0.0 else []
    enc_args = (
        ["-preset", "medium", "-crf", "16", "-profile:v", "high"]
        if high_spec
        else ["-preset", "ultrafast", "-threads", "1", "-crf", "18"]
    )
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-stream_loop",
            "-1",
            *seek_args,
            "-i",
            str(raw_video),
            "-t",
            f"{duration:.3f}",
            "-vf",
            vf,
            "-an",
            "-c:v",
            "libx264",
            *enc_args,
            "-pix_fmt",
            "yuv420p",
            str(norm_video),
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    return norm_video


def _render_single_scene_mp4(
    asset: PreparedSceneAsset,
    target_size: tuple[int, int],
    scene_dur: float,
    overlays: list[_OverlaySpan],
    fade_black: bool,
    fx_dir: Path,
    out_scene_mp4: Path,
    fps: int = 24,
    high_spec: bool = False,
) -> None:
    """Render one scene via MoviePy 2.x and immediately release all PIL/video RAM."""
    tw, th = target_size
    scrim_start = int(th * 0.65)
    scrim_mult = np.linspace(1.0, 0.56, th - scrim_start, dtype=np.float32)[:, None, None]

    opened_clips: list = []
    pil_source: Image.Image | None = None
    norm_mp4: Path | None = None

    try:
        if asset.is_video:
            norm_mp4 = _normalize_stock_video_ffmpeg(
                asset.visual_path,
                fx_dir / f"norm_s{asset.spec.scene_number}.mp4",
                target_size,
                scene_dur,
                clip_start_sec=asset.spec.clip_start_sec,
                fps=fps,
                high_spec=high_spec,
            )
            vclip = VideoFileClip(str(norm_mp4)).without_audio()
            opened_clips.append(vclip)

            def make_frame(t: float) -> np.ndarray:
                frame = vclip.get_frame(min(t, max(0.0, (vclip.duration or scene_dur) - 0.04))).copy()
                frame[scrim_start:] = (frame[scrim_start:].astype(np.float32) * scrim_mult).astype(np.uint8)
                return _blit_overlays(frame, t, overlays)

            scene_clip = VideoClip(make_frame, duration=scene_dur).with_fps(fps)
        else:
            pil_source = Image.open(asset.visual_path).convert("RGB")
            bw, bh = pil_source.size
            motion = asset.spec.camera_motion
            resample_mode = Image.Resampling.BICUBIC if high_spec else Image.Resampling.BILINEAR

            def make_kb_frame(t: float) -> np.ndarray:
                assert pil_source is not None
                p = _ease_in_out(min(1.0, max(0.0, t / max(scene_dur, 0.01))))
                if motion == "zoom_in":
                    scale = 1.0 - 0.11 * p
                    cw, ch = bw * scale, bh * scale
                    x0, y0 = (bw - cw) * 0.5, (bh - ch) * 0.5
                elif motion == "zoom_out":
                    scale = 0.89 + 0.11 * p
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

                cropped = pil_source.transform(
                    (tw, th),
                    Image.Transform.EXTENT,
                    (x0, y0, x0 + cw, y0 + ch),
                    resample=resample_mode,
                )
                return _blit_overlays(np.asarray(cropped), t, overlays)

            scene_clip = VideoClip(make_kb_frame, duration=scene_dur).with_fps(fps)

        opened_clips.append(scene_clip)
        if fade_black:
            scene_clip = scene_clip.with_effects([vfx.FadeIn(0.22), vfx.FadeOut(0.22)])
            opened_clips.append(scene_clip)

        scene_clip.write_videofile(
            str(out_scene_mp4),
            fps=fps,
            codec="libx264",
            preset="medium" if high_spec else "ultrafast",
            threads=4 if high_spec else 1,
            audio=False,
            ffmpeg_params=(
                ["-pix_fmt", "yuv420p", "-crf", "16", "-profile:v", "high"]
                if high_spec
                else ["-pix_fmt", "yuv420p", "-crf", "18", "-threads", "1"]
            ),
            logger=None,
        )
    finally:
        for clip in reversed(opened_clips):
            try:
                clip.close()
            except Exception:
                pass
        if pil_source is not None:
            try:
                pil_source.close()
            except Exception:
                pass
        if norm_mp4 is not None:
            norm_mp4.unlink(missing_ok=True)
        gc.collect()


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
    """Assemble scenes sequentially (low RAM), then xfade + master audio in two low-RAM FFmpeg passes."""
    target_size = get_target_dimensions(options.aspect_ratio, options.quality)
    tw, th = target_size
    scale = max(0.55, min(tw, th) / 720.0)
    margin = max(14, int(round(28 * scale)))
    fx_dir = workspace_dir / "fx"
    fx_dir.mkdir(parents=True, exist_ok=True)
    fps = options.fps
    high_spec = (options.quality == "1080p" or options.vfx_boost or fps > 24) and not IS_LOW_MEM

    hud_png: Path | None = None
    if options.vfx_boost and options.motion_preset != "clean_cinema":
        hud_png = render_cinema_hud_png(target_size, fx_dir / "cinema_hud.png", badge_text=f"{options.quality} · {fps}FPS")

    overlap = 0.35 if options.transition in ("crossfade", "slide", "cinema_mix") else 0.0
    tail_pad = 0.42 if overlap > 0 else 0.25

    scene_mp4s: list[Path] = []
    scene_durations: list[float] = []
    total_scenes = len(scene_assets)

    try:
        for idx, asset in enumerate(scene_assets):
            scene_dur = round(asset.audio_duration + tail_pad, 3)
            scene_durations.append(scene_dur)
            if progress_cb:
                progress_cb(f"Encoding scene {idx + 1}/{total_scenes} ({scene_dur:.1f}s)...")

            overlays: list[_OverlaySpan] = []

            if hud_png is not None:
                overlays.append(
                    _load_overlay_span(hud_png, target_size, (0, 0), start=0.0, end=scene_dur)
                )

            if idx == 0 and options.motion_preset in ("kinetic_shorts", "minimal_editorial"):
                title_png = render_title_card_png(storyboard.title, target_size, fx_dir / "title_card.png")
                title_end = min(scene_dur - 0.15, 2.85)
                overlays.append(
                    _load_overlay_span(
                        title_png,
                        target_size,
                        ("center", int(th * 0.14)),
                        start=0.12,
                        end=title_end,
                        fade_in=0.28,
                        fade_out=0.28,
                        slide_y=int(round(28 * scale)),
                    )
                )

            if options.motion_preset != "clean_cinema" and asset.spec.chapter_label:
                chap_png = render_chapter_pill_png(
                    asset.spec.scene_number,
                    asset.spec.chapter_label,
                    target_size,
                    fx_dir / f"chap_{asset.spec.scene_number}.png",
                )
                chap_start = 0.10 if idx > 0 else 0.28
                chap_end = min(scene_dur - 0.15, chap_start + 2.5)
                overlays.append(
                    _load_overlay_span(
                        chap_png,
                        target_size,
                        (margin, margin),
                        start=chap_start,
                        end=chap_end,
                        fade_in=0.24,
                        fade_out=0.22,
                        slide_x=-int(round(36 * scale)),
                    )
                )

            if asset.spec.callout_stat and options.motion_preset in ("kinetic_shorts", "minimal_editorial"):
                stat_png = render_stat_callout_png(
                    asset.spec.callout_stat,
                    asset.spec.callout_label,
                    target_size,
                    fx_dir / f"stat_{asset.spec.scene_number}.png",
                )
                with Image.open(stat_png) as st_im:
                    stat_w = st_im.width
                stat_start = min(0.55, scene_dur * 0.20)
                stat_end = min(scene_dur - 0.15, stat_start + 2.6)
                stat_y = int(th * (0.36 if idx == 0 else 0.24))
                overlays.append(
                    _load_overlay_span(
                        stat_png,
                        target_size,
                        (tw - stat_w - margin, stat_y),
                        start=stat_start,
                        end=stat_end,
                        fade_in=0.26,
                        fade_out=0.24,
                        slide_x=int(round(36 * scale)),
                    )
                )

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

            scene_mp4 = fx_dir / f"scene_{asset.spec.scene_number}_comp.mp4"
            _render_single_scene_mp4(
                asset=asset,
                target_size=target_size,
                scene_dur=scene_dur,
                overlays=overlays,
                fade_black=(options.transition == "fade_black"),
                fx_dir=fx_dir,
                out_scene_mp4=scene_mp4,
                fps=fps,
                high_spec=high_spec,
            )
            scene_mp4s.append(scene_mp4)
            overlays.clear()
            gc.collect()

        scene_offsets: list[float] = []
        cursor = 0.0
        for idx, dur in enumerate(scene_durations):
            scene_offsets.append(cursor)
            cursor += dur - (overlap if overlap > 0 and idx < len(scene_durations) - 1 else 0.0)
        total_duration = round(
            sum(scene_durations) - overlap * max(0, len(scene_durations) - 1),
            3,
        )

        if progress_cb:
            progress_cb("Joining transitions & mastering ducked BGM + SFX...")

        narration_wav = workspace_dir / "narration_full.wav"
        mix_timed_tracks(
            [(a.audio_path, off, 1.0) for a, off in zip(scene_assets, scene_offsets)],
            total_duration,
            narration_wav,
        )

        sfx_wav = build_sfx_bus(
            cut_timestamps=scene_offsets[1:],
            total_duration=total_duration,
            sfx_enabled=options.sfx_enabled,
            out_wav=workspace_dir / "sfx_bus.wav",
        )

        assemble_scenes_and_master(
            scene_mp4s=scene_mp4s,
            scene_durations=scene_durations,
            transition=options.transition,
            overlap=overlap,
            target_size=target_size,
            show_progress_bar=(options.motion_preset != "clean_cinema"),
            narration_wav=narration_wav,
            bgm_path=bgm_path,
            sfx_wav=sfx_wav,
            total_duration=total_duration,
            bgm_volume=options.bgm_volume,
            final_mp4=out_mp4,
            fps=fps,
            high_spec=high_spec,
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
            "fps": fps,
            "file_size_bytes": out_mp4.stat().st_size,
        }
    finally:
        for p in scene_mp4s:
            p.unlink(missing_ok=True)
        gc.collect()
