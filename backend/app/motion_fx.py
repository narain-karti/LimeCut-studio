"""Procedural Pillow RGBA motion graphics overlays (zero ImageMagick dependency)."""

from __future__ import annotations

from pathlib import Path
from typing import Iterable

from PIL import Image, ImageDraw, ImageFont

from app.config import FONTS_DIR
from app.schemas import MotionPreset, WordTiming
from app.tts import group_words_into_caption_lines

LIME = (193, 242, 97, 255)
INK = (14, 15, 14, 255)
WHITE = (255, 255, 255, 255)
MUTED_WHITE = (224, 228, 232, 255)
GLASS_DARK = (18, 20, 18, 218)
GLASS_SOFT = (24, 26, 24, 185)
SHADOW = (0, 0, 0, 165)


def _load_font(weight: str, size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    filename = {
        "medium": "PlusJakartaSans-Medium.ttf",
        "bold": "PlusJakartaSans-Bold.ttf",
        "extrabold": "PlusJakartaSans-ExtraBold.ttf",
    }.get(weight, "PlusJakartaSans-Bold.ttf")
    font_path = FONTS_DIR / filename
    if font_path.exists():
        return ImageFont.truetype(str(font_path), size=size)
    return ImageFont.load_default()


def _wrap_text(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.ImageFont, max_width: int) -> list[str]:
    words = text.split()
    lines: list[str] = []
    cur: list[str] = []
    for word in words:
        trial = " ".join([*cur, word])
        bbox = draw.textbbox((0, 0), trial, font=font)
        if cur and (bbox[2] - bbox[0]) > max_width:
            lines.append(" ".join(cur))
            cur = [word]
        else:
            cur.append(word)
    if cur:
        lines.append(" ".join(cur))
    return lines or [text]


def render_title_card_png(
    title: str,
    canvas_size: tuple[int, int],
    out_png: Path,
) -> Path:
    """Render an opening hook title banner PNG with lime accent bar."""
    w, h = canvas_size
    is_portrait = h > w
    font_size = 42 if not is_portrait else 38
    font = _load_font("extrabold", font_size)

    max_text_w = int(w * (0.64 if not is_portrait else 0.76))
    dummy = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    lines = _wrap_text(dummy, title.strip().upper(), font, max_text_w)

    line_h = int(font_size * 1.24)
    text_block_h = len(lines) * line_h
    text_w = max((dummy.textbbox((0, 0), ln, font=font)[2] for ln in lines), default=200)

    pad_x = 34
    pad_y = 22
    bar_w = 8
    gap = 18
    box_w = min(w - 64, text_w + pad_x * 2 + bar_w + gap)
    box_h = text_block_h + pad_y * 2

    img = Image.new("RGBA", (box_w, box_h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle([0, 0, box_w - 1, box_h - 1], radius=22, fill=GLASS_DARK, outline=(255, 255, 255, 36), width=2)
    draw.rounded_rectangle([pad_x - 8, pad_y, pad_x - 8 + bar_w, box_h - pad_y], radius=4, fill=LIME)

    tx = pad_x + bar_w + gap - 8
    ty = pad_y - 2
    for ln in lines:
        draw.text((tx, ty), ln, font=font, fill=WHITE)
        ty += line_h

    out_png.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_png, format="PNG")
    return out_png


def render_chapter_pill_png(
    scene_number: int,
    label: str,
    canvas_size: tuple[int, int],
    out_png: Path,
) -> Path:
    """Render a compact top-left chapter badge: [01] LABEL."""
    w, h = canvas_size
    is_portrait = h > w
    num_font = _load_font("extrabold", 18 if not is_portrait else 17)
    lbl_font = _load_font("bold", 18 if not is_portrait else 17)

    clean_lbl = (label or f"SCENE {scene_number:02d}").strip().upper()[:24]
    num_txt = f"{scene_number:02d}"

    dummy = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    lbl_bbox = dummy.textbbox((0, 0), clean_lbl, font=lbl_font)
    lbl_w = lbl_bbox[2] - lbl_bbox[0]

    circle_d = 32
    pill_h = 46
    pill_w = 14 + circle_d + 12 + lbl_w + 20
    img = Image.new("RGBA", (pill_w, pill_h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    draw.rounded_rectangle([0, 0, pill_w - 1, pill_h - 1], radius=pill_h // 2, fill=GLASS_DARK, outline=(255, 255, 255, 32), width=1)
    cx, cy = 8, (pill_h - circle_d) // 2
    draw.ellipse([cx, cy, cx + circle_d, cy + circle_d], fill=LIME)

    nb = draw.textbbox((0, 0), num_txt, font=num_font)
    draw.text(
        (cx + (circle_d - (nb[2] - nb[0])) // 2, cy + (circle_d - (nb[3] - nb[1])) // 2 - 2),
        num_txt,
        font=num_font,
        fill=INK,
    )
    draw.text((cx + circle_d + 12, (pill_h - (lbl_bbox[3] - lbl_bbox[1])) // 2 - 2), clean_lbl, font=lbl_font, fill=WHITE)

    out_png.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_png, format="PNG")
    return out_png


def render_stat_callout_png(
    stat_value: str,
    stat_label: str | None,
    canvas_size: tuple[int, int],
    out_png: Path,
) -> Path:
    """Render a frosted-glass metric badge inspired by the reference counter band."""
    stat_font = _load_font("extrabold", 42)
    lbl_font = _load_font("medium", 16)

    val_txt = stat_value.strip()[:16]
    lbl_txt = (stat_label or "KEY METRIC").strip().upper()[:24]

    dummy = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    vb = dummy.textbbox((0, 0), val_txt, font=stat_font)
    lb = dummy.textbbox((0, 0), lbl_txt, font=lbl_font)

    box_w = max(170, max(vb[2] - vb[0], lb[2] - lb[0]) + 48)
    box_h = (vb[3] - vb[1]) + (lb[3] - lb[1]) + 46

    img = Image.new("RGBA", (box_w, box_h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle([0, 0, box_w - 1, box_h - 1], radius=20, fill=GLASS_DARK, outline=(193, 242, 97, 150), width=2)
    draw.text((24, 16), val_txt, font=stat_font, fill=LIME)
    draw.text((24, 24 + (vb[3] - vb[1]) + 6), lbl_txt, font=lbl_font, fill=MUTED_WHITE)

    out_png.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_png, format="PNG")
    return out_png


def render_progress_bar_png(canvas_width: int, out_png: Path, height: int = 5) -> Path:
    """Render a solid lime bar strip slid across the bottom edge of the full video."""
    img = Image.new("RGBA", (canvas_width, height), LIME)
    out_png.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_png, format="PNG")
    return out_png


def build_scene_caption_overlays(
    timings: list[WordTiming],
    canvas_size: tuple[int, int],
    motion_preset: MotionPreset,
    scene_duration: float,
    out_dir: Path,
    scene_number: int,
) -> list[tuple[Path, float, float]]:
    """Pre-render word-highlighted kinetic caption PNG spans for a single scene.

    Returns list of (png_path, start_sec, end_sec) relative to scene start.
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    w, h = canvas_size
    is_portrait = h > w
    font_size = 34 if not is_portrait else 32
    font = _load_font("extrabold" if motion_preset == "kinetic_shorts" else "bold", font_size)

    lines = group_words_into_caption_lines(timings, max_words_per_line=4 if not is_portrait else 3)
    overlays: list[tuple[Path, float, float]] = []
    dummy = ImageDraw.Draw(Image.new("RGBA", (10, 10)))

    span_idx = 0
    for line in lines:
        words: list[WordTiming] = line["words"]
        if not words:
            continue

        # Measure horizontal token layout once per phrase
        space_w = int(font_size * 0.34)
        word_widths = [
            dummy.textbbox((0, 0), wt.text, font=font)[2] - dummy.textbbox((0, 0), wt.text, font=font)[0]
            for wt in words
        ]
        total_txt_w = sum(word_widths) + space_w * (len(words) - 1)
        pill_pad_x = 26
        pill_pad_y = 14
        box_w = min(w - 48, total_txt_w + pill_pad_x * 2)
        box_h = font_size + pill_pad_y * 2 + 12

        for active_i, active_word in enumerate(words):
            span_start = max(0.0, active_word.start)
            if active_i < len(words) - 1:
                span_end = min(scene_duration, max(span_start + 0.05, words[active_i + 1].start))
            else:
                span_end = min(scene_duration, max(span_start + 0.08, line["end"]))
            if span_end <= span_start:
                continue

            img = Image.new("RGBA", (box_w, box_h), (0, 0, 0, 0))
            draw = ImageDraw.Draw(img)
            draw.rounded_rectangle([0, 0, box_w - 1, box_h - 1], radius=22, fill=GLASS_SOFT)

            cur_x = (box_w - total_txt_w) // 2
            text_y = (box_h - font_size) // 2 - 4

            for idx, wt in enumerate(words):
                ww = word_widths[idx]
                if idx == active_i and motion_preset == "kinetic_shorts":
                    # Highlight spoken word inside rounded lime pill
                    draw.rounded_rectangle(
                        [cur_x - 8, text_y - 3, cur_x + ww + 8, text_y + font_size + 5],
                        radius=10,
                        fill=LIME,
                    )
                    draw.text((cur_x, text_y), wt.text, font=font, fill=INK)
                elif idx == active_i:
                    draw.text((cur_x + 1, text_y + 2), wt.text, font=font, fill=SHADOW)
                    draw.text((cur_x, text_y), wt.text, font=font, fill=LIME)
                else:
                    draw.text((cur_x + 1, text_y + 2), wt.text, font=font, fill=SHADOW)
                    draw.text((cur_x, text_y), wt.text, font=font, fill=WHITE)
                cur_x += ww + space_w

            png_path = out_dir / f"cap_s{scene_number}_{span_idx:03d}.png"
            img.save(png_path, format="PNG")
            overlays.append((png_path, span_start, span_end))
            span_idx += 1

    return overlays
