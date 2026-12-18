# Contributing to LimeCut Studio

Thank you for contributing to **LimeCut Studio**!

## Development Workflow

1. **Fork & Branch:** Fork `narain-karti/LimeCut-studio` and create a focused feature branch (`feat/...` or `fix/...`).
2. **Prerequisites:** Python `3.10+`, Node.js `20+`, and `ffmpeg` / `ffprobe` on `PATH`.
3. **Backend Setup:**
   ```bash
   cd backend
   python -m venv .venv
   # Windows: .venv\Scripts\activate  |  macOS/Linux: source .venv/bin/activate
   pip install -r requirements.txt
   cp .env.example .env
   ```
4. **Frontend Setup:**
   ```bash
   cd frontend
   npm install
   npm run dev
   ```

## Required Checks Before Opening a PR

- **Backend smoke test** (validates Pillow RGBA overlays, MoviePy 2.x timeline, FFmpeg audio mastering, `.srt` export, and `ffprobe` MP4 stream specs):
  ```bash
  PYTHONPATH=backend pytest backend/tests/test_smoke_pipeline.py -v
  ```
- **Frontend production build:**
  ```bash
  cd frontend && npm run build
  ```
- **Secret Hygiene:** Never commit `.env` files, API keys, or generated files inside `backend/workspace/`, `backend/outputs/`, or `backend/cache/`.

## Guidelines
- Keep code modular and minimal; avoid adding heavy dependencies when FFmpeg, Pillow, or Python stdlib already covers the task.
- Document any new environment variables in `backend/.env.example` and `README.md`.
