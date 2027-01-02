"""AI Designer and AI Critic for DSFGDL.

The module uses an OpenAI-compatible Chat Completions endpoint. It emits a
validated, renderer-independent decoration plan; conversion to native GD
level objects is handled by a separate adapter.
"""
from __future__ import annotations

import base64
import json
import math
import os
import re
import urllib.error
import urllib.request
from typing import Any

from style_profiles import describe_style_mix, normalize_style_mix
from visual_reference_library import retrieve_visual_references

ALLOWED_OBJECT_TYPES = {"block", "spike", "slope", "decoration", "glow", "saw", "text", "line"}
ALLOWED_LEVELS = {"low", "medium", "high"}
ALLOWED_RESPONSE_FORMATS = {"json_object", "auto", "none", "off"}
MAX_OBJECTS = 3000
MAX_IMAGE_BYTES = 8 * 1024 * 1024


class AIError(RuntimeError):
    pass


def _response_format_mode(override: str | None = None) -> str:
    raw = (override if override is not None else os.getenv("DSFGDL_RESPONSE_FORMAT", "json_object")).strip().lower()
    if not raw:
        return "json_object"
    if raw not in ALLOWED_RESPONSE_FORMATS:
        raise AIError(
            "DSFGDL_RESPONSE_FORMAT must be one of: json_object, auto, none, off."
        )
    return raw


def get_provider_diagnostics() -> dict[str, Any]:
    """Return non-secret AI provider configuration diagnostics."""
    base = os.getenv("DSFGDL_API_BASE_URL", "https://generativelanguage.googleapis.com/v1beta/openai").rstrip("/")
    key = (os.getenv("GEMINI_API_KEY", "").strip() or os.getenv("DSFGDL_API_KEY", "").strip())
    model = os.getenv("DSFGDL_MODEL", "gemini-helium").strip() or "gemini-helium"
    vision_model = os.getenv("DSFGDL_VISION_MODEL", "").strip() or model
    try:
        resp_fmt = _response_format_mode()
        resp_fmt_valid = True
    except AIError:
        resp_fmt = os.getenv("DSFGDL_RESPONSE_FORMAT", "").strip()
        resp_fmt_valid = False
    return {
        "provider": "Gemini API",
        "api_key_configured": bool(key),
        "api_base_url": base,
        "model": model,
        "vision_model": vision_model,
        "response_format": resp_fmt,
        "response_format_valid": resp_fmt_valid,
    }


def _config() -> tuple[str, str, str]:
    base = os.getenv("DSFGDL_API_BASE_URL", "https://generativelanguage.googleapis.com/v1beta/openai").rstrip("/")
    key = (os.getenv("GEMINI_API_KEY", "").strip() or os.getenv("DSFGDL_API_KEY", "").strip())
    model = os.getenv("DSFGDL_MODEL", "gemini-helium").strip() or "gemini-helium"
    if not key:
        raise AIError("GEMINI_API_KEY (or legacy DSFGDL_API_KEY) is not set. Configure a Gemini API key from Google AI Studio.")
    return base, key, model


def _strip_json_fences(content: str) -> str:
    stripped = content.strip()
    if stripped.startswith("```"):
        stripped = re.sub(r"^```(?:json)?\s*\n?", "", stripped, flags=re.IGNORECASE)
        stripped = re.sub(r"\n?```\s*$", "", stripped)
        return stripped.strip()
    if not stripped.startswith("{") and "{" in stripped and "}" in stripped:
        start = stripped.find("{")
        end = stripped.rfind("}")
        if end > start:
            return stripped[start : end + 1].strip()
    return stripped


def _parse_finite_float(value: Any, field: str, index: int) -> float:
    if isinstance(value, bool):
        raise AIError(f"Object {index} field {field} must be numeric, not boolean.")
    try:
        num = float(value)
    except (TypeError, ValueError) as exc:
        raise AIError(f"Object {index} field {field} must be numeric.") from exc
    if not math.isfinite(num):
        raise AIError(f"Object {index} field {field} must be finite.")
    return num


