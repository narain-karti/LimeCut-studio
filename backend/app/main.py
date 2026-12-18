"""FastAPI backend server for LimeCut Studio (REST + SSE progress streaming + production SPA serving)."""

from __future__ import annotations

import asyncio
import json
import re
import shutil
import subprocess
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal, Optional

from fastapi import FastAPI, File, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from app.audio_mix import list_local_bgm, resolve_bgm_file, search_jamendo_tracks
from app.compiler import PreparedSceneAsset, compile_video
from app.config import (
    CACHE_DIR,
    CORS_ORIGINS,
    DEFAULT_VOICES,
    JAMENDO_CLIENT_ID,
    OUTPUTS_DIR,
    ROOT_DIR,
    SAMPLES_DIR,
    WORKSPACE_DIR,
    get_health_status,
)
from app.jobs import create_job, delete_video_record, get_job, load_library, save_video_record
from app.schemas import (
    RenderRequest,
    ScenePreviewAudioRequest,
    ScenePreviewVisualRequest,
    StoryboardAPIResponse,
    StoryboardDraft,
    StoryboardRequest,
    VideoRecord,
    VoicePreviewRequest,
)
from app.storyboard import generate_storyboard
from app.tts import synthesize_scene_audio
from app.visuals import fetch_scene_visual

app = FastAPI(title="LimeCut Studio API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS or ["*"],
    allow_origin_regex=r"https://.*\.(onrender\.com|hf\.space|vercel\.app)",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Guard memory on small containers: max 2 concurrent visual downloads and 1 active render
_ASSET_SEM = asyncio.Semaphore(2)
_COMPILE_SEM = asyncio.Semaphore(1)

app.mount("/media/outputs", StaticFiles(directory=str(OUTPUTS_DIR), check_dir=False), name="outputs")
app.mount("/media/samples", StaticFiles(directory=str(SAMPLES_DIR), check_dir=False), name="samples")
app.mount("/media/workspace", StaticFiles(directory=str(WORKSPACE_DIR), check_dir=False), name="workspace")
app.mount("/media/cache", StaticFiles(directory=str(CACHE_DIR), check_dir=False), name="cache")


def _safe_slug(text: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9_-]+", "_", text).strip("_")
    return cleaned[:48] or "video"


@app.get("/healthz")
def liveness() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/health")
def health() -> dict:
    return get_health_status()


@app.get("/api/voices")
def get_voices() -> list[dict[str, str]]:
    return DEFAULT_VOICES


@app.post("/api/voices/preview")
async def preview_voice(req: VoicePreviewRequest) -> dict[str, str]:
    safe_voice = _safe_slug(req.voice)
    out_mp3 = CACHE_DIR / f"voice_preview_{safe_voice}.mp3"
    if not out_mp3.exists():
        await synthesize_scene_audio(req.text, req.voice, out_mp3)
    return {"url": f"/media/cache/{out_mp3.name}"}


@app.get("/api/bgm")
async def get_bgm_options(q: Optional[str] = Query(default=None)) -> dict:
    jamendo = await search_jamendo_tracks(q) if (q and q.strip()) else []
    return {
        "bundled": list_local_bgm(),
        "jamendo": jamendo,
        "jamendo_enabled": bool(JAMENDO_CLIENT_ID),
    }


@app.post("/api/bgm/upload")
async def upload_bgm(file: UploadFile = File(...)) -> dict[str, str]:
    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in (".mp3", ".wav", ".m4a", ".ogg"):
        raise HTTPException(status_code=400, detail="Unsupported audio format. Use MP3, WAV, M4A, or OGG.")

    data = await file.read()
    if len(data) > 15 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="Audio file exceeds 15 MB limit.")

    upload_dir = WORKSPACE_DIR / "uploads"
    upload_dir.mkdir(parents=True, exist_ok=True)
    dest = upload_dir / f"{uuid.uuid4().hex[:10]}{suffix}"
    dest.write_bytes(data)

    probe = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=codec_type", "-of", "json", str(dest)],
        capture_output=True,
        text=True,
    )
    if probe.returncode != 0 or '"audio"' not in probe.stdout:
        dest.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail="Uploaded file does not contain a valid audio stream.")

    return {"path": str(dest), "filename": file.filename or dest.name}


