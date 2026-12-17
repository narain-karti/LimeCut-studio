"""Structured storyboard generator: Gemini 2.5 Flash primary with Pollinations Text LLM fallback."""

from __future__ import annotations

import json
import re

import httpx
from google import genai
from google.genai import types

from app.config import settings
from app.schemas import StoryboardDraft, StoryboardRequest

WORD_BUDGETS: dict[int, tuple[int, int]] = {
    3: (16, 22),
    4: (12, 17),
    5: (9, 13),
}


def _build_prompt(req: StoryboardRequest) -> str:
    min_w, max_w = WORD_BUDGETS.get(req.scene_count, (12, 17))
    style_clause = (
        f"Preferred visual aesthetic: {req.style_hint}."
        if req.style_hint
        else "Choose one cohesive cinematic visual aesthetic."
    )

    if req.visual_mode == "ai_image":
        media_rule = 'Set media_type="image" for every scene.'
    elif req.visual_mode == "stock_video":
        media_rule = 'Set media_type="video" for every scene.'
    else:
        media_rule = (
            'Mix media_type thoughtfully across scenes using both "image" (conceptual/illustrated shots) '
            'and "video" (real-world motion shots) so the video feels richly edited.'
        )

    return (
        f"Create a high-retention {req.scene_count}-scene short-video storyboard about:\n"
        f'"{req.topic}"\n\n'
        "Strict rules:\n"
        f"1. Produce EXACTLY {req.scene_count} scenes numbered 1 through {req.scene_count}.\n"
        f"2. Each scene's narration MUST be {min_w}-{max_w} words of crisp, natural spoken English "
        "so the whole video runs 18-27 seconds.\n"
        "3. Scene 1 must open with an immediate curiosity hook (never start with 'Welcome' or 'In this video').\n"
        "4. visual_prompt must describe concrete subject, framing, lighting, and atmosphere without text-on-screen instructions.\n"
        "5. stock_query must be a concise 2-4 word concrete noun/action phrase suitable for stock video search.\n"
        "6. chapter_label should be a 1-3 word uppercase badge (e.g., 'THE SPARK', '400°C VENTS').\n"
        "7. Include callout_stat and callout_label on 1-2 scenes ONLY when a concrete number/metric fits naturally; otherwise leave null.\n"
        "8. Vary camera_motion across image scenes (zoom_in, zoom_out, pan_left, pan_right).\n"
        f"9. {media_rule}\n"
        f"10. {style_clause}"
    )


def _sanitize_storyboard_payload(raw: dict) -> dict:
    """Clamp string lengths from unconstrained JSON LLMs before Pydantic validation."""
    if isinstance(raw.get("title"), str):
        raw["title"] = raw["title"].strip()[:80]
    if isinstance(raw.get("visual_style_guide"), str):
        raw["visual_style_guide"] = raw["visual_style_guide"].strip()[:240]
    if raw.get("suggested_bgm_mood") not in ("upbeat_tech", "cinematic_ambient", "lofi_curiosity", "warm_story"):
        raw["suggested_bgm_mood"] = "lofi_curiosity"

    for s in raw.get("scenes", []):
        if not isinstance(s, dict):
            continue
        if isinstance(s.get("chapter_label"), str):
            s["chapter_label"] = s["chapter_label"].strip()[:40]
        if isinstance(s.get("callout_stat"), str):
            val = s["callout_stat"].strip()[:24]
            s["callout_stat"] = val or None
        if isinstance(s.get("callout_label"), str):
            val = s["callout_label"].strip()[:32]
            s["callout_label"] = val or None
        if isinstance(s.get("stock_query"), str):
            s["stock_query"] = s["stock_query"].strip()[:120]
        if isinstance(s.get("visual_prompt"), str):
            s["visual_prompt"] = s["visual_prompt"].strip()[:600]
        if isinstance(s.get("narration"), str):
            s["narration"] = s["narration"].strip()[:500]
        if s.get("camera_motion") not in ("zoom_in", "zoom_out", "pan_left", "pan_right", "static"):
            s["camera_motion"] = "zoom_in"
        if s.get("media_type") not in ("image", "video"):
            s["media_type"] = "image"
    return raw


def _normalize_draft(draft: StoryboardDraft, req: StoryboardRequest) -> StoryboardDraft:
    normalized_scenes = draft.scenes[: req.scene_count]
    for idx, scene in enumerate(normalized_scenes, start=1):
        scene.scene_number = idx
        if req.visual_mode == "ai_image":
            scene.media_type = "image"
        elif req.visual_mode == "stock_video":
            scene.media_type = "video"
    draft.scenes = normalized_scenes
    return draft


def _generate_with_gemini(req: StoryboardRequest, prompt: str) -> StoryboardDraft:
    if not settings.gemini_api_key:
        raise RuntimeError("GEMINI_API_KEY not configured")

    client = genai.Client(api_key=settings.gemini_api_key)
    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=StoryboardDraft,
            temperature=0.7,
        ),
    )
    draft: StoryboardDraft | None = getattr(response, "parsed", None)
    if draft is None:
        if not response.text:
            raise RuntimeError("Gemini returned an empty response.")
        draft = StoryboardDraft.model_validate_json(response.text)
    return _normalize_draft(draft, req)


def _generate_with_pollinations(req: StoryboardRequest, prompt: str) -> StoryboardDraft:
    schema_hint = json.dumps(StoryboardDraft.model_json_schema(), indent=2)
    system_msg = (
        "You are a concise short-video director. Output ONLY valid JSON matching this JSON schema, "
        "with no markdown code fences or extra commentary:\n"
        f"{schema_hint}"
    )
    headers = {"Content-Type": "application/json"}
    if settings.pollinations_api_key:
        headers["Authorization"] = f"Bearer {settings.pollinations_api_key}"

    resp = httpx.post(
        "https://gen.pollinations.ai/v1/chat/completions",
        headers=headers,
        json={
            "model": "openai",
            "temperature": 0.65,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": system_msg},
                {"role": "user", "content": prompt},
            ],
        },
        timeout=httpx.Timeout(40.0, connect=8.0),
    )
    resp.raise_for_status()
    content = resp.json()["choices"][0]["message"]["content"].strip()
    content = re.sub(r"^```(?:json)?\s*|\s*```$", "", content, flags=re.DOTALL).strip()
    parsed_dict = _sanitize_storyboard_payload(json.loads(content))
    draft = StoryboardDraft.model_validate(parsed_dict)
    return _normalize_draft(draft, req)


def generate_storyboard(req: StoryboardRequest) -> tuple[StoryboardDraft, str]:
    """Generate an editable storyboard via Gemini 2.5 Flash, falling back to Pollinations Text LLM if unavailable."""
    prompt = _build_prompt(req)

    gemini_err: Exception | None = None
    if settings.gemini_api_key:
        try:
            return _generate_with_gemini(req, prompt), "gemini-2.5-flash"
        except Exception as exc:
            gemini_err = exc

    try:
        return _generate_with_pollinations(req, prompt), "pollinations-openai (fallback)"
    except Exception as poly_err:
        if gemini_err:
            raise RuntimeError(f"Gemini error ({gemini_err}); Pollinations fallback error ({poly_err})") from poly_err
        raise RuntimeError(f"Storyboard generation failed: {poly_err}") from poly_err
