<div align="center">

# LimeCut Studio

**AI-Powered Text-to-Video Short Generator — From Single Prompt to Narrated, Motion-Polished MP4**

[![Live App](https://img.shields.io/badge/Live%20Demo-limecut--studio.onrender.com-C1F261?style=flat-square&logo=render&logoColor=0E0F0E)](https://limecut-studio.onrender.com/)
[![License: MIT](https://img.shields.io/badge/License-MIT-black.svg?style=flat-square)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB.svg?style=flat-square)](https://www.python.org/)
[![React + Vite](https://img.shields.io/badge/Frontend-React%2019%20%2B%20Vite-646CFF.svg?style=flat-square)](https://vite.dev/)
[![FastAPI](https://img.shields.io/badge/Backend-FastAPI-009688.svg?style=flat-square)](https://fastapi.tiangolo.com/)

<!-- LIVE_DEMO_START -->
> **Live Deployment:** **[https://limecut-studio.onrender.com/](https://limecut-studio.onrender.com/)**
> <sub>Hosted on Render Free Tier — first request may take ~30–50s to wake the container; use <strong>480p</strong> for cloud renders (512 MB RAM) and <strong>720p / 1080p</strong> locally.</sub>
<!-- LIVE_DEMO_END -->

</div>

---

## Overview

**LimeCut Studio** is a full-stack AI short-video studio that turns a plain-English topic into a **15–30 second, 24 FPS H.264/AAC MP4** with:

- **Structured AI Storyboarding:** Uses **Google Gemini (`gemini-2.5-flash`)** via the official `google-genai` SDK with strict Pydantic JSON schemas—plus an automatic fallback to **Pollinations Text LLM (`openai`)** if Gemini returns an auth/quota error.
- **Human-in-the-Loop Editing:** Review and edit scene narration, visual prompts, stock queries, chapter badges, stat callout cards, camera motion (`zoom_in`, `zoom_out`, `pan_left`, `pan_right`), and media source (`AI Image` vs `Stock Video`) before rendering.
- **Hybrid Visuals + Automated Grading:** Combines **Pollinations.ai (`flux`)** AI images with **Pixabay** / **Pexels** stock video & photos (24h cached), normalized with `1.12×` overscan cover-cropping, radial vignette, color boost, and a bottom caption scrim.
- **Procedural Motion Graphics (Zero ImageMagick):** Pre-renders anti-aliased RGBA overlays with **Pillow** and bundled `PlusJakartaSans` `.ttf` fonts for opening hook title banners, chapter pills, animated stat callout badges, a global bottom playback progress bar, and **word-highlighted kinetic captions**.
- **Neural Voiceover + Auto-Ducked BGM:** Captures word-level timestamps (`WordBoundary`) from **`edge-tts`** (with cross-platform `System.Speech` / `espeak-ng` offline fallbacks), and masters voiceover + bundled/uploaded/Jamendo background music with **FFmpeg `sidechaincompress` ducking**, transition whoosh SFX, and **`-16 LUFS` `loudnorm`**.
- **Real-Time SSE + Polling Resilience:** Streams live per-scene progress over Server-Sent Events (`GET /api/jobs/{id}/events`) with automatic polling fallback (`GET /api/jobs/{id}`).

---

## Showcase Outputs (`samples/`)

Three distinct original short videos generated end-to-end by LimeCut Studio (spanning `16:9` widescreen and `9:16` vertical Shorts, Hybrid AI + Stock vs AI-only, and US/IN/UK neural voices):

| Sample 01 (`16:9` · Hybrid · `27.71s`) | Sample 02 (`9:16` · AI Art · `28.00s`) | Sample 03 (`16:9` · Hybrid · `24.33s`) |
| :---: | :---: | :---: |
| ![Deep-Sea Hydrothermal Vents](samples/sample_01_deep_sea_vents.jpg) | ![Coffee & Adenosine Receptors](samples/sample_02_coffee_brain_trick.jpg) | ![Lost Library of Alexandria](samples/sample_03_lost_alexandria.jpg) |
| **Alien Life in the Dark: Hydrothermal Vents** | **Caffeine's Sleep Receptor Switcheroo** | **Library of Alexandria: What Survived?** |
| [Watch MP4](samples/sample_01_deep_sea_vents.mp4) · [Captions (.srt)](samples/sample_01_deep_sea_vents.srt) | [Watch MP4](samples/sample_02_coffee_brain_trick.mp4) · [Captions (.srt)](samples/sample_02_coffee_brain_trick.srt) | [Watch MP4](samples/sample_03_lost_alexandria.mp4) · [Captions (.srt)](samples/sample_03_lost_alexandria.srt) |

---

## Architecture

### System Data Flow

```mermaid
flowchart LR
  UI["React 19 + Vite + Tailwind UI"] -->|"POST /api/storyboard"| API["FastAPI Server + SSE"]
  API --> LLM["storyboard.py\nGemini 2.5 Flash / Pollinations LLM"]
  LLM -->|"Editable JSON + style lock"| UI
  UI -->|"POST /api/jobs/:id/render"| API
  API -->|"Semaphore(1) + WordBoundary"| TTS["tts.py\nedge-tts / espeak-ng fallback"]
  API -->|"Semaphore(2) + 24h cache"| VIS["visuals.py\nPollinations Flux + Pixabay / Pexels"]
  TTS --> FX["motion_fx.py\nPillow RGBA Overlays"]
  VIS --> PREP["image_prep.py\n1.12x Overscan Crop, Vignette, Scrim"]
  PREP --> CMP["compiler.py\nPer-Scene MoviePy 2.x + Ken Burns"]
  FX --> CMP
  TTS --> MIX["audio_mix.py\nFFmpeg Sidechain BGM + SFX + loudnorm"]
  CMP --> MIX
  MIX --> OUT[("24 FPS H.264/AAC MP4\n+ .SRT + Poster JPG")]
  OUT -->|"SSE / Polling + /download"| UI
```

### Two-Phase Human-in-the-Loop Sequence

```mermaid
sequenceDiagram
  autonumber
  actor User
  participant UI as React Studio
  participant API as FastAPI + Jobs
  participant AI as Gemini 2.5 Flash / Fallback
  participant Media as edge-tts & Visual APIs
  participant Engine as MoviePy 2.x + FFmpeg

  User->>UI: Enter topic, scenes (3-5), voice, quality (480p/720p/1080p), motion & BGM
  UI->>API: POST /api/storyboard
  API->>AI: Generate StoryboardDraft JSON + visual_style_guide
  AI-->>API: Structured scenes + stock_query + callout_stat
  API-->>UI: job_id + editable storyboard

  User->>UI: Edit narration/prompts, preview scenes, click Render
  UI->>API: POST /api/jobs/{id}/render
  API-->>UI: Stream GET /api/jobs/{id}/events (SSE + polling fallback)

  par Asset Synthesis
    API->>Media: Serialized edge-tts MP3 + WordBoundary timestamps
    API->>Media: Pollinations Flux / Pixabay / Pexels (max 2 concurrent)
  end

  loop Each Scene Sequentially (Low RAM)
    API->>Engine: Pillow RGBA overlays + MoviePy Ken Burns -> scene_N_comp.mp4
    Engine->>Engine: Release PIL/MoviePy buffers + gc.collect()
  end

  API->>Engine: FFmpeg audio master (sidechaincompress + loudnorm) -> mastered_audio.m4a
  API->>Engine: FFmpeg xfade + progress bar + copy mastered audio -> final.mp4
  API-->>UI: Complete event + HTML5 Screening Room + MP4/.SRT downloads
```

---

## Models, APIs & Tech Stack

| Layer | Technology / Model | Purpose | Cost / Key Requirement |
| :--- | :--- | :--- | :--- |
| **Storyboard LLM (Primary)** | **Google Gemini `gemini-2.5-flash`** (`google-genai`) | Strict Pydantic JSON storyboard, word-budgeting, style guide, stat callouts | Free tier (`GEMINI_API_KEY`) |
| **Storyboard LLM (Fallback)** | **Pollinations Text (`openai`)** (`gen.pollinations.ai`) | Automatic fallback if Gemini key is unavailable or returns 401/403/429 | Free token (`POLLINATIONS_API_KEY`) |
| **AI Image Generation** | **Pollinations.ai (`flux`)** | Style-locked AI imagery at exact aspect/quality dimensions | Free token (`POLLINATIONS_API_KEY`) |
| **Stock Footage & Photos** | **Pixabay Video/Photo API** + **Pexels API** | Real HD stock clips (`480p`/`720p`/`1080p`) and fallback photos with 24h cache | Free keys (`PIXABAY_API_KEY` / optional `PEXELS_API_KEY`) |
| **Neural Voiceover** | **`edge-tts`** (+ `System.Speech` / `espeak-ng` fallback) | Spoken narration MP3 + `WordBoundary` timestamps for kinetic captions & `.srt` | Zero key required |
| **Motion Graphics** | **Pillow + bundled `PlusJakartaSans` `.ttf`** | Proportional RGBA title banners, chapter pills, stat cards, word-pop captions, drop shadows & HUD overlays | Open source (no ImageMagick) |
| **Video & Audio Engine** | **MoviePy 2.x + FFmpeg** | Per-scene Ken Burns, `xfade`/`cinema_mix` transitions, broadcast voice EQ, `sidechaincompress` ducking, `-16 LUFS` `loudnorm`, `24–60 FPS` H.264/AAC | Open source |
| **Frontend & Audio UX** | **React 19, Vite 6, Tailwind CSS v4, Mermaid, Web Audio API** | Claymorphic single-page studio, floating detached navbar, live SSE stepper, interactive Mermaid diagrams, synthesized hover/click SFX | Open source |

---

## Key Engineering Highlights (Design Decisions)

1. **Audio-Driven Timeline Locking:** Visual clip durations are never guessed; each scene's duration locks mathematically to its exact synthesized MP3 duration (`ffprobe`) plus transition tail padding so speech never gets cut off or overlaps across `xfade` transitions.
2. **Low-RAM Streaming Compiler (`< 512 MB` Safe):** Instead of holding all 3–5 scenes and `float32` overlay arrays in RAM simultaneously, [compiler.py](backend/app/compiler.py) renders one scene at a time with `uint8` tight-bounding-box RGBA blitting, calls `gc.collect()` between scenes, separates audio mastering (`_master_audio_m4a`) from the `xfade` video pass, and exposes **480p** (Cloud), **720p HD**, and **1080p FHD** presets.
3. **Zero ImageMagick Dependency:** MoviePy's `TextClip` frequently breaks on Windows and minimal Linux containers due to ImageMagick policy/font issues. Rendering overlays with Pillow against bundled `.ttf` fonts works identically on Windows, macOS, and slim Docker images.
4. **Resilience Against Cloud Failure Modes:** Disk-backed `job.json` + automatic job recovery on `/render`, SSE-to-polling automatic fallback, serialized `edge-tts` semaphore queue with offline `espeak-ng`/`System.Speech` fallback, 24h media query cache, and automatic temp artifact cleanup.

---

## Repository Structure

```text
LimeCut-studio/
├── .github/workflows/ci.yml        # Automated backend pytest + frontend Vite build CI
├── backend/
│   ├── app/
│   │   ├── main.py                 # FastAPI REST + SSE + static media + production SPA serving
│   │   ├── config.py               # Environment loading, Vercel/Render paths, safe health checks
│   │   ├── schemas.py              # Pydantic contracts (SceneSpec, StoryboardDraft, RenderOptions)
│   │   ├── storyboard.py           # Gemini 2.5 Flash + Pollinations LLM fallback + JSON sanitizer
│   │   ├── tts.py                  # edge-tts queue, WordBoundary timings, offline fallback, .srt
│   │   ├── visuals.py              # Pollinations + Pixabay/Pexels streaming fetcher + 24h cache
│   │   ├── image_prep.py           # 1.12x overscan crop, vignette, color grade, scrim, poster
│   │   ├── motion_fx.py            # Proportional Pillow RGBA title, chapter, stat, & caption overlays
│   │   ├── audio_mix.py            # Bundled/Jamendo/upload BGM, SFX bus, sidechain ducking, xfade
│   │   ├── compiler.py             # Low-RAM per-scene MoviePy 2.x timeline composer
│   │   └── jobs.py                 # Disk-backed job recovery, SSE queues, TTL cleanup, library cap
│   ├── assets/
│   │   ├── bgm/                    # 4 zero-copyright ambient MP3 loops
│   │   ├── fonts/                  # PlusJakartaSans Medium/Bold/ExtraBold .ttf
│   │   └── sfx/                    # Transition whoosh.wav
│   ├── scripts/
│   │   ├── generate_bundled_audio.py
│   │   └── generate_samples.py
│   ├── tests/
│   │   └── test_smoke_pipeline.py
│   ├── .env.example
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── api.js                  # REST + mediaUrl + resilient SSE-with-polling subscriber
│   │   ├── sound.js                # Web Audio API hover/click/success SFX synthesizer
│   │   ├── components/             # Navbar, LimeFrame, BriefForm, StoryboardGrid, MermaidDiagram, etc.
│   │   └── pages/                  # HomePage, StudioPage, GalleryPage, PipelinePage
│   ├── package.json
│   └── vite.config.js
├── samples/                        # 3 original 15-30s showcase MP4s, posters, .srt, metadata.json
├── Dockerfile                      # Multi-stage Node + Python 3.10 + FFmpeg + espeak-ng runtime
├── render.yaml                     # Render Docker Web Service blueprint
├── CONTRIBUTING.md
├── SECURITY.md
└── LICENSE
```

---

## Local Setup

### Prerequisites
- **Python 3.10+**
- **Node.js 20+ / npm**
- **FFmpeg & FFprobe** on `PATH` (`ffmpeg -version`)

### 1. Backend
```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Edit `backend/.env` with your API keys:
- `GEMINI_API_KEY` — from [Google AI Studio](https://aistudio.google.com/apikey) (`gemini-2.5-flash`)
- `POLLINATIONS_API_KEY` — free token from [enter.pollinations.ai](https://enter.pollinations.ai)
- `PIXABAY_API_KEY` — free key from [Pixabay API](https://pixabay.com/api/docs/)
- `PEXELS_API_KEY` _(optional)_ — free key from [Pexels API](https://www.pexels.com/api/)
- `JAMENDO_CLIENT_ID` _(optional)_ — free non-commercial ID from [Jamendo Dev Portal](https://devportal.jamendo.com/)

Start FastAPI:
```bash
uvicorn app.main:app --reload --port 8000
```

### 2. Frontend
```bash
cd frontend
npm install
npm run dev
```
Open `http://127.0.0.1:5173`.

---

## Verification

Run the offline backend pipeline smoke test (validates Pillow overlays, MoviePy 2.x timeline, FFmpeg audio ducking, `.srt` export, and `ffprobe` H.264/AAC stream specs):

```bash
# Windows PowerShell
$env:PYTHONPATH="backend"
backend\.venv\Scripts\pytest.exe backend\tests\test_smoke_pipeline.py -v

# macOS / Linux
PYTHONPATH=backend pytest backend/tests/test_smoke_pipeline.py -v
```

Build the frontend production bundle:
```bash
cd frontend && npm run build
```

---

## Production Deployment

This repository ships a multi-stage [`Dockerfile`](Dockerfile) that compiles `frontend/dist` and serves both the React SPA and FastAPI + FFmpeg backend from one origin.

1. **Hugging Face Spaces (Recommended Free Tier — 16 GB RAM, 2 vCPU):**
   - Create a **Docker Space** → set Variable `PORT=7860` → add `GEMINI_API_KEY`, `POLLINATIONS_API_KEY`, and `PIXABAY_API_KEY` under **Settings → Variables and secrets** → push `main`.
2. **Render (`render.yaml`) — Live at [limecut-studio.onrender.com](https://limecut-studio.onrender.com/):**
   - **New + → Blueprint** (or **Web Service → Docker**) → supply your API keys in Environment Variables. On Render's 512 MB free tier, keep **Output Resolution** set to **480p** (auto-selected when `RENDER=true`).
3. **Railway / Fly.io:**
   - Auto-detects [`Dockerfile`](Dockerfile), binds `$PORT`, and probes `/healthz`.

---

## Credits & License

- **License:** [MIT](LICENSE)
- **Media & Voices:** Stock clips/photos via **Pixabay** and **Pexels** (per-clip creator attributions are surfaced in the UI); AI visuals via **Pollinations.ai**; neural speech via **edge-tts**; bundled ambient BGM loops & transition whoosh SFX generated locally via NumPy + FFmpeg (`backend/scripts/generate_bundled_audio.py`).