@app.post("/api/storyboard", response_model=StoryboardAPIResponse)
async def create_storyboard(req: StoryboardRequest) -> StoryboardAPIResponse:
    try:
        draft, provider = await asyncio.to_thread(generate_storyboard, req)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Storyboard generation failed: {exc}") from exc

    job_id = uuid.uuid4().hex[:12]
    job = create_job(job_id=job_id, topic=req.topic, storyboard=draft)
    job.emit("stage", {"stage": "storyboard_ready", "message": f"Storyboard generated via {provider}."})
    return StoryboardAPIResponse(job_id=job_id, topic=req.topic, provider=provider, storyboard=draft)


class RegisterDraftPayload(BaseModel):
    topic: str
    storyboard: StoryboardDraft


@app.post("/api/storyboard/from-draft", response_model=StoryboardAPIResponse)
async def register_storyboard_draft(req: RegisterDraftPayload) -> StoryboardAPIResponse:
    """Register an editable template/manual storyboard as a renderable backend job."""
    job_id = uuid.uuid4().hex[:12]
    job = create_job(job_id=job_id, topic=req.topic, storyboard=req.storyboard)
    job.emit("stage", {"stage": "storyboard_ready", "message": "Template storyboard loaded for review."})
    return StoryboardAPIResponse(
        job_id=job_id,
        topic=req.topic,
        provider="offline-template",
        storyboard=req.storyboard,
    )


@app.post("/api/jobs/{job_id}/scene/{scene_number}/preview-visual")
async def preview_scene_visual(
    job_id: str,
    scene_number: int,
    req: ScenePreviewVisualRequest,
) -> dict:
    safe_id = _safe_slug(job_id)
    job = get_job(safe_id)
    ws_dir = job.workspace_dir if job else (WORKSPACE_DIR / safe_id)
    prev_dir = ws_dir / "previews"
    asset_path, is_video, attr = await fetch_scene_visual(
        visual_prompt=req.visual_prompt,
        stock_query=req.stock_query,
        visual_style_guide=req.visual_style_guide,
        media_type=req.media_type,
        aspect_ratio=req.aspect_ratio,
        scene_number=scene_number,
        out_dir=prev_dir,
        seed_offset=req.seed_offset,
        quality=req.quality,
    )
    ts = int(datetime.now(timezone.utc).timestamp() * 1000)
    return {
        "url": f"/media/workspace/{safe_id}/previews/{asset_path.name}?v={ts}",
        "is_video": is_video,
        "attribution": attr,
    }


@app.post("/api/jobs/{job_id}/scene/{scene_number}/preview-audio")
async def preview_scene_audio(
    job_id: str,
    scene_number: int,
    req: ScenePreviewAudioRequest,
) -> dict:
    safe_id = _safe_slug(job_id)
    job = get_job(safe_id)
    ws_dir = job.workspace_dir if job else (WORKSPACE_DIR / safe_id)
    out_mp3 = ws_dir / "previews" / f"scene_{scene_number}_voice.mp3"
    duration, words = await synthesize_scene_audio(req.narration, req.voice, out_mp3)
    ts = int(datetime.now(timezone.utc).timestamp() * 1000)
    return {
        "url": f"/media/workspace/{safe_id}/previews/{out_mp3.name}?v={ts}",
        "duration": round(duration, 2),
        "word_count": len(words),
    }


