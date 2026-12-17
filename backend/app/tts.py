"""Async neural voiceover synthesis with rate-limit guard, retries, fallback TTS, and SRT export."""

from __future__ import annotations

import asyncio
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import edge_tts

from app.schemas import WordTiming

# Serialize edge-tts WebSocket requests so Microsoft does not drop burst concurrent streams
_TTS_SEMAPHORE = asyncio.Semaphore(1)
_FALLBACK_VOICES = ("en-US-AriaNeural", "en-US-GuyNeural")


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


_TTS_TRANSLATION = str.maketrans({
    "\u2014": ", ",
    "\u2013": ", ",
    "\u2018": "'",
    "\u2019": "'",
    "\u201c": '"',
    "\u201d": '"',
    "\u2026": "...",
})


def _clean_tts_text(text: str) -> str:
    return " ".join(text.translate(_TTS_TRANSLATION).strip().split())


def _distribute_words_evenly(text: str, duration: float) -> list[WordTiming]:
    words = [w for w in re.split(r"\s+", text.strip()) if w]
    if not words or duration <= 0:
        return []
    step = duration / len(words)
    return [
        WordTiming(text=w, start=round(i * step, 3), end=round((i + 1) * step, 3))
        for i, w in enumerate(words)
    ]


async def _attempt_edge_tts(clean_text: str, voice: str, output_mp3: Path) -> list[WordTiming]:
    communicate = edge_tts.Communicate(clean_text, voice, boundary="WordBoundary")
    timings: list[WordTiming] = []
    audio_bytes = 0

    with open(output_mp3, "wb") as audio_file:
        async for chunk in communicate.stream():
            ctype = chunk.get("type")
            if ctype == "audio":
                data = chunk["data"]
                audio_file.write(data)
                audio_bytes += len(data)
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

    if audio_bytes == 0:
        raise RuntimeError(f"Empty audio stream from edge-tts ({voice})")
    return timings


def _offline_tts_fallback(clean_text: str, output_mp3: Path) -> None:
    """Cross-platform offline TTS fallback (Windows SpeechSynthesizer or Linux espeak-ng)."""
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
        wav_path = Path(tmp.name)
    try:
        if sys.platform == "win32":
            escaped = clean_text.replace("'", "''")
            ps_script = (
                "Add-Type -AssemblyName System.Speech; "
                "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
                "$s.Rate = 1; "
                f"$s.SetOutputToWaveFile('{wav_path}'); "
                f"$s.Speak('{escaped}'); "
                "$s.Dispose()"
            )
            subprocess.run(
                ["powershell", "-NoProfile", "-Command", ps_script],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        elif shutil.which("espeak-ng"):
            subprocess.run(
                ["espeak-ng", "-s", "160", "-w", str(wav_path), clean_text],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        else:
            raise RuntimeError("No offline TTS engine (espeak-ng) available on this host")

        subprocess.run(
            ["ffmpeg", "-y", "-i", str(wav_path), "-b:a", "192k", str(output_mp3)],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    finally:
        wav_path.unlink(missing_ok=True)


async def synthesize_scene_audio(
    text: str,
    voice: str,
    output_mp3: Path,
) -> tuple[float, list[WordTiming]]:
    """Synthesize MP3 narration with serialized queue, retries, and fallback voices."""
    output_mp3.parent.mkdir(parents=True, exist_ok=True)
    clean_text = _clean_tts_text(text)

    candidate_voices = [voice, *[v for v in _FALLBACK_VOICES if v != voice]]
    timings: list[WordTiming] = []
    succeeded = False
    last_err: Exception | None = None

    async with _TTS_SEMAPHORE:
        for v_idx, cand_voice in enumerate(candidate_voices):
            attempts = 3 if v_idx == 0 else 1
            for attempt in range(attempts):
                try:
                    timings = await _attempt_edge_tts(clean_text, cand_voice, output_mp3)
                    succeeded = True
                    await asyncio.sleep(0.15)
                    break
                except Exception as exc:
                    last_err = exc
                    output_mp3.unlink(missing_ok=True)
                    await asyncio.sleep(0.6 * (attempt + 1))
            if succeeded:
                break

    if not succeeded:
        try:
            await asyncio.to_thread(_offline_tts_fallback, clean_text, output_mp3)
            succeeded = True
        except Exception as sapi_err:
            raise RuntimeError(f"TTS failed ({last_err}; offline fallback: {sapi_err})") from last_err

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
