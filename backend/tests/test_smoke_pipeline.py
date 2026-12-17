"""Offline smoke test verifying Pillow FX + MoviePy 2.x + FFmpeg audio mastering produce a valid MP4."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest
from PIL import Image, ImageDraw

from app.compiler import PreparedSceneAsset, compile_video
from app.image_prep import prepare_scene_image
from app.schemas import RenderOptions, SceneSpec, StoryboardDraft, WordTiming
from app.tts import probe_audio_duration


def _make_sine_mp3(out_mp3: Path, freq_hz: float, dur_sec: float) -> None:
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-f",
            "lavfi",
            "-i",
            f"sine=frequency={freq_hz}:duration={dur_sec}",
            "-c:a",
            "libmp3lame",
            "-b:a",
            "128k",
            str(out_mp3),
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )


def _make_sample_video(out_mp4: Path, dur_sec: float) -> None:
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-f",
            "lavfi",
            "-i",
            f"testsrc2=size=1280x720:rate=24:duration={dur_sec}",
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            str(out_mp4),
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )


def test_compile_hybrid_video_with_motion_fx_and_bgm(tmp_path: Path) -> None:
    img_raw = tmp_path / "scene1_raw.png"
    img = Image.new("RGB", (1400, 900), (24, 38, 46))
    draw = ImageDraw.Draw(img)
    draw.ellipse([420, 220, 980, 680], fill=(193, 242, 97))
    img.save(img_raw)

    img_prepped = prepare_scene_image(img_raw, tmp_path / "scene1_prep.jpg", (1280, 720))
    clip_raw = tmp_path / "scene2_clip.mp4"
    _make_sample_video(clip_raw, 1.8)

    audio1 = tmp_path / "s1.mp3"
    audio2 = tmp_path / "s2.mp3"
    bgm_mp3 = tmp_path / "bgm.mp3"
    _make_sine_mp3(audio1, 330.0, 2.0)
    _make_sine_mp3(audio2, 440.0, 2.0)
    _make_sine_mp3(bgm_mp3, 180.0, 5.0)

    d1 = probe_audio_duration(audio1)
    d2 = probe_audio_duration(audio2)

    storyboard = StoryboardDraft(
        title="Smoke Test Reel",
        visual_style_guide="Editorial studio dark contrast with lime accents",
        suggested_bgm_mood="lofi_curiosity",
        scenes=[
            SceneSpec(
                scene_number=1,
                narration="LimeCut builds narrated motion graphics videos automatically.",
                visual_prompt="Bold geometric lime shape on slate studio background",
                stock_query="abstract geometric",
                media_type="image",
                camera_motion="zoom_in",
                chapter_label="INTRO",
                callout_stat="24 FPS",
                callout_label="EXPORT RATE",
            ),
            SceneSpec(
                scene_number=2,
                narration="Stock clips and captions stay locked to audio.",
                visual_prompt="Dynamic color calibration test pattern",
                stock_query="motion studio",
                media_type="video",
                camera_motion="static",
                chapter_label="SYNC",
            ),
            SceneSpec(
                scene_number=3,
                narration="Ready for browser playback.",
                visual_prompt="Clean studio monitor frame",
                stock_query="video monitor",
                media_type="image",
                camera_motion="zoom_out",
                chapter_label="OUTRO",
            ),
        ],
    )

    audio3 = tmp_path / "s3.mp3"
    _make_sine_mp3(audio3, 523.25, 1.6)
    d3 = probe_audio_duration(audio3)

    assets = [
        PreparedSceneAsset(
            spec=storyboard.scenes[0],
            audio_path=audio1,
            audio_duration=d1,
            word_timings=[
                WordTiming(text="LimeCut", start=0.0, end=0.5),
                WordTiming(text="builds", start=0.5, end=0.9),
                WordTiming(text="motion", start=0.9, end=1.4),
                WordTiming(text="videos", start=1.4, end=1.9),
            ],
            visual_path=img_prepped,
            is_video=False,
        ),
        PreparedSceneAsset(
            spec=storyboard.scenes[1],
            audio_path=audio2,
            audio_duration=d2,
            word_timings=[
                WordTiming(text="Stock", start=0.0, end=0.5),
                WordTiming(text="clips", start=0.5, end=1.0),
                WordTiming(text="stay", start=1.0, end=1.4),
                WordTiming(text="locked", start=1.4, end=1.9),
            ],
            visual_path=clip_raw,
            is_video=True,
        ),
        PreparedSceneAsset(
            spec=storyboard.scenes[2],
            audio_path=audio3,
            audio_duration=d3,
            word_timings=[
                WordTiming(text="Ready", start=0.0, end=0.5),
                WordTiming(text="for", start=0.5, end=0.8),
                WordTiming(text="playback", start=0.8, end=1.5),
            ],
            visual_path=img_prepped,
            is_video=False,
        ),
    ]

    out_mp4 = tmp_path / "final.mp4"
    out_srt = tmp_path / "captions.srt"
    out_poster = tmp_path / "poster.jpg"

    meta = compile_video(
        storyboard=storyboard,
        scene_assets=assets,
        options=RenderOptions(
            aspect_ratio="16:9",
            quality="480p",
            motion_preset="kinetic_shorts",
            transition="crossfade",
            captions_enabled=True,
            bgm_mood="lofi_curiosity",
            bgm_volume=0.2,
            sfx_enabled=True,
        ),
        workspace_dir=tmp_path / "ws",
        out_mp4=out_mp4,
        out_srt=out_srt,
        out_poster=out_poster,
        bgm_path=bgm_mp3,
    )

    assert out_mp4.exists() and meta["file_size_bytes"] > 10_000
    assert out_srt.exists() and "LimeCut" in out_srt.read_text(encoding="utf-8")
    assert out_poster.exists() and out_poster.stat().st_size > 1_000

    probe = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_streams",
            "-show_format",
            "-of",
            "json",
            str(out_mp4),
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    info = json.loads(probe.stdout)
    streams = info["streams"]
    v_stream = next(s for s in streams if s["codec_type"] == "video")
    a_stream = next(s for s in streams if s["codec_type"] == "audio")

    assert v_stream["codec_name"] == "h264"
    assert v_stream["pix_fmt"] == "yuv420p"
    assert v_stream["r_frame_rate"] == "24/1"
    assert (v_stream["width"], v_stream["height"]) == (854, 480)
    assert a_stream["codec_name"] == "aac"
    assert float(info["format"]["duration"]) > 4.0
