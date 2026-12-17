"""BGM resolution, optional Jamendo search, shared timed audio mixer, and FFmpeg mastering."""

from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Optional

import httpx

from app.config import BGM_CATALOG, BGM_DIR, JAMENDO_CLIENT_ID, SFX_DIR


def list_local_bgm() -> list[dict[str, str]]:
    """Return available bundled BGM tracks with verified file existence."""
    tracks: list[dict[str, str]] = []
    for item in BGM_CATALOG:
        if item["id"] == "none":
            tracks.append({**item, "available": "true"})
            continue
        file_path = BGM_DIR / item["file"]
        tracks.append({**item, "available": "true" if file_path.exists() else "false"})
    return tracks


async def search_jamendo_tracks(query: str, limit: int = 8) -> list[dict]:
    """Search Jamendo Creative Commons tracks that permit direct MP3 download."""
    if not JAMENDO_CLIENT_ID:
        return []
    params = {
        "client_id": JAMENDO_CLIENT_ID,
        "format": "json",
        "limit": limit,
        "search": query,
        "include": "musicinfo+licenses",
        "vocalinstrumental": "instrumental",
        "audiodl": "1",
    }
    async with httpx.AsyncClient(timeout=httpx.Timeout(12.0, connect=6.0)) as client:
        resp = await client.get("https://api.jamendo.com/v3.0/tracks/", params=params)
        resp.raise_for_status()
        payload = resp.json()

    results: list[dict] = []
    for track in payload.get("results", []):
        if not track.get("audiodownload_allowed") or not track.get("audiodownload"):
            continue
        results.append(
            {
                "id": str(track["id"]),
                "name": track.get("name", "Untitled"),
                "artist": track.get("artist_name", "Unknown Artist"),
                "duration": int(track.get("duration", 0)),
                "download_url": track["audiodownload"],
                "license": track.get("license_ccurl", "Creative Commons"),
            }
        )
    return results


async def resolve_bgm_file(
    bgm_mood: str,
    bgm_custom_path: Optional[str],
    bgm_jamendo_url: Optional[str],
    workspace_dir: Path,
) -> tuple[Optional[Path], Optional[str]]:
    """Resolve BGM track path and optional attribution string."""
    if bgm_mood == "none":
        return None, None

    if bgm_custom_path:
        custom = Path(bgm_custom_path)
        if custom.exists():
            return custom, "Music: Custom uploaded track"

    if bgm_jamendo_url:
        target = workspace_dir / "jamendo_bgm.mp3"
        async with httpx.AsyncClient(timeout=httpx.Timeout(25.0, connect=6.0), follow_redirects=True) as client:
            resp = await client.get(bgm_jamendo_url)
            resp.raise_for_status()
            target.write_bytes(resp.content)
        return target, "Music: Jamendo Creative Commons"

    candidate = BGM_DIR / f"{bgm_mood}.mp3"
    if candidate.exists():
        return candidate, None

    for mp3 in sorted(BGM_DIR.glob("*.mp3")):
        return mp3, None
    return None, None


def mix_timed_tracks(
    entries: list[tuple[Path, float, float]],
    total_duration: float,
    out_wav: Path,
) -> Path:
    """Place (audio_path, start_seconds, gain) clips on a stereo timeline WAV via FFmpeg."""
    inputs = ["-f", "lavfi", "-t", f"{total_duration:.3f}", "-i", "anullsrc=r=44100:cl=stereo"]
    filters: list[str] = []
    mix_labels = ["[0:a]"]

    for idx, (audio_path, start_sec, gain) in enumerate(entries, start=1):
        inputs.extend(["-i", str(audio_path)])
        delay_ms = max(0, int(round(start_sec * 1000)))
        vol = f",volume={gain:.3f}" if gain != 1.0 else ""
        filters.append(
            f"[{idx}:a]aformat=sample_rates=44100:channel_layouts=stereo,"
            f"adelay={delay_ms}|{delay_ms}{vol}[t{idx}]"
        )
        mix_labels.append(f"[t{idx}]")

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


