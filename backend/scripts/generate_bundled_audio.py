"""Synthesize clean, zero-copyright ambient BGM loops and a soft whoosh SFX using NumPy + FFmpeg."""

from __future__ import annotations

import subprocess
import tempfile
import wave
from pathlib import Path
import numpy as np

SR = 44100
BGM_DIR = Path(__file__).resolve().parent.parent / "assets" / "bgm"
SFX_DIR = Path(__file__).resolve().parent.parent / "assets" / "sfx"


def _write_wav_and_mp3(samples_stereo: np.ndarray, out_mp3: Path) -> None:
    peak = np.max(np.abs(samples_stereo))
    if peak > 0:
        samples_stereo = samples_stereo / peak * 0.72
    pcm = np.clip(samples_stereo * 32767.0, -32767, 32767).astype(np.int16)
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
        wav_path = Path(tmp.name)
    try:
        with wave.open(str(wav_path), "wb") as wf:
            wf.setnchannels(2)
            wf.setsampwidth(2)
            wf.setframerate(SR)
            wf.writeframes(pcm.tobytes())
        subprocess.run(
            ["ffmpeg", "-y", "-i", str(wav_path), "-b:a", "192k", str(out_mp3)],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    finally:
        wav_path.unlink(missing_ok=True)


def _pad_track(chords: list[list[float]], chord_dur: float, pulse_hz: float, bright: float) -> np.ndarray:
    total = len(chords) * chord_dur
    t = np.linspace(0, total, int(SR * total), endpoint=False)
    left = np.zeros_like(t)
    right = np.zeros_like(t)

    for idx, freqs in enumerate(chords):
        start_i = int(idx * chord_dur * SR)
        end_i = int((idx + 1) * chord_dur * SR)
        seg_t = t[start_i:end_i] - idx * chord_dur
        env = np.minimum(seg_t / 0.45, 1.0) * np.minimum((chord_dur - seg_t) / 0.45, 1.0)
        chord_l = np.zeros_like(seg_t)
        chord_r = np.zeros_like(seg_t)
        for j, f in enumerate(freqs):
            detune = 1.0 + (0.0025 if j % 2 == 0 else -0.0025)
            tone = (
                0.55 * np.sin(2 * np.pi * f * seg_t)
                + 0.25 * np.sin(2 * np.pi * f * detune * seg_t)
                + bright * np.sin(2 * np.pi * f * 2.0 * seg_t) * np.exp(-seg_t * 0.6)
            )
            pan = 0.35 if j % 2 == 0 else 0.65
            chord_l += tone * (1 - pan)
            chord_r += tone * pan
        left[start_i:end_i] += chord_l * env
        right[start_i:end_i] += chord_r * env

    if pulse_hz > 0:
        pulse = 0.85 + 0.15 * np.sin(2 * np.pi * pulse_hz * t)
        left *= pulse
        right *= pulse

    # Gentle crossfade at loop boundaries so looping is seamless
    fade_n = int(0.15 * SR)
    ramp = np.linspace(0, 1, fade_n)
    left[:fade_n] *= ramp
    right[:fade_n] *= ramp
    left[-fade_n:] *= ramp[::-1]
    right[-fade_n:] *= ramp[::-1]
    return np.stack([left, right], axis=1)


def _generate_whoosh(out_wav: Path) -> None:
    dur = 0.42
    n = int(SR * dur)
    t = np.linspace(0, dur, n, endpoint=False)
    rng = np.random.default_rng(7)
    noise = rng.normal(0, 1, n)
    # Simple moving-average lowpass sweep for soft air whoosh
    kernel = np.hanning(35)
    kernel /= kernel.sum()
    filtered = np.convolve(noise, kernel, mode="same")
    env = np.sin(np.pi * (t / dur)) ** 1.8
    swish = filtered * env * 0.35
    pcm = np.clip(np.stack([swish, swish], axis=1) * 32767.0, -32767, 32767).astype(np.int16)
    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())


def main() -> None:
    BGM_DIR.mkdir(parents=True, exist_ok=True)
    SFX_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Lo-Fi Curiosity (warm maj7 chords)
    _write_wav_and_mp3(
        _pad_track(
            [
                [174.61, 220.00, 261.63, 329.63],  # Fmaj7
                [164.81, 196.00, 246.94, 293.66],  # Em7
                [146.83, 174.61, 220.00, 261.63],  # Dm7
                [130.81, 196.00, 246.94, 329.63],  # Cmaj7
            ],
            chord_dur=4.0,
            pulse_hz=1.8,
            bright=0.14,
        ),
        BGM_DIR / "lofi_curiosity.mp3",
    )

    # 2. Cinematic Ambient (deep fifths & sus2)
    _write_wav_and_mp3(
        _pad_track(
            [
                [110.00, 164.81, 220.00, 329.63],  # Am
                [87.31, 130.81, 174.61, 261.63],   # F
                [98.00, 146.83, 196.00, 293.66],   # Gsus2
                [110.00, 164.81, 246.94, 329.63],  # Asus2
            ],
            chord_dur=4.5,
            pulse_hz=0.0,
            bright=0.06,
        ),
        BGM_DIR / "cinematic_ambient.mp3",
    )

    # 3. Upbeat Tech (bright pulsing synths)
    _write_wav_and_mp3(
        _pad_track(
            [
                [130.81, 196.00, 261.63, 392.00],  # C5
                [146.83, 220.00, 293.66, 440.00],  # Dsus
                [164.81, 246.94, 329.63, 493.88],  # Em
                [196.00, 293.66, 392.00, 587.33],  # G5
            ],
            chord_dur=3.0,
            pulse_hz=4.0,
            bright=0.22,
        ),
        BGM_DIR / "upbeat_tech.mp3",
    )

    # 4. Warm Story (soft acoustic-style progressions)
    _write_wav_and_mp3(
        _pad_track(
            [
                [196.00, 246.94, 293.66, 369.99],  # Gmaj7
                [164.81, 196.00, 246.94, 329.63],  # Em7
                [130.81, 164.81, 196.00, 293.66],  # Cadd9
                [146.83, 220.00, 293.66, 369.99],  # D6
            ],
            chord_dur=4.0,
            pulse_hz=1.2,
            bright=0.12,
        ),
        BGM_DIR / "warm_story.mp3",
    )

    _generate_whoosh(SFX_DIR / "whoosh.wav")
    print("Bundled BGM and SFX generated successfully.")


if __name__ == "__main__":
    main()