async def _run_render_pipeline(job_id: str, req: RenderRequest) -> None:
    job = get_job(job_id)
    if not job:
        return

    job.status = "rendering"
    job.cancel_requested = False
    job.storyboard = req.storyboard
    assets_dir = job.workspace_dir / "render_assets"
    assets_dir.mkdir(parents=True, exist_ok=True)

    try:
        job.emit("stage", {"stage": "assets", "message": "Generating neural voiceovers & fetching scene visuals..."})

        attributions: list[str] = []

        async def _prepare_one(scene) -> PreparedSceneAsset:
            if job.cancel_requested:
                raise asyncio.CancelledError("Render cancelled by user.")

            audio_path = assets_dir / f"scene_{scene.scene_number}.mp3"
            job.emit("scene_progress", {"scene": scene.scene_number, "kind": "audio", "status": "running"})
            duration, timings = await synthesize_scene_audio(scene.narration, req.options.voice, audio_path)
            job.emit(
                "scene_progress",
                {"scene": scene.scene_number, "kind": "audio", "status": "done", "duration": round(duration, 2)},
            )

            job.emit("scene_progress", {"scene": scene.scene_number, "kind": "visual", "status": "running"})
            effective_media_type = scene.media_type
            if req.options.visual_mode == "ai_image":
                effective_media_type = "image"
            elif req.options.visual_mode == "stock_video":
                effective_media_type = "video"

            async with _ASSET_SEM:
                visual_path, is_video, attr = await fetch_scene_visual(
                    visual_prompt=scene.visual_prompt,
                    stock_query=scene.stock_query,
                    visual_style_guide=req.storyboard.visual_style_guide,
                    media_type=effective_media_type,
                    aspect_ratio=req.options.aspect_ratio,
                    scene_number=scene.scene_number,
                    out_dir=assets_dir,
                    quality=req.options.quality,
                )
            attributions.append(attr)
            job.emit(
                "scene_progress",
                {
                    "scene": scene.scene_number,
                    "kind": "visual",
                    "status": "done",
                    "is_video": is_video,
                    "attribution": attr,
                },
            )
            return PreparedSceneAsset(
                spec=scene,
                audio_path=audio_path,
                audio_duration=duration,
                word_timings=timings,
                visual_path=visual_path,
                is_video=is_video,
            )

        prepared_assets = await asyncio.gather(*(_prepare_one(s) for s in req.storyboard.scenes))
        prepared_assets.sort(key=lambda a: a.spec.scene_number)

        if job.cancel_requested:
            raise asyncio.CancelledError("Render cancelled by user.")

        job.emit("stage", {"stage": "fx_bgm", "message": "Preparing motion graphics & background music..."})
        bgm_path, bgm_attr = await resolve_bgm_file(
            req.options.bgm_mood,
            req.options.bgm_custom_path,
            req.options.bgm_jamendo_url,
            assets_dir,
        )
        if req.options.bgm_attribution:
            attributions.append(req.options.bgm_attribution)
        elif bgm_attr:
            attributions.append(bgm_attr)

        if _COMPILE_SEM.locked():
            job.emit("log", {"message": "Waiting for active render in queue..."})

        async with _COMPILE_SEM:
            job.emit("stage", {"stage": "compiling", "message": f"Compiling {req.options.fps} FPS H.264/AAC MP4..."})

            video_id = f"{_safe_slug(req.storyboard.title)}_{uuid.uuid4().hex[:6]}"
            out_mp4 = OUTPUTS_DIR / f"{video_id}.mp4"
            out_poster = OUTPUTS_DIR / f"{video_id}.jpg"
            out_srt = (OUTPUTS_DIR / f"{video_id}.srt") if req.options.captions_enabled else None

            loop = asyncio.get_running_loop()

            def _sync_log(msg: str) -> None:
                loop.call_soon_threadsafe(job.emit, "log", {"message": msg})

            meta = await asyncio.to_thread(
                compile_video,
                req.storyboard,
                prepared_assets,
                req.options,
                job.workspace_dir,
                out_mp4,
                out_srt,
                out_poster,
                bgm_path,
                _sync_log,
            )

        # Clean intermediate render artifacts immediately to preserve container disk
        shutil.rmtree(assets_dir, ignore_errors=True)
        shutil.rmtree(job.workspace_dir / "fx", ignore_errors=True)
        for tmp_name in ("narration_full.wav", "sfx_bus.wav"):
            (job.workspace_dir / tmp_name).unlink(missing_ok=True)

        unique_attrs = list(dict.fromkeys(a for a in attributions if a))
        record = VideoRecord(
            id=video_id,
            title=req.storyboard.title,
            topic=job.topic,
            duration=meta["duration"],
            aspect_ratio=req.options.aspect_ratio,
            resolution=meta["resolution"],
            fps=meta["fps"],
            file_size_bytes=meta["file_size_bytes"],
            voice=req.options.voice,
            motion_preset=req.options.motion_preset,
            bgm_mood=req.options.bgm_mood,
            captions_enabled=req.options.captions_enabled,
            video_url=f"/media/outputs/{video_id}.mp4",
            poster_url=f"/media/outputs/{video_id}.jpg",
            srt_url=f"/media/outputs/{video_id}.srt" if out_srt and out_srt.exists() else None,
            created_at=datetime.now(timezone.utc).isoformat(),
            attributions=unique_attrs,
            storyboard=req.storyboard,
        )
        save_video_record(record)
        job.result_video = record
        job.status = "complete"
        job.emit("complete", {"video": record.model_dump()})

    except asyncio.CancelledError:
        job.status = "cancelled"
        job.emit("error", {"message": "Render cancelled."})
    except Exception as exc:
        job.status = "error"
        job.error = str(exc)
        job.emit("error", {"message": f"Render failed: {exc}"})


