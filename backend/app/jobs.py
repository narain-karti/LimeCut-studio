"""In-memory job state registry, SSE broadcaster, workspace TTL cleanup, and output library persistence."""

from __future__ import annotations

import asyncio
import json
import shutil
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Optional

from app.config import OUTPUTS_DIR, WORKSPACE_DIR
from app.schemas import StoryboardDraft, VideoRecord

LIBRARY_INDEX = OUTPUTS_DIR / "library.json"
_WORKSPACE_TTL_SEC = 3600
_MAX_LIBRARY_VIDEOS = 15


@dataclass
class JobState:
    """Tracks one storyboard-to-MP4 production job and its live SSE subscribers."""

    job_id: str
    topic: str
    storyboard: StoryboardDraft
    workspace_dir: Path
    status: str = "storyboard_ready"  # storyboard_ready | rendering | complete | error | cancelled
    cancel_requested: bool = False
    events_history: list[dict[str, Any]] = field(default_factory=list)
    subscribers: list[asyncio.Queue] = field(default_factory=list)
    result_video: Optional[VideoRecord] = None
    error: Optional[str] = None

    def emit(self, event_type: str, payload: dict[str, Any]) -> None:
        msg = {"type": event_type, **payload}
        self.events_history.append(msg)
        for q in list(self.subscribers):
            try:
                q.put_nowait(msg)
            except asyncio.QueueFull:
                pass


_jobs: dict[str, JobState] = {}


def prune_stale_workspaces() -> None:
    """Remove expired temporary workspace directories older than 6 hours."""
    cutoff = time.time() - _WORKSPACE_TTL_SEC
    for entry in WORKSPACE_DIR.iterdir():
        if entry.is_dir() and entry.name != "uploads" and entry.stat().st_mtime < cutoff:
            shutil.rmtree(entry, ignore_errors=True)


def create_job(job_id: str, topic: str, storyboard: StoryboardDraft) -> JobState:
    prune_stale_workspaces()
    ws = WORKSPACE_DIR / job_id
    ws.mkdir(parents=True, exist_ok=True)
    job = JobState(job_id=job_id, topic=topic, storyboard=storyboard, workspace_dir=ws)
    _jobs[job_id] = job
    try:
        (ws / "job.json").write_text(
            json.dumps({"job_id": job_id, "topic": topic, "storyboard": storyboard.model_dump()}),
            encoding="utf-8",
        )
    except Exception:
        pass
    return job


def get_job(job_id: str) -> Optional[JobState]:
    if job_id in _jobs:
        return _jobs[job_id]
    safe_id = "".join(c for c in job_id if c.isalnum() or c in ("-", "_"))
    if not safe_id or safe_id != job_id:
        return None
    manifest = WORKSPACE_DIR / safe_id / "job.json"
    if manifest.exists():
        try:
            data = json.loads(manifest.read_text(encoding="utf-8"))
            sb = StoryboardDraft.model_validate(data["storyboard"])
            job = JobState(
                job_id=safe_id,
                topic=data.get("topic", sb.title),
                storyboard=sb,
                workspace_dir=WORKSPACE_DIR / safe_id,
            )
            _jobs[safe_id] = job
            return job
        except Exception:
            return None
    return None


def load_library() -> list[VideoRecord]:
    """Load persisted rendered video metadata records (newest first)."""
    if not LIBRARY_INDEX.exists():
        return []
    try:
        raw = json.loads(LIBRARY_INDEX.read_text(encoding="utf-8"))
        records = [VideoRecord.model_validate(item) for item in raw]
        return [r for r in records if (OUTPUTS_DIR / f"{r.id}.mp4").exists()]
    except Exception:
        return []


def save_video_record(record: VideoRecord) -> None:
    """Prepend a newly rendered VideoRecord and prune outputs beyond _MAX_LIBRARY_VIDEOS."""
    existing = [r for r in load_library() if r.id != record.id]
    updated = [record, *existing]
    for stale in updated[_MAX_LIBRARY_VIDEOS:]:
        for suffix in (".mp4", ".jpg", ".srt"):
            (OUTPUTS_DIR / f"{stale.id}{suffix}").unlink(missing_ok=True)
    kept = updated[:_MAX_LIBRARY_VIDEOS]
    LIBRARY_INDEX.write_text(
        json.dumps([r.model_dump() for r in kept], indent=2),
        encoding="utf-8",
    )


def delete_video_record(video_id: str) -> bool:
    """Remove a rendered video, poster, SRT, and library entry safely."""
    safe_id = "".join(c for c in video_id if c.isalnum() or c in ("-", "_"))
    if not safe_id or safe_id != video_id:
        return False

    removed = False
    for suffix in (".mp4", ".jpg", ".srt"):
        target = OUTPUTS_DIR / f"{safe_id}{suffix}"
        if target.exists():
            target.unlink(missing_ok=True)
            removed = True

    remaining = [r for r in load_library() if r.id != safe_id]
    LIBRARY_INDEX.write_text(
        json.dumps([r.model_dump() for r in remaining], indent=2),
        encoding="utf-8",
    )
    return removed
