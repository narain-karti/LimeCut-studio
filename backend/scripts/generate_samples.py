"""Generate 3 distinct original showcase MP4 videos + posters + SRT + samples/metadata.json."""

from __future__ import annotations

import asyncio
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

from app.audio_mix import resolve_bgm_file
from app.compiler import PreparedSceneAsset, compile_video
from app.config import SAMPLES_DIR, WORKSPACE_DIR
from app.schemas import RenderOptions, StoryboardRequest, VideoRecord
from app.storyboard import generate_storyboard
from app.tts import synthesize_scene_audio
from app.visuals import fetch_scene_visual

SHOWCASE_SPECS = [
    {
        "id": "sample_01_deep_sea_vents",
        "topic": "How deep-sea hydrothermal vents sustain alien ecosystems without sunlight",
        "scene_count": 4,
        "style_hint": "deep abyssal ocean documentary lighting with glowing bioluminescent accents",
        "options": RenderOptions(
            voice="en-US-AndrewMultilingualNeural",
            aspect_ratio="16:9",
            visual_mode="hybrid",
            motion_preset="kinetic_shorts",
            transition="crossfade",
            captions_enabled=True,
            bgm_mood="cinematic_ambient",
            bgm_volume=0.22,
            sfx_enabled=True,
        ),
    },
    {
        "id": "sample_02_coffee_brain_trick",
        "topic": "How caffeine tricks your brain by blocking adenosine sleep receptors",
        "scene_count": 4,
        "style_hint": "warm espresso amber editorial science illustration with crisp contrast",
        "options": RenderOptions(
            voice="en-IN-NeerjaNeural",
            aspect_ratio="9:16",
            visual_mode="ai_image",
            motion_preset="kinetic_shorts",
            transition="crossfade",
            captions_enabled=True,
            bgm_mood="lofi_curiosity",
            bgm_volume=0.24,
            sfx_enabled=True,
        ),
    },
    {
        "id": "sample_03_lost_alexandria",
        "topic": "The mystery of the Library of Alexandria and what ancient knowledge survived",
        "scene_count": 4,
        "style_hint": "warm golden sandstone ancient Mediterranean architecture, moody atmospheric light",
        "options": RenderOptions(
            voice="en-GB-RyanNeural",
            aspect_ratio="16:9",
            visual_mode="hybrid",
            motion_preset="minimal_editorial",
            transition="fade_black",
            captions_enabled=True,
            bgm_mood="warm_story",
            bgm_volume=0.20,
            sfx_enabled=True,
        ),
    },
]


async def build_one_sample(spec: dict) -> VideoRecord:
    vid_id: str = spec["id"]
    options: RenderOptions = spec["options"]
    ws = WORKSPACE_DIR / f"gen_{vid_id}"
    ws.mkdir(parents=True, exist_ok=True)

    print(f"\n=== Generating {vid_id} ===")
    sb, provider = generate_storyboard(
        StoryboardRequest(
            topic=spec["topic"],
            scene_count=spec["scene_count"],
            visual_mode=options.visual_mode,
            style_hint=spec["style_hint"],
        )
    )
    print(f"Storyboard via {provider}: {sb.title} ({len(sb.scenes)} scenes)")

    assets_dir = ws / "assets"
    assets_dir.mkdir(parents=True, exist_ok=True)
    attributions: list[str] = []

    async def _prep(scene):
        audio_path = assets_dir / f"scene_{scene.scene_number}.mp3"
        dur, timings = await synthesize_scene_audio(scene.narration, options.voice, audio_path)
        visual_path, is_video, attr = await fetch_scene_visual(
            visual_prompt=scene.visual_prompt,
            stock_query=scene.stock_query,
            visual_style_guide=sb.visual_style_guide,
            media_type=scene.media_type if options.visual_mode == "hybrid" else ("image" if options.visual_mode == "ai_image" else "video"),
            aspect_ratio=options.aspect_ratio,
            scene_number=scene.scene_number,
            out_dir=assets_dir,
        )
        attributions.append(attr)
        return PreparedSceneAsset(
            spec=scene,
            audio_path=audio_path,
            audio_duration=dur,
            word_timings=timings,
            visual_path=visual_path,
            is_video=is_video,
        )

    prepared = await asyncio.gather(*(_prep(s) for s in sb.scenes))
    prepared.sort(key=lambda a: a.spec.scene_number)

    bgm_path, _ = await resolve_bgm_file(options.bgm_mood, None, None, assets_dir)

    out_mp4 = SAMPLES_DIR / f"{vid_id}.mp4"
    out_poster = SAMPLES_DIR / f"{vid_id}.jpg"
    out_srt = SAMPLES_DIR / f"{vid_id}.srt"

    meta = compile_video(
        storyboard=sb,
        scene_assets=prepared,
        options=options,
        workspace_dir=ws,
        out_mp4=out_mp4,
        out_srt=out_srt,
        out_poster=out_poster,
        bgm_path=bgm_path,
        progress_cb=lambda msg: print(f"  [{vid_id}] {msg}"),
    )

    return VideoRecord(
        id=vid_id,
        title=sb.title,
        topic=spec["topic"],
        duration=meta["duration"],
        aspect_ratio=options.aspect_ratio,
        resolution=meta["resolution"],
        fps=meta["fps"],
        file_size_bytes=meta["file_size_bytes"],
        voice=options.voice,
        motion_preset=options.motion_preset,
        bgm_mood=options.bgm_mood,
        captions_enabled=options.captions_enabled,
        video_url=f"/media/samples/{vid_id}.mp4",
        poster_url=f"/media/samples/{vid_id}.jpg",
        srt_url=f"/media/samples/{vid_id}.srt",
        created_at=datetime.now(timezone.utc).isoformat(),
        attributions=list(dict.fromkeys(attributions)),
        storyboard=sb,
    )


async def main() -> None:
    meta_file = SAMPLES_DIR / "metadata.json"
    existing_by_id: dict[str, dict] = {}
    if meta_file.exists():
        try:
            for item in json.loads(meta_file.read_text(encoding="utf-8")):
                existing_by_id[item["id"]] = item
        except Exception:
            pass

    records: list[VideoRecord] = []
    for spec in SHOWCASE_SPECS:
        vid_id = spec["id"]
        if (SAMPLES_DIR / f"{vid_id}.mp4").exists() and vid_id in existing_by_id:
            print(f"Skipping existing verified sample {vid_id}")
            records.append(VideoRecord.model_validate(existing_by_id[vid_id]))
            continue
        rec = await build_one_sample(spec)
        records.append(rec)
        existing_by_id[vid_id] = rec.model_dump()
        meta_file.write_text(
            json.dumps(list(existing_by_id.values()), indent=2),
            encoding="utf-8",
        )

    meta_file.write_text(
        json.dumps([r.model_dump() for r in records], indent=2),
        encoding="utf-8",
    )
    print(f"\nAll 3 showcase videos saved to {SAMPLES_DIR} and indexed in {meta_file}.")


if __name__ == "__main__":
    asyncio.run(main())
