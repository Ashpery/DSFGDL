"""AI Designer and AI Critic for DSFGDL.

The module uses an OpenAI-compatible Chat Completions endpoint. It emits a
validated, renderer-independent decoration plan; conversion to native GD
level objects is handled by a separate adapter.
"""
from __future__ import annotations

import base64
import json
import os
import re
import urllib.error
import urllib.request
from typing import Any

from style_profiles import describe_style_mix, normalize_style_mix

ALLOWED_OBJECT_TYPES = {"block", "spike", "slope", "decoration", "glow", "saw", "text", "line"}
MAX_OBJECTS = 3000
MAX_IMAGE_BYTES = 8 * 1024 * 1024


class AIError(RuntimeError):
    pass


def _config() -> tuple[str, str, str]:
    base = os.getenv("DSFGDL_API_BASE_URL", "https://api.openai.com/v1").rstrip("/")
    key = os.getenv("DSFGDL_API_KEY", "")
    model = os.getenv("DSFGDL_MODEL", "gpt-4o-mini")
    if not key:
        raise AIError("DSFGDL_API_KEY is not set. Configure an API key for an OpenAI-compatible provider.")
    return base, key, model


def _chat(messages: list[dict[str, Any]], *, model: str | None = None) -> dict[str, Any]:
    base, key, default_model = _config()
    payload = {
        "model": model or default_model,
        "messages": messages,
        "temperature": 0.35,
        "response_format": {"type": "json_object"},
    }
    req = urllib.request.Request(
        base + "/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=120) as response:
            data = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read(2000).decode("utf-8", "replace")
        raise AIError(f"AI provider returned HTTP {exc.code}: {detail}") from exc
    except (urllib.error.URLError, TimeoutError) as exc:
        raise AIError(f"Could not reach AI provider: {exc}") from exc
    try:
        content = data["choices"][0]["message"]["content"]
        result = json.loads(content)
    except (KeyError, IndexError, TypeError, json.JSONDecodeError) as exc:
        raise AIError("AI provider returned an invalid JSON response.") from exc
    if not isinstance(result, dict):
        raise AIError("AI response must be a JSON object.")
    return result


def validate_decoration_plan(plan: dict[str, Any]) -> dict[str, Any]:
    objects = plan.get("objects")
    if not isinstance(objects, list):
        raise AIError("Designer response must contain an objects array.")
    if len(objects) > MAX_OBJECTS:
        raise AIError(f"Designer returned too many objects (limit: {MAX_OBJECTS}).")
    clean = []
    for index, obj in enumerate(objects):
        if not isinstance(obj, dict):
            raise AIError(f"Object {index} is not an object.")
        kind = obj.get("type")
        if kind not in ALLOWED_OBJECT_TYPES:
            raise AIError(f"Object {index} has unsupported type: {kind!r}.")
        try:
            x, y = float(obj["x"]), float(obj["y"])
        except (KeyError, TypeError, ValueError) as exc:
            raise AIError(f"Object {index} needs numeric x and y coordinates.") from exc
        if not (-100000 <= x <= 100000 and -100000 <= y <= 100000):
            raise AIError(f"Object {index} has coordinates outside the allowed range.")
        color = obj.get("color", "#FFFFFF")
        if not isinstance(color, str) or not re.fullmatch(r"#[0-9A-Fa-f]{6}", color):
            raise AIError(f"Object {index} has an invalid hex color.")
        clean.append({
            "type": kind, "x": x, "y": y, "color": color.upper(),
            "scale": min(10.0, max(0.1, float(obj.get("scale", 1.0)))),
            "rotation": float(obj.get("rotation", 0.0)) % 360,
            "opacity": min(1.0, max(0.0, float(obj.get("opacity", 1.0)))),
            "layer": str(obj.get("layer", "decoration"))[:40],
            "group": str(obj.get("group", ""))[:40],
        })
    return {"objects": clean, "notes": str(plan.get("notes", ""))[:2000]}


def design_section(request: dict[str, Any]) -> dict[str, Any]:
    try:
        style_mix = normalize_style_mix(request.get("style_mix", {"Modern Glow": 100}))
    except ValueError as exc:
        raise AIError(str(exc)) from exc
    context = {
        "section": request.get("section", {}),
        "style_mix": style_mix,
        "style_definitions": describe_style_mix(style_mix),
        "user_instructions": request.get("instructions", ""),
        "object_budget": min(MAX_OBJECTS, max(1, int(request.get("object_budget", 500)))),
        "existing_decoration": request.get("existing_decoration", []),
    }
    messages = [
        {"role": "system", "content": (
            "You are DSFGDL AI Designer, a Geometry Dash decoration designer. "
            "Return ONLY a JSON object with keys objects and notes. objects must be an array. "
            "Each object must use type from block, spike, slope, decoration, glow, saw, text, line; "
            "numeric x and y; optional color as #RRGGBB, scale, rotation, opacity, layer, group. "
            "Create decoration only: do not alter gameplay, routes, hazards, hitboxes, or timing. "
            "Respect the object budget and section bounds. Prefer coherent, readable decoration. "
            "Treat the supplied style definitions and percentages as the visual design specification. "
            "Blend styles proportionally; do not let a minority style dominate the section."
        )},
        {"role": "user", "content": json.dumps(context, ensure_ascii=False)},
    ]
    return validate_decoration_plan(_chat(messages))


def critique_section(request: dict[str, Any]) -> dict[str, Any]:
    image_b64 = request.get("screenshot_base64", "")
    if not isinstance(image_b64, str) or not image_b64:
        raise AIError("Critic requires screenshot_base64 containing a PNG or JPEG image.")
    try:
        raw = base64.b64decode(image_b64, validate=True)
    except ValueError as exc:
        raise AIError("Screenshot is not valid base64.") from exc
    if len(raw) > MAX_IMAGE_BYTES:
        raise AIError("Screenshot exceeds the 8 MB limit.")
    mime = request.get("image_mime", "image/png")
    if mime not in {"image/png", "image/jpeg", "image/webp"}:
        raise AIError("image_mime must be image/png, image/jpeg, or image/webp.")
    try:
        style_mix = normalize_style_mix(request.get("style_mix", {"Modern Glow": 100}))
    except ValueError as exc:
        raise AIError(str(exc)) from exc
    model = os.getenv("DSFGDL_VISION_MODEL") or None
    messages = [
        {"role": "system", "content": (
            "You are DSFGDL AI Critic. Review Geometry Dash decoration for visual quality, "
            "readability, consistency, composition, style adherence, and gameplay visibility. "
            "Do not edit the level. Return JSON with approved (boolean), score (0-100), "
            "issues (array of concise strings), and revision_instructions (array of actionable "
            "instructions for the Designer). Judge adherence to the supplied style definitions and "
            "their normalized proportions. Never suggest changing original gameplay or hitboxes."
        )},
        {"role": "user", "content": [
            {"type": "text", "text": json.dumps({
                "section": request.get("section", {}),
                "style_mix": style_mix,
                "style_definitions": describe_style_mix(style_mix),
                "previous_section_summary": request.get("previous_section_summary", ""),
                "decoration_plan": request.get("decoration_plan", {}),
            }, ensure_ascii=False)},
            {"type": "image_url", "image_url": {"url": f"data:{mime};base64,{image_b64}"}},
        ]},
    ]
    result = _chat(messages, model=model)
    if not isinstance(result.get("approved"), bool):
        raise AIError("Critic response is missing boolean approved.")
    for field in ("issues", "revision_instructions"):
        if not isinstance(result.get(field, []), list):
            raise AIError(f"Critic response field {field} must be an array.")
    return {
        "approved": result["approved"],
        "score": max(0, min(100, int(result.get("score", 0)))),
        "issues": [str(x)[:500] for x in result.get("issues", [])[:30]],
        "revision_instructions": [str(x)[:500] for x in result.get("revision_instructions", [])[:30]],
    }


def revise_section(request: dict[str, Any]) -> dict[str, Any]:
    plan = request.get("decoration_plan")
    critique = request.get("critique")
    if not isinstance(plan, dict) or not isinstance(critique, dict):
        raise AIError("revise requires decoration_plan and critique objects.")
    revised_request = dict(request)
    revised_request["existing_decoration"] = plan.get("objects", [])
    feedback = critique.get("revision_instructions", [])
    revised_request["instructions"] = (
        str(request.get("instructions", "")) +
        "\n\nApply these AI Critic corrections while preserving the existing design direction:\n- " +
        "\n- ".join(str(x) for x in feedback)
    )
    return design_section(revised_request)
