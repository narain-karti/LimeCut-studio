"""Async neural voiceover synthesis with word-level timings and combined SRT export."""

from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

import edge_tts

from app.schemas import WordTiming


def probe_audio_duration(audio_path: Path) -> float:
    """Measure exact audio duration in seconds using ffprobe."""
    cmd = [
        "ffprobe",
        "-v",
        "error",
        "-show_entries",
        "format=duration",
        "-of",
        "json",
        str(audio_path),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, check=True)
    data = json.loads(res.stdout)
    return float(data["format"]["duration"])


def _format_srt_ts(seconds: float) -> str:
    ms_total = max(0, int(round(seconds * 1000)))
    hrs, rem = divmod(ms_total, 3_600_000)
    mins, rem = divmod(rem, 60_000)
    secs, ms = divmod(rem, 1000)
    return f"{hrs:02d}:{mins:02d}:{secs:02d},{ms:03d}"


def _distribute_words_evenly(text: str, duration: float) -> list[WordTiming]:
    words = [w for w in re.split(r"\s+", text.strip()) if w]
    if not words or duration <= 0:
        return []
    step = duration / len(words)
    return [
        WordTiming(text=w, start=round(i * step, 3), end=round((i + 1) * step, 3))
        for i, w in enumerate(words)
    ]


async def synthesize_scene_audio(
    text: str,
    voice: str,
    output_mp3: Path,
) -> tuple[float, list[WordTiming]]:
    """Synthesize MP3 narration and return (duration_seconds, word_timings)."""
    output_mp3.parent.mkdir(parents=True, exist_ok=True)
    clean_text = " ".join(text.strip().split())
    communicate = edge_tts.Communicate(clean_text, voice, boundary="WordBoundary")

    timings: list[WordTiming] = []
    with open(output_mp3, "wb") as audio_file:
        async for chunk in communicate.stream():
            ctype = chunk.get("type")
            if ctype == "audio":
                audio_file.write(chunk["data"])
            elif ctype == "WordBoundary":
                word = str(chunk.get("text", "")).strip()
                if not word:
                    continue
                start_s = float(chunk.get("offset", 0)) / 10_000_000.0
                dur_s = max(0.08, float(chunk.get("duration", 0)) / 10_000_000.0)
                timings.append(
                    WordTiming(
                        text=word,
                        start=round(start_s, 3),
                        end=round(start_s + dur_s, 3),
                    )
                )

    duration = probe_audio_duration(output_mp3)
    if not timings:
        timings = _distribute_words_evenly(clean_text, duration)

    return duration, timings


def group_words_into_caption_lines(
    timings: list[WordTiming],
    max_words_per_line: int = 4,
) -> list[dict]:
    """Group word timings into crisp 3-4 word caption phrases with word spans."""
    if not timings:
        return []

    lines: list[dict] = []
    buf: list[WordTiming] = []
    for w in timings:
        buf.append(w)
        ends_clause = w.text.endswith((".", "!", "?", ",", ";", ":"))
        if len(buf) >= max_words_per_line or (ends_clause and len(buf) >= 2):
            lines.append(
                {
                    "start": buf[0].start,
                    "end": buf[-1].end,
                    "words": buf,
                }
            )
            buf = []
    if buf:
        lines.append({"start": buf[0].start, "end": buf[-1].end, "words": buf})

    # Eliminate tiny visual flicker gaps between consecutive phrases within a scene
    for idx in range(len(lines) - 1):
        if lines[idx + 1]["start"] - lines[idx]["end"] < 0.25:
            lines[idx]["end"] = lines[idx + 1]["start"]
    return lines


def write_combined_srt(
    scene_timings: list[tuple[float, list[WordTiming]]],
    out_srt: Path,
) -> None:
    """Write a global SRT subtitle file across all scenes using scene timeline offsets."""
    entries: list[str] = []
    counter = 1
    for scene_offset, words in scene_timings:
        for line in group_words_into_caption_lines(words, max_words_per_line=5):
            text = " ".join(w.text for w in line["words"])
            start = _format_srt_ts(scene_offset + line["start"])
            end = _format_srt_ts(scene_offset + line["end"])
            entries.append(f"{counter}\n{start} --> {end}\n{text}\n")
            counter += 1
    out_srt.write_text("\n".join(entries), encoding="utf-8")
