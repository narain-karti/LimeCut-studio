# Security Policy

## Reporting a Vulnerability
If you discover a security vulnerability in **LimeCut Studio**, please do **not** open a public issue with exploit details or exposed credentials. Contact the repository maintainer privately via GitHub Security Advisories (`Security → Advisories → New draft security advisory`).

## API Key & Deployment Hygiene
- All API keys (`GEMINI_API_KEY`, `POLLINATIONS_API_KEY`, `PIXABAY_API_KEY`, `PEXELS_API_KEY`, `JAMENDO_CLIENT_ID`) **must** live strictly in backend environment variables (`backend/.env` locally or platform secret managers in production).
- Never embed API keys in `frontend/` (`VITE_*` variables are bundled publicly into client JavaScript).
- `/api/health` exposes non-sensitive boolean availability flags only.
- Uploaded BGM tracks are validated for file extension, `15 MB` max size, and audio stream presence via `ffprobe`, while download/delete endpoints sanitize identifiers against path traversal.