@app.post("/api/jobs/{job_id}/render")
async def start_render(job_id: str, req: RenderRequest) -> dict[str, str]:
    job = get_job(job_id)
    if not job:
        # Auto-recover cleanly if server restarted or container scaled while user edited storyboard
        safe_id = _safe_slug(job_id)
        job = create_job(job_id=safe_id, topic=req.storyboard.title, storyboard=req.storyboard)
        job_id = safe_id
    if job.status == "rendering":
        raise HTTPException(status_code=409, detail="Render already in progress for this job")

    job.events_history.clear()
    asyncio.create_task(_run_render_pipeline(job_id, req))
    return {"job_id": job_id, "stream_url": f"/api/jobs/{job_id}/events"}


@app.post("/api/jobs/{job_id}/cancel")
async def cancel_render(job_id: str) -> dict[str, str]:
    job = get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    job.cancel_requested = True
    return {"status": "cancelling"}


@app.get("/api/jobs/{job_id}")
async def get_job_status(job_id: str) -> dict:
    """Return current job status and full event history (used for SSE reconnect/polling fallback)."""
    job = get_job(_safe_slug(job_id))
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return {
        "job_id": job.job_id,
        "status": job.status,
        "events": job.events_history,
        "video": job.result_video.model_dump() if job.result_video else None,
        "error": job.error,
    }


@app.get("/api/jobs/{job_id}/events")
async def stream_job_events(job_id: str) -> StreamingResponse:
    job = get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    queue: asyncio.Queue = asyncio.Queue(maxsize=200)
    for past in list(job.events_history):
        queue.put_nowait(past)
    job.subscribers.append(queue)

    async def event_gen():
        try:
            while True:
                try:
                    item = await asyncio.wait_for(queue.get(), timeout=15.0)
                    yield f"data: {json.dumps(item)}\n\n"
                    if item.get("type") in ("complete", "error"):
                        break
                except asyncio.TimeoutError:
                    yield ": keepalive\n\n"
        finally:
            if queue in job.subscribers:
                job.subscribers.remove(queue)

    return StreamingResponse(event_gen(), media_type="text/event-stream")


@app.get("/api/videos", response_model=list[VideoRecord])
def list_videos() -> list[VideoRecord]:
    return load_library()


@app.get("/api/samples", response_model=list[VideoRecord])
def list_samples() -> list[VideoRecord]:
    meta_file = SAMPLES_DIR / "metadata.json"
    if not meta_file.exists():
        return []
    try:
        raw = json.loads(meta_file.read_text(encoding="utf-8"))
        return [VideoRecord.model_validate(item) for item in raw]
    except Exception:
        return []


def _serve_video_asset(video_id: str, ext: Literal["mp4", "srt"], media_type: str) -> FileResponse:
    safe_id = _safe_slug(video_id)
    if safe_id != video_id:
        raise HTTPException(status_code=400, detail="Invalid video id")
    for base in (OUTPUTS_DIR, SAMPLES_DIR):
        target = base / f"{safe_id}.{ext}"
        if target.exists():
            return FileResponse(target, media_type=media_type, filename=f"{safe_id}.{ext}")
    raise HTTPException(status_code=404, detail="Asset not found")


@app.get("/api/videos/{video_id}/download")
def download_video(video_id: str) -> FileResponse:
    return _serve_video_asset(video_id, "mp4", "video/mp4")


@app.get("/api/videos/{video_id}/captions.srt")
def download_captions(video_id: str) -> FileResponse:
    return _serve_video_asset(video_id, "srt", "text/plain; charset=utf-8")


@app.delete("/api/videos/{video_id}")
def delete_video(video_id: str) -> dict[str, bool]:
    deleted = delete_video_record(video_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Video not found")
    return {"deleted": True}


# Serve production React SPA bundle when built (frontend/dist)
FRONTEND_DIST = ROOT_DIR / "frontend" / "dist"
if FRONTEND_DIST.exists():
    assets_dir = FRONTEND_DIST / "assets"
    if assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="spa-assets")

    @app.get("/", include_in_schema=False)
    def serve_spa_root() -> FileResponse:
        return FileResponse(FRONTEND_DIST / "index.html")

    @app.get("/{full_path:path}", include_in_schema=False)
    def serve_spa_fallback(full_path: str) -> FileResponse:
        if full_path.startswith(("api/", "media/")):
            raise HTTPException(status_code=404, detail="Not found")
        candidate = FRONTEND_DIST / full_path
        if candidate.is_file():
            return FileResponse(candidate)
        return FileResponse(FRONTEND_DIST / "index.html")
