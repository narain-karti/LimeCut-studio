"""Procedural Pillow RGBA motion graphics overlays (proportionally scaled across 480p and 720p)."""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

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


def _scale_factor(canvas_size: tuple[int, int]) -> float:
    return max(0.55, min(canvas_size) / 720.0)


def _sc(val: int | float, s: float, minimum: int = 1) -> int:
    return max(minimum, int(round(val * s)))


def _add_drop_shadow(card: Image.Image, s: float, glow_rgba: tuple[int, int, int, int] = (0, 0, 0, 130)) -> Image.Image:
    """Wrap an RGBA card in a soft blurred outer shadow/glow canvas."""
    pad = _sc(14, s, 6)
    blur = max(2.0, 6.0 * s)
    canvas = Image.new("RGBA", (card.width + pad * 2, card.height + pad * 2), (0, 0, 0, 0))
    silhouette = Image.new("RGBA", card.size, glow_rgba)
    silhouette.putalpha(card.getchannel("A"))
    canvas.paste(silhouette, (pad, pad + _sc(3, s, 1)))
    canvas = canvas.filter(ImageFilter.GaussianBlur(radius=blur))
    canvas.alpha_composite(card, (pad, pad))
    return canvas


def render_cinema_hud_png(
    canvas_size: tuple[int, int],
    out_png: Path,
    badge_text: str = "1080P · MASTER",
) -> Path:
    """Render minimal translucent viewfinder corner brackets and micro telemetry badge."""
    w, h = canvas_size
    s = _scale_factor(canvas_size)
    margin = _sc(24, s, 12)
    arm = _sc(24, s, 12)
    lw = max(1, _sc(2, s, 1))
    bracket = (255, 255, 255, 90)

    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Top-right & bottom brackets (leave top-left clean for chapter pill)
    corners = [
        [(w - margin - arm, margin), (w - margin, margin), (w - margin, margin + arm)],
        [(margin, h - margin - arm), (margin, h - margin), (margin + arm, h - margin)],
        [(w - margin - arm, h - margin), (w - margin, h - margin), (w - margin, h - margin - arm)],
    ]
    for pts in corners:
        draw.line(pts, fill=bracket, width=lw, joint="curve")

    font = _load_font("medium", _sc(13, s, 9))
    txt = badge_text.strip().upper()[:20]
    tb = draw.textbbox((0, 0), txt, font=font)
    tw_txt, th_txt = tb[2] - tb[0], tb[3] - tb[1]
    pad_x, pad_y = _sc(12, s, 6), _sc(6, s, 3)
    dot_r = _sc(4, s, 2)
    pw = pad_x * 2 + dot_r * 2 + _sc(8, s, 4) + tw_txt
    ph = th_txt + pad_y * 2 + _sc(2, s, 1)
    bx = w - margin - pw - _sc(10, s, 4)
    by = margin + _sc(6, s, 3)
    draw.rounded_rectangle([bx, by, bx + pw, by + ph], radius=ph // 2, fill=(14, 15, 14, 155), outline=(255, 255, 255, 38), width=1)
    cy = by + ph // 2
    draw.ellipse([bx + pad_x, cy - dot_r, bx + pad_x + dot_r * 2, cy + dot_r], fill=LIME)
    draw.text((bx + pad_x + dot_r * 2 + _sc(7, s, 4), by + pad_y - 1), txt, font=font, fill=MUTED_WHITE)

    out_png.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_png, format="PNG")
    return out_png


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
    s = _scale_factor(canvas_size)
    is_portrait = h > w
    font_size = _sc(42 if not is_portrait else 38, s, 18)
    font = _load_font("extrabold", font_size)

    max_text_w = int(w * (0.64 if not is_portrait else 0.76))
    dummy = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    lines = _wrap_text(dummy, title.strip().upper(), font, max_text_w)

    line_h = int(font_size * 1.24)
    text_block_h = len(lines) * line_h
    text_w = max((dummy.textbbox((0, 0), ln, font=font)[2] for ln in lines), default=_sc(200, s))

    pad_x = _sc(34, s)
    pad_y = _sc(22, s)
    bar_w = _sc(8, s, 4)
    gap = _sc(18, s)
    box_w = min(w - _sc(64, s), text_w + pad_x * 2 + bar_w + gap)
    box_h = text_block_h + pad_y * 2

    img = Image.new("RGBA", (box_w, box_h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle(
        [0, 0, box_w - 1, box_h - 1],
        radius=_sc(22, s, 10),
        fill=GLASS_DARK,
        outline=(255, 255, 255, 36),
        width=max(1, _sc(2, s)),
    )
    bar_x = pad_x - _sc(8, s)
    draw.rounded_rectangle([bar_x, pad_y, bar_x + bar_w, box_h - pad_y], radius=_sc(4, s, 2), fill=LIME)

    tx = bar_x + bar_w + gap
    ty = pad_y - 2
    for ln in lines:
        draw.text((tx, ty), ln, font=font, fill=WHITE)
        ty += line_h

    out_png.parent.mkdir(parents=True, exist_ok=True)
    _add_drop_shadow(img, s, (0, 0, 0, 145)).save(out_png, format="PNG")
    return out_png


def render_chapter_pill_png(
    scene_number: int,
    label: str,
    canvas_size: tuple[int, int],
    out_png: Path,
) -> Path:
    """Render a compact top-left chapter badge: [01] LABEL."""
    w, h = canvas_size
    s = _scale_factor(canvas_size)
    is_portrait = h > w
    num_font = _load_font("extrabold", _sc(18 if not is_portrait else 17, s, 11))
    lbl_font = _load_font("bold", _sc(18 if not is_portrait else 17, s, 11))

    clean_lbl = (label or f"SCENE {scene_number:02d}").strip().upper()[:24]
    num_txt = f"{scene_number:02d}"

    dummy = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    lbl_bbox = dummy.textbbox((0, 0), clean_lbl, font=lbl_font)
    lbl_w = lbl_bbox[2] - lbl_bbox[0]

    circle_d = _sc(32, s, 20)
    pill_h = _sc(46, s, 28)
    pill_w = _sc(14, s) + circle_d + _sc(12, s) + lbl_w + _sc(20, s)
    img = Image.new("RGBA", (pill_w, pill_h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    draw.rounded_rectangle(
        [0, 0, pill_w - 1, pill_h - 1],
        radius=pill_h // 2,
        fill=GLASS_DARK,
        outline=(255, 255, 255, 32),
        width=1,
    )
    cx, cy = _sc(8, s), (pill_h - circle_d) // 2
    draw.ellipse([cx, cy, cx + circle_d, cy + circle_d], fill=LIME)

    nb = draw.textbbox((0, 0), num_txt, font=num_font)
    draw.text(
        (cx + (circle_d - (nb[2] - nb[0])) // 2, cy + (circle_d - (nb[3] - nb[1])) // 2 - 1),
        num_txt,
        font=num_font,
        fill=INK,
    )
    draw.text(
        (cx + circle_d + _sc(12, s), (pill_h - (lbl_bbox[3] - lbl_bbox[1])) // 2 - 1),
        clean_lbl,
        font=lbl_font,
        fill=WHITE,
    )

    out_png.parent.mkdir(parents=True, exist_ok=True)
    _add_drop_shadow(img, s, (0, 0, 0, 145)).save(out_png, format="PNG")
    return out_png


def render_stat_callout_png(
    stat_value: str,
    stat_label: str | None,
    canvas_size: tuple[int, int],
    out_png: Path,
) -> Path:
    """Render a frosted-glass metric badge inspired by the reference counter band."""
    s = _scale_factor(canvas_size)
    stat_font = _load_font("extrabold", _sc(42, s, 20))
    lbl_font = _load_font("medium", _sc(16, s, 10))

    val_txt = stat_value.strip()[:16]
    lbl_txt = (stat_label or "KEY METRIC").strip().upper()[:24]

    dummy = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    vb = dummy.textbbox((0, 0), val_txt, font=stat_font)
    lb = dummy.textbbox((0, 0), lbl_txt, font=lbl_font)

    pad_x = _sc(24, s)
    box_w = max(_sc(170, s), max(vb[2] - vb[0], lb[2] - lb[0]) + pad_x * 2)
    box_h = (vb[3] - vb[1]) + (lb[3] - lb[1]) + _sc(46, s)

    img = Image.new("RGBA", (box_w, box_h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle(
        [0, 0, box_w - 1, box_h - 1],
        radius=_sc(20, s, 10),
        fill=GLASS_DARK,
        outline=(193, 242, 97, 150),
        width=max(1, _sc(2, s)),
    )
    draw.text((pad_x, _sc(16, s)), val_txt, font=stat_font, fill=LIME)
    draw.text((pad_x, _sc(24, s) + (vb[3] - vb[1]) + _sc(6, s)), lbl_txt, font=lbl_font, fill=MUTED_WHITE)

    out_png.parent.mkdir(parents=True, exist_ok=True)
    _add_drop_shadow(img, s, (0, 0, 0, 145)).save(out_png, format="PNG")
    return out_png


def build_scene_caption_overlays(
    timings: list[WordTiming],
    canvas_size: tuple[int, int],
    motion_preset: MotionPreset,
    scene_duration: float,
    out_dir: Path,
    scene_number: int,
) -> list[tuple[Path, float, float]]:
    """Pre-render word-highlighted kinetic caption PNG spans for a single scene."""
    out_dir.mkdir(parents=True, exist_ok=True)
    w, h = canvas_size
    s = _scale_factor(canvas_size)
    is_portrait = h > w
    font_size = _sc(34 if not is_portrait else 32, s, 18)
    font = _load_font("extrabold" if motion_preset == "kinetic_shorts" else "bold", font_size)

    lines = group_words_into_caption_lines(timings, max_words_per_line=4 if not is_portrait else 3)
    overlays: list[tuple[Path, float, float]] = []
    dummy = ImageDraw.Draw(Image.new("RGBA", (10, 10)))

    span_idx = 0
    for line in lines:
        words: list[WordTiming] = line["words"]
        if not words:
            continue

        space_w = int(font_size * 0.34)
        word_widths = [
            dummy.textbbox((0, 0), wt.text, font=font)[2] - dummy.textbbox((0, 0), wt.text, font=font)[0]
            for wt in words
        ]
        total_txt_w = sum(word_widths) + space_w * (len(words) - 1)
        pill_pad_x = _sc(26, s)
        pill_pad_y = _sc(14, s)
        box_w = min(w - _sc(48, s), total_txt_w + pill_pad_x * 2)
        box_h = font_size + pill_pad_y * 2 + _sc(12, s)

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
            draw.rounded_rectangle([0, 0, box_w - 1, box_h - 1], radius=_sc(22, s, 10), fill=GLASS_SOFT)

            cur_x = (box_w - total_txt_w) // 2
            text_y = (box_h - font_size) // 2 - _sc(4, s)

            for idx, wt in enumerate(words):
                ww = word_widths[idx]
                if idx == active_i and motion_preset == "kinetic_shorts":
                    pad_hl = _sc(8, s)
                    draw.rounded_rectangle(
                        [cur_x - pad_hl, text_y - 2, cur_x + ww + pad_hl, text_y + font_size + _sc(5, s)],
                        radius=_sc(10, s, 5),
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