def build_sfx_bus(
    cut_timestamps: list[float],
    total_duration: float,
    sfx_enabled: bool,
    out_wav: Path,
) -> Optional[Path]:
    """Generate a stereo WAV containing soft transition whooshes at scene cuts."""
    whoosh = SFX_DIR / "whoosh.wav"
    valid_cuts = [t for t in cut_timestamps if 0.25 < t < total_duration - 0.35]
    if not sfx_enabled or not whoosh.exists() or not valid_cuts:
        return None
    return mix_timed_tracks(
        [(whoosh, max(0.0, ts - 0.18), 0.38) for ts in valid_cuts],
        total_duration,
        out_wav,
    )


def assemble_scenes_and_master(
    scene_mp4s: list[Path],
    scene_durations: list[float],
    transition: str,
    overlap: float,
    target_size: tuple[int, int],
    show_progress_bar: bool,
    narration_wav: Path,
    bgm_path: Optional[Path],
    sfx_wav: Optional[Path],
    total_duration: float,
    bgm_volume: float,
    final_mp4: Path,
) -> Path:
    """Concatenate/xfade per-scene MP4s, overlay progress bar, and master ducked BGM + SFX in one FFmpeg pass."""
    final_mp4.parent.mkdir(parents=True, exist_ok=True)
    tw, th = target_size
    fade_out_start = max(0.5, total_duration - 1.4)

    cmd = ["ffmpeg", "-y"]
    for p in scene_mp4s:
        cmd.extend(["-i", str(p)])

    n_vid = len(scene_mp4s)
    vo_idx = n_vid
    cmd.extend(["-i", str(narration_wav)])
    next_idx = vo_idx + 1

    bar_idx = -1
    if show_progress_bar:
        cmd.extend(["-f", "lavfi", "-i", f"color=c=0xC1F261:s={tw}x5:r=24:d={total_duration:.3f}"])
        bar_idx = next_idx
        next_idx += 1

    bgm_idx = -1
    if bgm_path and bgm_volume > 0.0:
        cmd.extend(["-stream_loop", "-1", "-i", str(bgm_path)])
        bgm_idx = next_idx
        next_idx += 1

    sfx_idx = -1
    if sfx_wav and sfx_wav.exists():
        cmd.extend(["-i", str(sfx_wav)])
        sfx_idx = next_idx
        next_idx += 1

    filter_parts: list[str] = []

    # 1. Video concat / xfade chain
    if n_vid == 1:
        v_label = "[0:v]"
    elif overlap > 0:
        xfade_name = {"crossfade": "fade", "slide": "slideleft"}.get(transition, "fade")
        prev = "[0:v]"
        offset = scene_durations[0] - overlap
        for i in range(1, n_vid):
            out_lbl = f"[vx{i}]" if i < n_vid - 1 else "[vcat]"
            filter_parts.append(
                f"{prev}[{i}:v]xfade=transition={xfade_name}:duration={overlap:.3f}:offset={max(0.0, offset):.3f}{out_lbl}"
            )
            prev = out_lbl
            offset += scene_durations[i] - overlap
        v_label = "[vcat]"
    else:
        concat_in = "".join(f"[{i}:v]" for i in range(n_vid))
        filter_parts.append(f"{concat_in}concat=n={n_vid}:v=1:a=0[vcat]")
        v_label = "[vcat]"

    if bar_idx != -1:
        filter_parts.append(
            f"{v_label}[{bar_idx}:v]overlay=x='-w+w*(t/{max(total_duration, 0.01):.3f})':y=H-5:shortest=1[vout]"
        )
        v_map = "[vout]"
    else:
        if v_label == "[0:v]":
            v_map = "0:v:0"
        else:
            v_map = v_label

    # 2. Audio mastering (voiceover + sidechain-ducked BGM + SFX + loudnorm)
    mix_inputs: list[str] = []
    if bgm_idx != -1:
        filter_parts.append(
            f"[{bgm_idx}:a]atrim=0:{total_duration:.3f},asetpts=PTS-STARTPTS,"
            f"afade=t=in:st=0:d=0.7,afade=t=out:st={fade_out_start:.3f}:d=1.4,"
            f"volume={bgm_volume:.3f}[bgm_pre]"
        )
        filter_parts.append(
            f"[{vo_idx}:a]aformat=sample_rates=44100:channel_layouts=stereo,asplit=2[vo_sc][vo_mix]"
        )
        filter_parts.append(
            "[bgm_pre][vo_sc]sidechaincompress=threshold=0.025:ratio=5.5:attack=65:release=420[bgm_duck]"
        )
        mix_inputs.extend(["[vo_mix]", "[bgm_duck]"])
        if sfx_idx != -1:
            mix_inputs.append(f"[{sfx_idx}:a]")
    else:
        filter_parts.append(f"[{vo_idx}:a]aformat=sample_rates=44100:channel_layouts=stereo[vo_mix]")
        mix_inputs.append("[vo_mix]")
        if sfx_idx != -1:
            mix_inputs.append(f"[{sfx_idx}:a]")

    if len(mix_inputs) > 1:
        filter_parts.append(
            f"{''.join(mix_inputs)}amix=inputs={len(mix_inputs)}:duration=first:dropout_transition=0:normalize=0,"
            "loudnorm=I=-16:TP=-1.5:LRA=11[aout]"
        )
    else:
        filter_parts.append(f"{mix_inputs[0]}loudnorm=I=-16:TP=-1.5:LRA=11[aout]")

    cmd.extend(
        [
            "-filter_complex",
            ";".join(filter_parts),
            "-map",
            v_map,
            "-map",
            "[aout]",
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-threads",
            "1",
            "-crf",
            "22",
            "-pix_fmt",
            "yuv420p",
            "-r",
            "24",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-movflags",
            "+faststart",
            "-shortest",
            str(final_mp4),
        ]
    )
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    return final_mp4


