"""Hybrid visual fetcher: Pollinations AI images, Pexels & Pixabay stock video/photos with 24h cache."""

from __future__ import annotations

import hashlib
import io
import json
import time
import urllib.parse
from pathlib import Path
from typing import Optional

import httpx
from PIL import Image

from app.config import CACHE_DIR, PEXELS_API_KEY, PIXABAY_API_KEY, POLLINATIONS_API_KEY, get_target_dimensions
from app.image_prep import create_fallback_card, prepare_scene_image
from app.schemas import AspectRatio, MediaType, VideoQuality

CACHE_FILE = CACHE_DIR / "media_cache.json"
CACHE_TTL_SEC = 24 * 3600


def _read_cache(key: str) -> Optional[dict]:
    if not CACHE_FILE.exists():
        return None
    try:
        data = json.loads(CACHE_FILE.read_text(encoding="utf-8"))
        entry = data.get(key)
        if entry and (time.time() - entry.get("ts", 0)) < CACHE_TTL_SEC:
            return entry.get("payload")
    except Exception:
        return None
    return None


def _write_cache(key: str, payload: dict) -> None:
    try:
        data = json.loads(CACHE_FILE.read_text(encoding="utf-8")) if CACHE_FILE.exists() else {}
    except Exception:
        data = {}
    data[key] = {"ts": time.time(), "payload": payload}
    CACHE_FILE.write_text(json.dumps(data, indent=2), encoding="utf-8")


async def _fetch_pollinations_image(
    prompt: str,
    width: int,
    height: int,
    seed: int,
    out_raw: Path,
) -> bool:
    """Fetch a generated AI image from Pollinations.ai and verify valid image bytes."""
    encoded = urllib.parse.quote(prompt[:420], safe="")
    url = (
        f"https://gen.pollinations.ai/image/{encoded}"
        f"?model=flux&width={width}&height={height}&seed={seed}&nologo=true"
    )
    headers = {"Authorization": f"Bearer {POLLINATIONS_API_KEY}"} if POLLINATIONS_API_KEY else {}

    timeout = httpx.Timeout(35.0, connect=8.0)
    async with httpx.AsyncClient(timeout=timeout, follow_redirects=True) as client:
        for attempt in range(2):
            try:
                resp = await client.get(url, headers=headers)
                if resp.status_code == 200 and resp.headers.get("content-type", "").startswith("image/"):
                    with Image.open(io.BytesIO(resp.content)) as im:
                        im.verify()
                    out_raw.write_bytes(resp.content)
                    return True
            except Exception:
                if attempt == 0:
                    continue
    return False


async def _search_stock(
    provider: str,
    kind: MediaType,
    query: str,
    aspect: AspectRatio,
    quality: VideoQuality = "720p",
) -> Optional[tuple[str, str]]:
    """Unified cached stock media lookup for Pexels and Pixabay (video or photo)."""
    is_portrait = aspect == "9:16"
    prefer_fhd = quality == "1080p"
    cache_key = f"{provider}_{kind}:{aspect}:{quality}:{query.lower().strip()}"
    cached = _read_cache(cache_key)
    if cached:
        return cached["url"], cached["attr"]

    result: Optional[tuple[str, str]] = None
    async with httpx.AsyncClient(timeout=httpx.Timeout(15.0, connect=6.0)) as client:
        if provider == "pexels" and PEXELS_API_KEY:
            orient = "portrait" if is_portrait else "landscape"
            endpoint = "https://api.pexels.com/videos/search" if kind == "video" else "https://api.pexels.com/v1/search"
            params = {"query": query, "orientation": orient, "per_page": 5}
            if kind == "video":
                params["size"] = "medium"
            resp = await client.get(endpoint, headers={"Authorization": PEXELS_API_KEY}, params=params)
            if resp.status_code == 200:
                data = resp.json()
                if kind == "video":
                    for vid in data.get("videos", []):
                        files = [f for f in vid.get("video_files", []) if f.get("file_type") == "video/mp4" and f.get("link")]
                        if files:
                            files.sort(key=lambda f: f.get("width", 0))
                            min_dim = 1080 if prefer_fhd else 720
                            chosen = next((f for f in files if (f.get("width") or 0) >= min_dim or (f.get("height") or 0) >= min_dim), files[-1])
                            result = (chosen["link"], f"Video: {vid.get('user', {}).get('name', 'Pexels Creator')} via Pexels")
                            break
                elif data.get("photos"):
                    p = data["photos"][0]
                    url = p.get("src", {}).get("large2x") or p.get("src", {}).get("large")
                    if url:
                        result = (url, f"Photo: {p.get('photographer', 'Pexels Creator')} via Pexels")

        elif provider == "pixabay" and PIXABAY_API_KEY:
            endpoint = "https://pixabay.com/api/videos/" if kind == "video" else "https://pixabay.com/api/"
            params: dict[str, str | int] = {"key": PIXABAY_API_KEY, "q": query[:95], "per_page": 6, "safesearch": "true"}
            if kind == "image":
                params["image_type"] = "photo"
                params["orientation"] = "vertical" if is_portrait else "horizontal"
            resp = await client.get(endpoint, params=params)
            if resp.status_code == 200:
                hits = resp.json().get("hits", [])
                if kind == "video":
                    for hit in hits:
                        vids = hit.get("videos", {})
                        if prefer_fhd:
                            cand = next(
                                (
                                    vids[t]
                                    for t in ("large", "medium", "small")
                                    if vids.get(t, {}).get("url") and 1080 <= (vids[t].get("width") or 0) <= 2560
                                ),
                                None,
                            ) or next((vids[t] for t in ("medium", "large", "small") if vids.get(t, {}).get("url")), None)
                        else:
                            cand = next(
                                (
                                    vids[t]
                                    for t in ("small", "medium", "tiny")
                                    if vids.get(t, {}).get("url") and (vids[t].get("width") or 0) <= 1280
                                ),
                                None,
                            ) or next((vids[t] for t in ("small", "medium", "large") if vids.get(t, {}).get("url")), None)
                        if cand:
                            result = (cand["url"], f"Video: {hit.get('user', 'Pixabay Creator')} via Pixabay")
                            break
                elif hits:
                    hit = hits[0]
                    url = hit.get("largeImageURL") or hit.get("webformatURL")
                    if url:
                        result = (url, f"Photo: {hit.get('user', 'Pixabay Creator')} via Pixabay")

    if result:
        _write_cache(cache_key, {"url": result[0], "attr": result[1]})
    return result


