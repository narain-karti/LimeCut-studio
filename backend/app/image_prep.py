"""Image normalization, subtle color grading, bottom scrim, and poster extraction."""

from __future__ import annotations

import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageOps


def _apply_grade_and_scrim(img: Image.Image) -> Image.Image:
    """Apply subtle film contrast/saturation, soft vignette, and bottom caption scrim."""
    graded = ImageEnhance.Contrast(img).enhance(1.06)
    graded = ImageEnhance.Color(graded).enhance(1.05)

    w, h = graded.size
    arr = np.asarray(graded, dtype=np.float32)

    # Radial vignette (gentle darkening near corners)
    y_norm = np.linspace(-1.0, 1.0, h)[:, None]
    x_norm = np.linspace(-1.0, 1.0, w)[None, :]
    radius_sq = np.clip((x_norm ** 2 + y_norm ** 2) * 0.5, 0.0, 1.0)
    vignette = 1.0 - 0.18 * (radius_sq ** 1.6)
    arr *= vignette[:, :, None]

    # Bottom gradient scrim over lower 34% so white/lime captions always stay crisp
    scrim = np.ones((h, 1, 1), dtype=np.float32)
    scrim_start = int(h * 0.66)
    ramp = np.linspace(0.0, 0.42, h - scrim_start, dtype=np.float32)
    scrim[scrim_start:, 0, 0] = 1.0 - ramp
    arr *= scrim

    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), mode="RGB")


def prepare_scene_image(
    src_path: Path,
    dest_path: Path,
    target_size: tuple[int, int],
    overscan: float = 1.12,
) -> Path:
    """Cover-crop and grade a scene image at overscan resolution for smooth Ken Burns."""
    dest_path.parent.mkdir(parents=True, exist_ok=True)
    out_w = int(round(target_size[0] * overscan))
    out_h = int(round(target_size[1] * overscan))

    with Image.open(src_path) as raw:
        rgb = ImageOps.exif_transpose(raw).convert("RGB")
        fitted = ImageOps.fit(rgb, (out_w, out_h), method=Image.Resampling.LANCZOS)
        graded = _apply_grade_and_scrim(fitted)
        graded.save(dest_path, format="JPEG", quality=93)
    return dest_path


def create_fallback_card(
    dest_path: Path,
    target_size: tuple[int, int],
    scene_number: int,
    label: str,
    overscan: float = 1.12,
) -> Path:
    """Generate a clean dark-graphite editorial fallback frame if all visual APIs fail."""
    dest_path.parent.mkdir(parents=True, exist_ok=True)
    out_w = int(round(target_size[0] * overscan))
    out_h = int(round(target_size[1] * overscan))

    y = np.linspace(0, 1, out_h)[:, None]
    x = np.linspace(0, 1, out_w)[None, :]
    r = (28 + 18 * (1 - y) + 12 * x).clip(0, 255)
    g = (32 + 24 * (1 - y) + 22 * (1 - x)).clip(0, 255)
    b = (30 + 18 * y).clip(0, 255)
    arr = np.stack([r, g, b], axis=2).astype(np.uint8)
    img = Image.fromarray(arr, mode="RGB")

    draw = ImageDraw.Draw(img)
    accent = (193, 242, 97)  # LimeCut #C1F261
    cx, cy = out_w // 2, out_h // 2
    draw.rounded_rectangle(
        [cx - 180, cy - 54, cx + 180, cy + 54],
        radius=24,
        outline=accent,
        width=3,
    )
    draw.ellipse([cx - 148, cy - 12, cx - 124, cy + 12], fill=accent)
    img = _apply_grade_and_scrim(img)
    img.save(dest_path, format="JPEG", quality=92)
    return dest_path


def extract_poster_frame(video_path: Path, out_jpg: Path, at_sec: float = 1.2) -> Path:
    """Extract a clean JPEG poster thumbnail from a rendered MP4 using FFmpeg."""
    out_jpg.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-ss",
            f"{at_sec:.2f}",
            "-i",
            str(video_path),
            "-frames:v",
            "1",
            "-q:v",
            "3",
            str(out_jpg),
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    return out_jpg