def _send_chat_request(
    base: str,
    key: str,
    payload: dict[str, Any],
) -> dict[str, Any]:
    req = urllib.request.Request(
        base + "/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=120) as response:
        return json.loads(response.read().decode("utf-8"))


def _chat(
    messages: list[dict[str, Any]],
    *,
    model: str | None = None,
    response_format: str | None = None,
) -> dict[str, Any]:
    base, key, default_model = _config()
    mode = _response_format_mode(response_format)
    payload: dict[str, Any] = {
        "model": model or default_model,
        "messages": messages,
        "temperature": 0.35,
    }
    if mode in {"json_object", "auto"}:
        payload["response_format"] = {"type": "json_object"}

    try:
        data = _send_chat_request(base, key, payload)
    except urllib.error.HTTPError as exc:
        detail = exc.read(2000).decode("utf-8", "replace")
        if (
            mode == "auto"
            and exc.code == 400
            and ("response_format" in detail.lower() or "json_object" in detail.lower())
        ):
            payload.pop("response_format", None)
            try:
                data = _send_chat_request(base, key, payload)
            except urllib.error.HTTPError as retry_exc:
                retry_detail = retry_exc.read(2000).decode("utf-8", "replace")
                raise AIError(f"AI provider returned HTTP {retry_exc.code}: {retry_detail}") from retry_exc
            except (urllib.error.URLError, TimeoutError) as retry_exc:
                raise AIError(f"Could not reach AI provider: {retry_exc}") from retry_exc
        else:
            raise AIError(f"AI provider returned HTTP {exc.code}: {detail}") from exc
    except (urllib.error.URLError, TimeoutError) as exc:
        raise AIError(f"Could not reach AI provider: {exc}") from exc

    try:
        content = data["choices"][0]["message"]["content"]
        if not isinstance(content, str):
            raise TypeError("message content is not a string")
        result = json.loads(_strip_json_fences(content))
    except (KeyError, IndexError, TypeError, json.JSONDecodeError) as exc:
        raise AIError("AI provider returned an invalid JSON response.") from exc
    if not isinstance(result, dict):
        raise AIError("AI response must be a JSON object.")
    return result


def validate_decoration_plan(plan: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(plan, dict):
        raise AIError("Designer response must be a JSON object.")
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
        if "x" not in obj or "y" not in obj:
            raise AIError(f"Object {index} needs numeric x and y coordinates.")
        x = _parse_finite_float(obj["x"], "x", index)
        y = _parse_finite_float(obj["y"], "y", index)
        if not (-100000 <= x <= 100000 and -100000 <= y <= 100000):
            raise AIError(f"Object {index} has coordinates outside the allowed range.")
        color = obj.get("color", "#FFFFFF")
        if not isinstance(color, str) or not re.fullmatch(r"#[0-9A-Fa-f]{6}", color):
            raise AIError(f"Object {index} has an invalid hex color.")
        scale = _parse_finite_float(obj.get("scale", 1.0), "scale", index)
        rotation = _parse_finite_float(obj.get("rotation", 0.0), "rotation", index)
        opacity = _parse_finite_float(obj.get("opacity", 1.0), "opacity", index)
        entry = {
            "type": kind,
            "x": x,
            "y": y,
            "color": color.upper(),
            "scale": min(10.0, max(0.1, scale)),
            "rotation": rotation % 360,
            "opacity": min(1.0, max(0.0, opacity)),
            "layer": str(obj.get("layer", "decoration"))[:40],
            "group": str(obj.get("group", ""))[:40],
            "ldm": bool(obj.get("ldm", False)),
        }
        if kind == "text" and "text" in obj:
            entry["text"] = str(obj["text"])[:200]
        clean.append(entry)
    return {"objects": clean, "notes": str(plan.get("notes", ""))[:2000]}


def _normalize_control_level(value: Any, field: str, default: str = "medium") -> str:
    if value is None:
        return default
    if not isinstance(value, str) or value.lower() not in ALLOWED_LEVELS:
        raise AIError(f"{field} must be one of: low, medium, high.")
    return value.lower()


def design_section(request: dict[str, Any]) -> dict[str, Any]:
    try:
        style_mix = normalize_style_mix(request.get("style_mix", {"Modern Glow": 100}))
    except ValueError as exc:
        raise AIError(str(exc)) from exc

    raw_budget = request.get("object_budget", 500)
    if isinstance(raw_budget, bool):
        raise AIError("object_budget must be an integer.")
    try:
        budget = int(raw_budget)
    except (TypeError, ValueError) as exc:
        raise AIError("object_budget must be an integer.") from exc

    detail = _normalize_control_level(request.get("detail"), "detail")
    density = _normalize_control_level(request.get("density"), "density")

    # Internal VRL: only curated, real screenshot files are eligible.
    references = retrieve_visual_references(
        style_mix=style_mix,
        instructions=request.get("instructions", ""),
        section=request.get("section", {}),
        detail=detail,
        density=density,
        limit=3,
    )
    context = {
        "section": request.get("section", {}),
        "style_mix": style_mix,
        "style_definitions": describe_style_mix(style_mix),
        "user_instructions": request.get("instructions", ""),
        "object_budget": min(MAX_OBJECTS, max(1, budget)),
        "detail": detail,
        "density": density,
        "existing_decoration": request.get("existing_decoration", []),
        "visual_references": [
            {key: ref[key] for key in ("reference_id", "description", "styles", "tags")}
            for ref in references
        ],
    }
    user_content: list[dict[str, Any]] = [{
        "type": "text",
        "text": json.dumps(context, ensure_ascii=False),
    }]
    for reference in references:
        user_content.append({
            "type": "image_url",
            "image_url": {"url": reference["data_url"], "detail": "high"},
        })

    messages = [
        {"role": "system", "content": (
            "You are DSFGDL AI Designer, a Geometry Dash decoration designer. "
            "Return ONLY a JSON object with keys objects and notes. objects must be an array. "
            "Each object must use type from block, spike, slope, decoration, glow, saw, text, line; "
            "numeric x and y; optional color as #RRGGBB, scale, rotation, opacity, layer, group, ldm (boolean), "
            "and optional text (for type=text). "
            "Create decoration only: do not alter gameplay, routes, hazards, hitboxes, or timing. "
            "Respect the object budget, detail/density settings, and section bounds. Prefer coherent, readable decoration. "
            "Mark non-essential accent/glow layers with ldm=true for Low Detail Mode organization. "
            "Treat the supplied style definitions and percentages as the visual design specification. "
            "Blend styles proportionally; do not let a minority style dominate the section. "
            "Study the attached real Geometry Dash screenshots for actual in-game decoration language, shapes, layering, "
            "color relationships, and density. Adapt their visual techniques to this section; never copy a whole layout, "
            "coordinates, level identity, or gameplay. If no screenshots are attached, use your own design judgment. "
            "Do not mention the private reference library to the user."
        )},
        {"role": "user", "content": user_content},
    ]
    return validate_decoration_plan(_chat(messages))


def inspect_designer_screenshot(request: dict[str, Any]) -> dict[str, Any]:
    """Let Designer inspect a screenshot and report visible decoration problems only."""
    image_b64 = request.get("screenshot_base64", "")
    if not isinstance(image_b64, str) or not image_b64:
        raise AIError("Designer screenshot inspection requires screenshot_base64.")
    try:
        raw = base64.b64decode(image_b64, validate=True)
    except ValueError as exc:
        raise AIError("Screenshot is not valid base64.") from exc
    if not raw:
        raise AIError("Screenshot image is empty.")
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
            "You are DSFGDL AI Designer inspecting your own Geometry Dash decoration screenshot. "
            "This is a visual inspection request, not a conversation and not a request to redesign. "
            "Identify only observable decoration problems: unfinished/plain gameplay blocks, "
            "missing or inconsistent outlines, weak or excessive glow, awkward spacing, empty "
            "background areas, style mismatch, visual clutter, and decoration that obscures gameplay. "
            "Do not invent problems; distinguish definite issues from optional stylistic suggestions. "
            "Never recommend changing original gameplay, routes, hitboxes, object positions, or timing. "
            "Return JSON with summary (string), issues (array of objects with severity, area, "
            "problem, and suggested_fix), and strengths (array of strings)."
        )},
        {"role": "user", "content": [
            {"type": "text", "text": json.dumps({
                "section": request.get("section", {}),
                "style_mix": style_mix,
                "style_definitions": describe_style_mix(style_mix),
                "design_instructions": request.get("instructions", ""),
                "inspection_note": "Analyze this screenshot and point out what visibly needs improvement. Do not redesign it.",
            }, ensure_ascii=False)},
            {"type": "image_url", "image_url": {"url": f"data:{mime};base64,{image_b64}"}},
        ]},
    ]
    result = _chat(messages, model=model)
    if not isinstance(result.get("issues", []), list):
        raise AIError("Designer inspection field issues must be an array.")
    if not isinstance(result.get("strengths", []), list):
        raise AIError("Designer inspection field strengths must be an array.")
    clean_issues = []
    for item in result.get("issues", [])[:30]:
        if isinstance(item, dict):
            severity = str(item.get("severity", "suggestion")).lower()
            if severity not in {"critical", "major", "minor", "suggestion"}:
                severity = "suggestion"
            clean_issues.append({
                "severity": severity,
                "area": str(item.get("area", ""))[:160],
                "problem": str(item.get("problem", ""))[:500],
                "suggested_fix": str(item.get("suggested_fix", ""))[:500],
            })
    return {
        "summary": str(result.get("summary", ""))[:1200],
        "issues": clean_issues,
        "strengths": [str(x)[:300] for x in result.get("strengths", [])[:20]],
    }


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
    raw_score = result.get("score", 0)
    if isinstance(raw_score, bool) or raw_score is None:
        score = 0
    else:
        try:
            score_val = float(raw_score)
            score = max(0, min(100, int(round(score_val)))) if math.isfinite(score_val) else 0
        except (TypeError, ValueError):
            score = 0
    return {
        "approved": result["approved"],
        "score": score,
        "issues": [str(x)[:500] for x in result.get("issues", [])[:30]],
        "revision_instructions": [str(x)[:500] for x in result.get("revision_instructions", [])[:30]],
    }


