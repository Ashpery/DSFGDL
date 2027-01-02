"""Sequential Designer -> rendered preview -> Critic -> revision pipeline.

The renderer is injected by the host (Geode/editor integration). This module
never fabricates screenshots or treats an unrendered plan as reviewed.
"""
from __future__ import annotations

import base64
from typing import Any, Callable

from dsfgdl_ai import AIError, critique_section, design_section, revise_section
from gd_level import (
    ParsedLevel,
    analyze_level,
    apply_decoration_to_level,
    export_level,
)

PreviewRenderer = Callable[[dict[str, Any], dict[str, Any]], dict[str, Any]]
ProgressCallback = Callable[[dict[str, Any]], None]


class PipelineError(RuntimeError):
    """Raised when a section cannot complete the decoration workflow."""


def _emit(callback: ProgressCallback | None, event: dict[str, Any]) -> None:
    if callback is not None:
        callback(event)


def _preview_image(
    renderer: PreviewRenderer,
    section: dict[str, Any],
    plan: dict[str, Any],
) -> dict[str, str]:
    preview = renderer(section, plan)
    if not isinstance(preview, dict):
        raise PipelineError("Preview renderer must return an object.")
    screenshot = preview.get("screenshot_base64")
    mime = preview.get("image_mime", "image/png")
    if not isinstance(screenshot, str) or not screenshot.strip():
        raise PipelineError("Preview renderer did not return screenshot_base64.")
    if mime not in {"image/png", "image/jpeg", "image/webp"}:
        raise PipelineError("Preview renderer returned an unsupported image_mime.")
    try:
        raw = base64.b64decode(screenshot, validate=True)
    except (ValueError, base64.binascii.Error) as exc:
        raise PipelineError("Preview renderer returned invalid base64 image data.") from exc
    if not raw:
        raise PipelineError("Preview renderer returned an empty screenshot.")
    return {"screenshot_base64": screenshot, "image_mime": mime}


def run_decoration_pipeline(
    level: ParsedLevel,
    *,
    render_preview: PreviewRenderer,
    style_mix: dict[str, Any] | None = None,
    instructions: str = "",
    detail: str = "medium",
    density: str = "medium",
    section_width: float = 900.0,
    object_budget: int = 3000,
    max_revisions: int = 2,
    force_ldm: bool = False,
    output_format: str | None = None,
    output_name: str | None = None,
    progress: ProgressCallback | None = None,
) -> dict[str, Any]:
    """Decorate all analyzed sections and export a separate level copy.

    render_preview(section, plan) must render the current candidate in the
    actual Geometry Dash-compatible preview and return screenshot_base64 plus
    optional image_mime. A fresh screenshot is requested after every revision.
    """
    if not callable(render_preview):
        raise PipelineError("A real preview renderer callback is required.")
    if isinstance(max_revisions, bool) or not isinstance(max_revisions, int) or not 0 <= max_revisions <= 5:
        raise PipelineError("max_revisions must be an integer from 0 to 5.")
    if isinstance(object_budget, bool) or not isinstance(object_budget, int) or object_budget < 1:
        raise PipelineError("object_budget must be a positive integer.")

    analysis = analyze_level(level, section_width=section_width)
    sections = analysis["sections"]
    if not sections:
        raise PipelineError("Level analysis produced no decoration sections.")

    remaining_budget = object_budget
    plans: list[dict[str, Any]] = []
    section_results: list[dict[str, Any]] = []
    total = len(sections)

    for index, section in enumerate(sections):
        suggested = section.get("suggested_budget", 250)
        try:
            suggested = int(suggested)
        except (TypeError, ValueError):
            suggested = 250
        budget = min(max(1, suggested), remaining_budget, 3000)
        if budget < 1:
            raise PipelineError("Global object budget was exhausted before all sections were decorated.")

        request = {
            "section": section,
            "style_mix": style_mix or {"Modern Glow": 100},
            "instructions": instructions,
            "detail": detail,
            "density": density,
            "object_budget": budget,
        }
        _emit(progress, {
            "stage": "designing",
            "section_index": index,
            "section_count": total,
            "message": f"Designing section {index + 1} of {total}",
        })

        try:
            plan = design_section(request)
            if len(plan.get("objects", [])) > budget:
                raise PipelineError(f"Designer exceeded the section object budget ({budget}).")
            approved = False
            critique: dict[str, Any] = {}
            revisions = 0

            while True:
                _emit(progress, {
                    "stage": "rendering",
                    "section_index": index,
                    "section_count": total,
                    "revision": revisions,
                    "message": f"Rendering section {index + 1} preview",
                })
                screenshot = _preview_image(render_preview, section, plan)

                _emit(progress, {
                    "stage": "critiquing",
                    "section_index": index,
                    "section_count": total,
                    "revision": revisions,
                    "message": f"Reviewing section {index + 1}",
                })
                critique = critique_section({
                    **screenshot,
                    "section": section,
                    "style_mix": style_mix or {"Modern Glow": 100},
                    "decoration_plan": plan,
                })
                approved = critique["approved"]
                if approved or revisions >= max_revisions:
                    break

                _emit(progress, {
                    "stage": "revising",
                    "section_index": index,
                    "section_count": total,
                    "revision": revisions + 1,
                    "message": f"Revising section {index + 1}",
                })
                plan = revise_section({
                    **request,
                    "decoration_plan": plan,
                    "critique": critique,
                })
                if len(plan.get("objects", [])) > budget:
                    raise PipelineError(f"Revised plan exceeded the section object budget ({budget}).")
                revisions += 1

            plans.append(plan)
            added = len(plan["objects"])
            remaining_budget -= added
            section_results.append({
                "section_index": index,
                "left": section["bounds"]["left"],
                "right": section["bounds"]["right"],
                "approved": approved,
                "score": critique.get("score", 0),
                "issues": critique.get("issues", []),
                "revisions": revisions,
                "object_count": added,
                "notes": plan.get("notes", ""),
            })
            _emit(progress, {
                "stage": "section_complete",
                "section_index": index,
                "section_count": total,
                "approved": approved,
                "revision": revisions,
                "message": f"Completed section {index + 1} of {total}",
            })
        except (AIError, PipelineError) as exc:
            raise PipelineError(f"Section {index + 1}/{total} failed: {exc}") from exc
        except Exception as exc:
            raise PipelineError(f"Section {index + 1}/{total} failed: {exc}") from exc

    decorated, stats = apply_decoration_to_level(
        level,
        plans,
        output_name=output_name,
        force_ldm=force_ldm,
    )
    fmt = output_format or level.source_format
    exported = export_level(decorated, output_format=fmt)

    # Verify the original in-memory object list was not mutated by the pipeline.
    if decorated.raw_objects[:len(level.raw_objects)] != level.raw_objects:
        raise PipelineError("Export safety check failed: original objects were not preserved.")

    _emit(progress, {
        "stage": "exported",
        "section_index": total,
        "section_count": total,
        "message": "Decorated level export is ready",
    })
    return {
        "level_name": analysis["name"],
        "format": fmt,
        "analysis": analysis,
        "sections": section_results,
        "plans": plans,
        "stats": stats,
        "level_base64": base64.b64encode(exported).decode("ascii"),
    }
