"""Application configuration, directory paths, and safe health checks."""

from __future__ import annotations

import os
import shutil
from pathlib import Path
from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parent.parent
ROOT_DIR = BACKEND_DIR.parent

load_dotenv(BACKEND_DIR / ".env")

IS_VERCEL = bool(os.getenv("VERCEL"))
IS_LOW_MEM = bool(os.getenv("RENDER") or os.getenv("LOW_MEM"))
WRITABLE_BASE = Path("/tmp/limecut") if IS_VERCEL else BACKEND_DIR

ASSETS_DIR = BACKEND_DIR / "assets"
FONTS_DIR = ASSETS_DIR / "fonts"
BGM_DIR = ASSETS_DIR / "bgm"
SFX_DIR = ASSETS_DIR / "sfx"
CACHE_DIR = WRITABLE_BASE / "cache"
WORKSPACE_DIR = WRITABLE_BASE / "workspace"
OUTPUTS_DIR = WRITABLE_BASE / "outputs"
SAMPLES_DIR = (BACKEND_DIR / "samples") if (BACKEND_DIR / "samples").exists() else (ROOT_DIR / "samples")

for _directory in (CACHE_DIR, WORKSPACE_DIR, OUTPUTS_DIR):
    _directory.mkdir(parents=True, exist_ok=True)
if not IS_VERCEL:
    SAMPLES_DIR.mkdir(parents=True, exist_ok=True)


GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "").strip()
POLLINATIONS_API_KEY: str = os.getenv("POLLINATIONS_API_KEY", "").strip()
PEXELS_API_KEY: str = os.getenv("PEXELS_API_KEY", "").strip()
PIXABAY_API_KEY: str = os.getenv("PIXABAY_API_KEY", "").strip()
JAMENDO_CLIENT_ID: str = os.getenv("JAMENDO_CLIENT_ID", "").strip()
CORS_ORIGINS: list[str] = [
    o.strip()
    for o in os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",")
    if o.strip()
]

QUALITY_DIMENSIONS: dict[str, dict[str, tuple[int, int]]] = {
    "480p": {"16:9": (854, 480), "9:16": (480, 854)},
    "720p": {"16:9": (1280, 720), "9:16": (720, 1280)},
    "1080p": {"16:9": (1920, 1080), "9:16": (1080, 1920)},
}
ASPECT_DIMENSIONS: dict[str, tuple[int, int]] = QUALITY_DIMENSIONS["720p"]


def get_target_dimensions(aspect_ratio: str, quality: str = "720p") -> tuple[int, int]:
    table = QUALITY_DIMENSIONS.get(quality, QUALITY_DIMENSIONS["720p"])
    return table.get(aspect_ratio, table["16:9"])

DEFAULT_VOICES: list[dict[str, str]] = [
    {"id": "en-US-AndrewMultilingualNeural", "label": "Andrew (US · Warm Storyteller)", "locale": "en-US", "gender": "Male"},
    {"id": "en-US-AriaNeural", "label": "Aria (US · Crisp & Clear)", "locale": "en-US", "gender": "Female"},
    {"id": "en-US-GuyNeural", "label": "Guy (US · Editorial Host)", "locale": "en-US", "gender": "Male"},
    {"id": "en-GB-SoniaNeural", "label": "Sonia (UK · Documentary)", "locale": "en-GB", "gender": "Female"},
    {"id": "en-GB-RyanNeural", "label": "Ryan (UK · Deep Narrative)", "locale": "en-GB", "gender": "Male"},
    {"id": "en-IN-NeerjaNeural", "label": "Neerja (IN · Engaging)", "locale": "en-IN", "gender": "Female"},
    {"id": "en-IN-PrabhatNeural", "label": "Prabhat (IN · Calm Explainer)", "locale": "en-IN", "gender": "Male"},
]

BGM_CATALOG: list[dict[str, str]] = [
    {"id": "none", "label": "No Music (Voice Only)", "mood": "none", "file": ""},
    {"id": "upbeat_tech", "label": "Pulse Grid · Upbeat Tech", "mood": "upbeat_tech", "file": "upbeat_tech.mp3"},
    {"id": "cinematic_ambient", "label": "Deep Horizon · Cinematic Ambient", "mood": "cinematic_ambient", "file": "cinematic_ambient.mp3"},
    {"id": "lofi_curiosity", "label": "Warm Tape · Lo-Fi Curiosity", "mood": "lofi_curiosity", "file": "lofi_curiosity.mp3"},
    {"id": "warm_story", "label": "Acoustic Drift · Warm Story", "mood": "warm_story", "file": "warm_story.mp3"},
]


def get_health_status() -> dict:
    """Return non-sensitive service availability booleans."""
    ffmpeg_ok = shutil.which("ffmpeg") is not None and shutil.which("ffprobe") is not None
    bgm_files = list(BGM_DIR.glob("*.mp3"))
    font_ok = (FONTS_DIR / "PlusJakartaSans-Bold.ttf").exists()
    llm_ok = bool(GEMINI_API_KEY or POLLINATIONS_API_KEY)
    return {
        "status": "ready" if (llm_ok and ffmpeg_ok) else "degraded",
        "services": {
            "gemini": bool(GEMINI_API_KEY),
            "pollinations": bool(POLLINATIONS_API_KEY),
            "pexels": bool(PEXELS_API_KEY),
            "pixabay": bool(PIXABAY_API_KEY),
            "jamendo": bool(JAMENDO_CLIENT_ID),
            "edge_tts": True,
            "ffmpeg": ffmpeg_ok,
            "bundled_bgm": len(bgm_files) > 0,
            "fonts": font_ok,
        },
        "bgm_count": len(bgm_files),
        "default_quality": "480p" if IS_LOW_MEM else "720p",
    }