def chat_with_designer(request: dict[str, Any]) -> dict[str, Any]:
    """Conversational Designer response, separate from generating a decoration plan."""
    message = request.get("message")
    if not isinstance(message, str) or not message.strip():
        raise AIError("Ask AI requires a non-empty message.")
    if len(message) > 4000:
        raise AIError("Ask AI message exceeds the 4000 character limit.")
    history = request.get("history", [])
    if not isinstance(history, list):
        raise AIError("Ask AI history must be an array.")
    messages = [{
        "role": "system",
        "content": (
            "You are DSFGDL AI Designer, a Geometry Dash decoration specialist. "
            "Talk naturally and concisely with the user about their level, decoration, "
            "composition, styles, and design decisions. Ask a focused follow-up only when "
            "needed. Do not claim to have edited, exported, or inspected a screenshot unless "
            "that action actually occurred. Protect gameplay, hitboxes, routes, and timing. "
            "Return JSON with one string field named reply."
        ),
    }]
    for item in history[-12:]:
        if not isinstance(item, dict):
            continue
        role = item.get("role")
        content = item.get("content")
        if role in {"user", "assistant"} and isinstance(content, str) and content.strip():
            messages.append({"role": role, "content": content[:4000]})
    messages.append({"role": "user", "content": message.strip()})
    result = _chat(messages)
    reply = result.get("reply")
    if not isinstance(reply, str) or not reply.strip():
        raise AIError("Designer returned an empty chat reply.")
    return {"reply": reply[:4000]}


