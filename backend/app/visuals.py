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

from app.config import ASPECT_DIMENSIONS, CACHE_DIR, settings
from app.image_prep import create_fallback_card, prepare_scene_image
from app.schemas import AspectRatio, MediaType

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
    headers = {}
    if settings.pollinations_api_key:
        headers["Authorization"] = f"Bearer {settings.pollinations_api_key}"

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


async def _search_pexels_video(query: str, aspect: AspectRatio) -> Optional[tuple[str, str]]:
    if not settings.pexels_api_key:
        return None
    orientation = "portrait" if aspect == "9:16" else "landscape"
    cache_key = f"pexels_vid:{orientation}:{query.lower().strip()}"
    cached = _read_cache(cache_key)
    if cached:
        return cached["url"], cached["attr"]

    headers = {"Authorization": settings.pexels_api_key}
    params = {"query": query, "orientation": orientation, "per_page": 5, "size": "medium"}
    async with httpx.AsyncClient(timeout=httpx.Timeout(15.0, connect=6.0)) as client:
        resp = await client.get("https://api.pexels.com/videos/search", headers=headers, params=params)
        if resp.status_code != 200:
            return None
        videos = resp.json().get("videos", [])

    for vid in videos:
        files = [f for f in vid.get("video_files", []) if f.get("file_type") == "video/mp4" and f.get("link")]
        if not files:
            continue
        # Pick smallest file that is still >= 720px wide/tall for fast downloads
        files.sort(key=lambda f: f.get("width", 0))
        chosen = next((f for f in files if (f.get("width") or 0) >= 720 or (f.get("height") or 0) >= 720), files[-1])
        author = vid.get("user", {}).get("name", "Pexels Creator")
        attr = f"Video: {author} via Pexels"
        _write_cache(cache_key, {"url": chosen["link"], "attr": attr})
        return chosen["link"], attr
    return None


async def _search_pexels_photo(query: str, aspect: AspectRatio) -> Optional[tuple[str, str]]:
    if not settings.pexels_api_key:
        return None
    orientation = "portrait" if aspect == "9:16" else "landscape"
    cache_key = f"pexels_img:{orientation}:{query.lower().strip()}"
    cached = _read_cache(cache_key)
    if cached:
        return cached["url"], cached["attr"]

    headers = {"Authorization": settings.pexels_api_key}
    params = {"query": query, "orientation": orientation, "per_page": 5}
    async with httpx.AsyncClient(timeout=httpx.Timeout(15.0, connect=6.0)) as client:
        resp = await client.get("https://api.pexels.com/v1/search", headers=headers, params=params)
        if resp.status_code != 200:
            return None
        photos = resp.json().get("photos", [])

    if photos:
        p = photos[0]
        url = p.get("src", {}).get("large2x") or p.get("src", {}).get("large")
        if url:
            attr = f"Photo: {p.get('photographer', 'Pexels Creator')} via Pexels"
            _write_cache(cache_key, {"url": url, "attr": attr})
            return url, attr
    return None


async def _search_pixabay_video(query: str, aspect: AspectRatio) -> Optional[tuple[str, str]]:
    if not settings.pixabay_api_key:
        return None
    cache_key = f"pixabay_vid:{aspect}:{query.lower().strip()}"
    cached = _read_cache(cache_key)
    if cached:
        return cached["url"], cached["attr"]

    params = {
        "key": settings.pixabay_api_key,
        "q": query[:95],
        "per_page": 8,
        "safesearch": "true",
    }
    async with httpx.AsyncClient(timeout=httpx.Timeout(15.0, connect=6.0)) as client:
        resp = await client.get("https://pixabay.com/api/videos/", params=params)
        if resp.status_code != 200:
            return None
        hits = resp.json().get("hits", [])

    for hit in hits:
        vids = hit.get("videos", {})
        for tier in ("medium", "large", "small"):
            cand = vids.get(tier)
            if cand and cand.get("url"):
                attr = f"Video: {hit.get('user', 'Pixabay Creator')} via Pixabay"
                _write_cache(cache_key, {"url": cand["url"], "attr": attr})
                return cand["url"], attr
    return None


