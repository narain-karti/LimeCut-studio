"""In-memory job state registry, SSE progress broadcaster, and output library persistence."""

from __future__ import annotations

import asyncio
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Optional

from app.config import OUTPUTS_DIR, WORKSPACE_DIR
from app.schemas import StoryboardDraft, VideoRecord

LIBRARY_INDEX = OUTPUTS_DIR / "library.json"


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


class JobStore:
    """Registry of active and recent studio jobs plus persisted output library."""

    def __init__(self) -> None:
        self._jobs: dict[str, JobState] = {}

    def create_job(self, job_id: str, topic: str, storyboard: StoryboardDraft) -> JobState:
        ws = WORKSPACE_DIR / job_id
        ws.mkdir(parents=True, exist_ok=True)
        job = JobState(job_id=job_id, topic=topic, storyboard=storyboard, workspace_dir=ws)
        self._jobs[job_id] = job
        return job

    def get(self, job_id: str) -> Optional[JobState]:
        return self._jobs.get(job_id)


job_store = JobStore()


def load_library() -> list[VideoRecord]:
    """Load persisted rendered video metadata records (newest first)."""
    if not LIBRARY_INDEX.exists():
        return []
    try:
        raw = json.loads(LIBRARY_INDEX.read_text(encoding="utf-8"))
        records = [VideoRecord.model_validate(item) for item in raw]
        # Drop stale entries whose MP4 was deleted manually
        valid = [r for r in records if (OUTPUTS_DIR / f"{r.id}.mp4").exists()]
        return valid
    except Exception:
        return []


def save_video_record(record: VideoRecord) -> None:
    """Prepend a newly rendered VideoRecord to outputs/library.json."""
    existing = [r for r in load_library() if r.id != record.id]
    updated = [record, *existing]
    LIBRARY_INDEX.write_text(
        json.dumps([r.model_dump() for r in updated], indent=2),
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
