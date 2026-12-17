# LimeCut Studio — AI Short-Video Generator

An end-to-end Text-to-Video Short Generator web application that converts a user topic into a narrated, motion-polished **15–30 second, 24 FPS H.264/AAC MP4** using free-tier APIs and open-source media tools.

## Key Features

- **Structured AI Storyboarding (`gemini-2.5-flash`):** Generates editable 3–5 scene JSON storyboards (`scene_number`, `narration`, `visual_prompt`, `stock_query`, `camera_motion`, `chapter_label`, optional `callout_stat`) with dynamic word budgeting and a shared `visual_style_guide`.
- **Hybrid Visual Engine:** Supports **AI Images
  ** (`Pollinations.ai` Flux), **Stock Video/Photos** (`Pixabay` & `Pexels` with 24h caching), or **Hybrid Mix**, with automatic color/vignette/scrim grading and sub-pixel Ken Burns motion.
- **Procedural Motion Graphics (Pillow RGBA + MoviePy 2.x):** Renders opening hook title banners, chapter pills, animated stat callout cards, bottom playback progress bar, and word-highlighted kinetic captions—without ImageMagick.
- **Neural Narration & Auto-Ducked BGM (`edge-tts` + FFmpeg):** Captures `WordBoundary` timestamps for synced captions & `.srt` export, and masters voiceover + bundled/uploaded/Jamendo BGM with FFmpeg `sidechaincompress` ducking, transition whoosh SFX, and `-16 LUFS` `loudnorm`.
- **Human-in-the-Loop Studio & Real-Time SSE Progress:** Edit narration, visual prompts, media types, and badges per scene, preview visuals/voices individually, and watch live SSE stage progress before previewing/downloading the final MP4.

## Architecture

```text
Topic Prompt
  └─▶ POST /api/storyboard (Gemini 2.5 Flash Pydantic JSON)
        └─▶ Editable Storyboard + Per-Scene Preview (Pollinations / Pixabay / edge-tts)
              └─▶ POST /api/jobs/{id}/render + GET /api/jobs/{id}/events (SSE)
                    ├─▶ Audio: edge-tts MP3 + WordBoundary timings + .SRT
                    ├─▶ Visuals: Pollinations AI images + Pixabay/Pexels clips + Pillow grade
                    ├─▶ Motion FX: Pillow RGBA overlays (Title, Chapter, Stats, Word-Pop Captions)
                    └─▶ Master: MoviePy 2.x timeline + FFmpeg sidechain BGM ducking → H.264/AAC 24 FPS MP4
```

## Prerequisites

- **Python 3.10+**
- **Node.js 18+ / npm**
- **FFmpeg & FFprobe** installed and available on `PATH` (`ffmpeg -version`)

## Quick Start

### 1. Backend Setup

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
```

Add your keys in `backend/.env`:

- `GEMINI_API_KEY` _(Required)_ — from [Google AI Studio](https://aistudio.google.com/apikey)
- `POLLINATIONS_API_KEY` _(Recommended free)_ — from [enter.pollinations.ai](https://enter.pollinations.ai)
- `PIXABAY_API_KEY` / `PEXELS_API_KEY` _(Free)_ — for stock footage & photo fallback
- `JAMENDO_CLIENT_ID` _(Optional free)_ — for live CC background music search

Start the FastAPI server from `backend/`:

```powershell
uvicorn app.main:app --reload --port 8000
```

### 2. Frontend Setup

```powershell
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`.

## Verification

Run the offline pipeline smoke test (verifies Pillow overlays, MoviePy 2.x timeline, FFmpeg audio ducking, `.srt` export, and `ffprobe` MP4 stream specs):

```powershell
$env:PYTHONPATH="backend"
backend\.venv\Scripts\pytest.exe backend\tests\test_smoke_pipeline.py -v
```

## Production Deployment (Single Unified URL)

Because video compilation requires **FFmpeg + Python**, deploy the included multi-stage [Dockerfile](Dockerfile) (which builds `frontend/dist` and serves both the React SPA and FastAPI API from one container):

1. **Hugging Face Spaces (Free 16 GB RAM Docker Space — best for MoviePy):** Create a Docker Space, push this repository, add your API keys under **Settings → Variables and secrets**, and set `PORT=7860` (or update Space `app_port: 8000` in Space README metadata).
2. **Render (`render.yaml`):** Push to GitHub → **New + → Blueprint** (or Docker Web Service) → supply `GEMINI_API_KEY`, `POLLINATIONS_API_KEY`, `PIXABAY_API_KEY` → deploys to `https://<your-app>.onrender.com`. *(Note: Render's 512 MB free instance can OOM during 720p MoviePy encodes; use a 2 GB+ plan or Hugging Face Spaces' free 16 GB Docker tier for heavy video rendering.)*
3. **Railway / Fly.io:** Auto-detects `Dockerfile`, exposes `$PORT`, and probes `/healthz`.

## Credits & Licensing

- Stock media powered by **Pixabay** and **Pexels** APIs (per-clip creator credits are surfaced in the UI).
- AI image generation via **Pollinations.ai**.
- Neural speech synthesis via **edge-tts**.
- Bundled ambient BGM loops & whoosh SFX generated locally via NumPy + FFmpeg (`backend/scripts/generate_bundled_audio.py`).