def critique_decoration_plan(request: dict[str, Any]) -> dict[str, Any]:
    """Critic reviews a Designer plan without requiring a screenshot."""
    plan = request.get("decoration_plan")
    if not isinstance(plan, dict) or not isinstance(plan.get("objects"), list):
        raise AIError("Critic requires a decoration_plan with an objects array.")
    try:
        style_mix = normalize_style_mix(request.get("style_mix", {"Modern Glow": 100}))
    except ValueError as exc:
        raise AIError(str(exc)) from exc
    messages = [
        {"role": "system", "content": (
            "You are DSFGDL AI Critic, an independent Geometry Dash decoration reviewer. "
            "Review the Designer's proposed decoration plan for coherent composition, "
            "readability, object variety, style adherence, sensible density, and clear gameplay. "
            "You are not the Designer: do not generate objects or rewrite the plan. "
            "Be specific and fair; do not invent visual facts that cannot be inferred from the "
            "plan. Check coordinates against the supplied section bounds when available. "
            "Never suggest changing original gameplay, routes, hitboxes, object positions, or timing. "
            "Return JSON with approved (boolean), score (0-100), issues (array of concise strings), "
            "and revision_instructions (array of actionable instructions for Designer)."
        )},
        {"role": "user", "content": json.dumps({
            "section": request.get("section", {}),
            "style_mix": style_mix,
            "style_definitions": describe_style_mix(style_mix),
            "decoration_plan": plan,
            "review_round": request.get("review_round", 1),
        }, ensure_ascii=False)},
    ]
    result = _chat(messages)
    if not isinstance(result.get("approved"), bool):
        raise AIError("Critic response is missing boolean approved.")
    for field in ("issues", "revision_instructions"):
        if not isinstance(result.get(field, []), list):
            raise AIError(f"Critic response field {field} must be an array.")
    try:
        score_value = float(result.get("score", 0))
        score = max(0, min(100, int(round(score_value)))) if math.isfinite(score_value) else 0
    except (TypeError, ValueError):
        score = 0
    return {
        "approved": result["approved"],
        "score": score,
        "issues": [str(x)[:500] for x in result.get("issues", [])[:30]],
        "revision_instructions": [str(x)[:500] for x in result.get("revision_instructions", [])[:30]],
    }