def master_video_audio(
    raw_video_mp4: Path,
    narration_wav: Path,
    bgm_path: Optional[Path],
    sfx_wav: Optional[Path],
    total_duration: float,
    bgm_volume: float,
    final_mp4: Path,
) -> Path:
    """Combine rendered video with mastered voiceover, sidechain-ducked BGM, and SFX."""
    final_mp4.parent.mkdir(parents=True, exist_ok=True)
    fade_out_start = max(0.5, total_duration - 1.4)

    cmd = ["ffmpeg", "-y", "-i", str(raw_video_mp4), "-i", str(narration_wav)]
    filter_parts: list[str] = []
    mix_inputs: list[str] = []

    if bgm_path and bgm_volume > 0.0:
        cmd.extend(["-stream_loop", "-1", "-i", str(bgm_path)])
        bgm_idx = 2
        if sfx_wav and sfx_wav.exists():
            cmd.extend(["-i", str(sfx_wav)])
            sfx_idx = 3
        else:
            sfx_idx = -1

        filter_parts.append(
            f"[{bgm_idx}:a]atrim=0:{total_duration:.3f},asetpts=PTS-STARTPTS,"
            f"afade=t=in:st=0:d=0.7,afade=t=out:st={fade_out_start:.3f}:d=1.4,"
            f"volume={bgm_volume:.3f}[bgm_pre]"
        )
        filter_parts.append("[1:a]aformat=sample_rates=44100:channel_layouts=stereo,asplit=2[vo_sc][vo_mix]")
        filter_parts.append(
            "[bgm_pre][vo_sc]sidechaincompress=threshold=0.025:ratio=5.5:attack=65:release=420[bgm_duck]"
        )
        mix_inputs.extend(["[vo_mix]", "[bgm_duck]"])
        if sfx_idx != -1:
            mix_inputs.append(f"[{sfx_idx}:a]")
    else:
        filter_parts.append("[1:a]aformat=sample_rates=44100:channel_layouts=stereo[vo_mix]")
        mix_inputs.append("[vo_mix]")
        if sfx_wav and sfx_wav.exists():
            cmd.extend(["-i", str(sfx_wav)])
            mix_inputs.append("[2:a]")

    if len(mix_inputs) > 1:
        filter_parts.append(
            f"{''.join(mix_inputs)}amix=inputs={len(mix_inputs)}:duration=first:dropout_transition=0:normalize=0,"
            "loudnorm=I=-16:TP=-1.5:LRA=11[aout]"
        )
    else:
        filter_parts.append(f"{mix_inputs[0]}loudnorm=I=-16:TP=-1.5:LRA=11[aout]")

    cmd.extend(
        [
            "-filter_complex",
            ";".join(filter_parts),
            "-map",
            "0:v:0",
            "-map",
            "[aout]",
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-threads",
            "1",
            "-crf",
            "22",
            "-pix_fmt",
            "yuv420p",
            "-r",
            "24",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-movflags",
            "+faststart",
            "-shortest",
            str(final_mp4),
        ]
    )
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    return final_mp4