async def _search_pixabay_photo(query: str, aspect: AspectRatio) -> Optional[tuple[str, str]]:
    if not settings.pixabay_api_key:
        return None
    orientation = "vertical" if aspect == "9:16" else "horizontal"
    cache_key = f"pixabay_img:{orientation}:{query.lower().strip()}"
    cached = _read_cache(cache_key)
    if cached:
        return cached["url"], cached["attr"]

    params = {
        "key": settings.pixabay_api_key,
        "q": query[:95],
        "image_type": "photo",
        "orientation": orientation,
        "per_page": 5,
        "safesearch": "true",
    }
    async with httpx.AsyncClient(timeout=httpx.Timeout(15.0, connect=6.0)) as client:
        resp = await client.get("https://pixabay.com/api/", params=params)
        if resp.status_code != 200:
            return None
        hits = resp.json().get("hits", [])

    if hits:
        hit = hits[0]
        url = hit.get("largeImageURL") or hit.get("webformatURL")
        if url:
            attr = f"Photo: {hit.get('user', 'Pixabay Creator')} via Pixabay"
            _write_cache(cache_key, {"url": url, "attr": attr})
            return url, attr
    return None


async def _download_file(url: str, dest: Path, expected_prefix: str) -> bool:
    async with httpx.AsyncClient(timeout=httpx.Timeout(35.0, connect=8.0), follow_redirects=True) as client:
        resp = await client.get(url)
        if resp.status_code != 200 or not resp.content:
            return False
        ctype = resp.headers.get("content-type", "")
        if expected_prefix == "image/" and ctype and not ctype.startswith("image/"):
            return False
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(resp.content)
        return True


async def fetch_scene_visual(
    visual_prompt: str,
    stock_query: str,
    visual_style_guide: str,
    media_type: MediaType,
    aspect_ratio: AspectRatio,
    scene_number: int,
    out_dir: Path,
    seed_offset: int = 0,
) -> tuple[Path, bool, str]:
    """Fetch and prepare a scene's visual (image or video) with automatic fallback cascade.

    Returns (prepared_asset_path, is_video, attribution_label).
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    tw, th = ASPECT_DIMENSIONS[aspect_ratio]
    seed_base = int(hashlib.md5(f"{visual_prompt}:{scene_number}".encode()).hexdigest()[:6], 16)
    seed = seed_base + seed_offset

    # 1. Stock Video branch
    if media_type == "video":
        found = await _search_pexels_video(stock_query, aspect_ratio) or await _search_pixabay_video(
            stock_query, aspect_ratio
        )
        if found:
            vid_url, attr = found
            raw_vid = out_dir / f"scene_{scene_number}_raw.mp4"
            if await _download_file(vid_url, raw_vid, "video/"):
                return raw_vid, True, attr

    # 2. Pollinations AI Image branch (primary for image scenes, or fallback if stock video missing)
    full_prompt = f"{visual_prompt}. {visual_style_guide}".strip(" .")
    raw_img = out_dir / f"scene_{scene_number}_raw.jpg"
    prep_img = out_dir / f"scene_{scene_number}_prep.jpg"

    if await _fetch_pollinations_image(full_prompt, tw, th, seed, raw_img):
        prepare_scene_image(raw_img, prep_img, (tw, th))
        return prep_img, False, "Visual: Pollinations AI (Flux)"

    # 3. Stock Photo fallback (Pexels -> Pixabay)
    photo_found = await _search_pexels_photo(stock_query, aspect_ratio) or await _search_pixabay_photo(
        stock_query, aspect_ratio
    )
    if photo_found:
        img_url, attr = photo_found
        if await _download_file(img_url, raw_img, "image/"):
            prepare_scene_image(raw_img, prep_img, (tw, th))
            return prep_img, False, attr

    # 4. Offline-safe studio fallback card
    create_fallback_card(prep_img, (tw, th), scene_number, stock_query)
    return prep_img, False, "Visual: LimeCut Fallback Frame"