def run_designer_critic_cycle(request: dict[str, Any]) -> dict[str, Any]:
    """Run Designer -> Critic -> optional Designer revision, returning an auditable dialogue."""
    plan = design_section(request)
    dialogue = [{
        "speaker": "Designer",
        "message": plan.get("notes") or f"Created a first decoration pass with {len(plan['objects'])} objects.",
    }]
    critique = None
    max_rounds = 2
    for review_round in range(1, max_rounds + 1):
        critique = critique_decoration_plan({
            "section": request.get("section", {}),
            "style_mix": request.get("style_mix", {"Modern Glow": 100}),
            "decoration_plan": plan,
            "review_round": review_round,
        })
        critic_message = (
            f"Review {review_round}: score {critique['score']}/100; "
            + ("approved." if critique["approved"] else "needs revision.")
        )
        if critique["issues"]:
            critic_message += " " + " ".join(critique["issues"][:5])
        dialogue.append({"speaker": "Critic", "message": critic_message[:1800]})
        if critique["approved"] or review_round == max_rounds:
            break
        plan = revise_section({
            **request,
            "decoration_plan": plan,
            "critique": critique,
        })
        dialogue.append({
            "speaker": "Designer",
            "message": plan.get("notes") or f"Applied Critic feedback in revision {review_round}.",
        })
    return {
        "plan": plan,
        "critique": critique,
        "dialogue": dialogue,
        "review_rounds": review_round,
    }


def revise_section(request: dict[str, Any]) -> dict[str, Any]:
    plan = request.get("decoration_plan")
    critique = request.get("critique")
    if not isinstance(plan, dict) or not isinstance(critique, dict):
        raise AIError("revise requires decoration_plan and critique objects.")
    revised_request = dict(request)
    revised_request["existing_decoration"] = plan.get("objects", [])
    feedback = [str(x).strip() for x in critique.get("revision_instructions", []) if str(x).strip()]
    issues = [str(x).strip() for x in critique.get("issues", []) if str(x).strip()]
    base_instructions = str(request.get("instructions", "")).strip()
    parts = [base_instructions] if base_instructions else []
    if issues:
        parts.append("Critic-identified issues:\n- " + "\n- ".join(issues))
    if feedback:
        parts.append(
            "Apply these AI Critic corrections while preserving the existing design direction:\n- "
            + "\n- ".join(feedback)
        )
    revised_request["instructions"] = "\n\n".join(parts)
    return design_section(revised_request)
