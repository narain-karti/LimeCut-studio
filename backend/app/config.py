"""Application configuration, directory paths, and safe health checks."""

from __future__ import annotations

import os
import shutil
from pathlib import Path
from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parent.parent
ROOT_DIR = BACKEND_DIR.parent

load_dotenv(BACKEND_DIR / ".env")

ASSETS_DIR = BACKEND_DIR / "assets"
FONTS_DIR = ASSETS_DIR / "fonts"
BGM_DIR = ASSETS_DIR / "bgm"
SFX_DIR = ASSETS_DIR / "sfx"
CACHE_DIR = BACKEND_DIR / "cache"
WORKSPACE_DIR = BACKEND_DIR / "workspace"
OUTPUTS_DIR = BACKEND_DIR / "outputs"
SAMPLES_DIR = ROOT_DIR / "samples"

for _directory in (
    FONTS_DIR,
    BGM_DIR,
    SFX_DIR,
    CACHE_DIR,
    WORKSPACE_DIR,
    OUTPUTS_DIR,
    SAMPLES_DIR,
):
    _directory.mkdir(parents=True, exist_ok=True)


class Settings:
    """Environment-backed runtime settings (API keys stay server-side only)."""

    gemini_api_key: str = os.getenv("GEMINI_API_KEY", "").strip()
    pollinations_api_key: str = os.getenv("POLLINATIONS_API_KEY", "").strip()
    pexels_api_key: str = os.getenv("PEXELS_API_KEY", "").strip()
    pixabay_api_key: str = os.getenv("PIXABAY_API_KEY", "").strip()
    jamendo_client_id: str = os.getenv("JAMENDO_CLIENT_ID", "").strip()
    cors_origins: list[str] = [
        o.strip()
        for o in os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",")
        if o.strip()
    ]


settings = Settings()

ASPECT_DIMENSIONS: dict[str, tuple[int, int]] = {
    "16:9": (1280, 720),
    "9:16": (720, 1280),
}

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
    return {
        "status": "ready" if (settings.gemini_api_key and ffmpeg_ok) else "degraded",
        "services": {
            "gemini": bool(settings.gemini_api_key),
            "pollinations": bool(settings.pollinations_api_key),
            "pexels": bool(settings.pexels_api_key),
            "pixabay": bool(settings.pixabay_api_key),
            "jamendo": bool(settings.jamendo_client_id),
            "edge_tts": True,
            "ffmpeg": ffmpeg_ok,
            "bundled_bgm": len(bgm_files) > 0,
            "fonts": font_ok,
        },
        "bgm_count": len(bgm_files),
    }