async def _download_file(url: str, dest: Path, expected_prefix: str, max_bytes: int = 30 * 1024 * 1024) -> bool:
    """Stream remote media straight to disk with a byte cap to keep RAM flat."""
    async with httpx.AsyncClient(timeout=httpx.Timeout(45.0, connect=8.0), follow_redirects=True) as client:
        async with client.stream("GET", url) as resp:
            if resp.status_code != 200:
                return False
            ctype = resp.headers.get("content-type", "")
            if expected_prefix == "image/" and ctype and not ctype.startswith("image/"):
                return False
            dest.parent.mkdir(parents=True, exist_ok=True)
            total = 0
            with open(dest, "wb") as fh:
                async for chunk in resp.aiter_bytes(chunk_size=65536):
                    total += len(chunk)
                    if total > max_bytes:
                        fh.close()
                        dest.unlink(missing_ok=True)
                        return False
                    fh.write(chunk)
            return total > 0


async def fetch_scene_visual(
    visual_prompt: str,
    stock_query: str,
    visual_style_guide: str,
    media_type: MediaType,
    aspect_ratio: AspectRatio,
    scene_number: int,
    out_dir: Path,
    seed_offset: int = 0,
    quality: VideoQuality = "720p",
) -> tuple[Path, bool, str]:
    """Fetch and prepare a scene's visual (image or video) with automatic fallback cascade."""
    out_dir.mkdir(parents=True, exist_ok=True)
    tw, th = get_target_dimensions(aspect_ratio, quality)
    seed_base = int(hashlib.md5(f"{visual_prompt}:{scene_number}".encode()).hexdigest()[:6], 16)
    seed = seed_base + seed_offset

    if media_type == "video":
        found = await _search_stock("pexels", "video", stock_query, aspect_ratio, quality) or await _search_stock(
            "pixabay", "video", stock_query, aspect_ratio, quality
        )
        if found:
            vid_url, attr = found
            raw_vid = out_dir / f"scene_{scene_number}_raw.mp4"
            if await _download_file(vid_url, raw_vid, "video/"):
                return raw_vid, True, attr

    full_prompt = f"{visual_prompt}. {visual_style_guide}".strip(" .")
    raw_img = out_dir / f"scene_{scene_number}_raw.jpg"
    prep_img = out_dir / f"scene_{scene_number}_prep.jpg"

    if await _fetch_pollinations_image(full_prompt, tw, th, seed, raw_img):
        prepare_scene_image(raw_img, prep_img, (tw, th))
        return prep_img, False, "Visual: Pollinations AI (Flux)"

    photo_found = await _search_stock("pexels", "image", stock_query, aspect_ratio, quality) or await _search_stock(
        "pixabay", "image", stock_query, aspect_ratio, quality
    )
    if photo_found:
        img_url, attr = photo_found
        if await _download_file(img_url, raw_img, "image/"):
            prepare_scene_image(raw_img, prep_img, (tw, th))
            return prep_img, False, attr

    create_fallback_card(prep_img, (tw, th), scene_number, stock_query)
    return prep_img, False, "Visual: LimeCut Fallback Frame"
