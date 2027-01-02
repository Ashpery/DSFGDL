"""Private Visual Reference Library used internally by the AI Designer.

This is deliberately not exposed as a UI feature or HTTP endpoint. It stores
small, original, geometry-oriented composition references that guide generation
without copying a finished level or changing gameplay.
"""
from __future__ import annotations

import re
from typing import Any

# Each reference is an original construction recipe, not a screenshot copied
# from another creator. Coordinates are normalized design-space offsets.
_REFERENCES: tuple[dict[str, Any], ...] = (
    {
        "id": "glow-framed-platform",
        "styles": ("Modern Glow", "Detailed Tech"),
        "tags": ("platform", "outline", "glow", "frame", "block"),
        "composition": "A readable platform silhouette with a restrained outer frame, a darker inset face, and a thin accent line. Keep the play surface visually dominant.",
        "geometry": [
            {"type": "line", "x": 0.0, "y": 0.0, "layer": "outline", "color_role": "primary"},
            {"type": "glow", "x": 0.0, "y": -3.0, "layer": "glow", "opacity": 0.28, "ldm": True},
            {"type": "decoration", "x": 0.0, "y": 2.0, "layer": "detail", "color_role": "accent"},
        ],
    },
    {
        "id": "tech-circuit-rails",
        "styles": ("Detailed Tech", "Modern Glow"),
        "tags": ("circuit", "tech", "rail", "line", "background"),
        "composition": "Use parallel thin rails, short perpendicular connectors, and occasional bright nodes. Vary segment lengths; avoid filling every gap.",
        "geometry": [
            {"type": "line", "x": 0.0, "y": 0.0, "layer": "structure", "color_role": "primary"},
            {"type": "line", "x": 0.0, "y": -12.0, "layer": "structure", "color_role": "secondary"},
            {"type": "glow", "x": 18.0, "y": -6.0, "layer": "glow", "opacity": 0.22, "ldm": True},
        ],
    },
    {
        "id": "demon-spike-crown",
        "styles": ("Extreme Demon", "Modern Glow"),
        "tags": ("spike", "hazard", "danger", "outline", "accent"),
        "composition": "Frame existing hazard silhouettes with small offset accents and a controlled glow halo. Never add, move, resize, or visually disguise gameplay hazards.",
        "geometry": [
            {"type": "decoration", "x": 0.0, "y": 5.0, "layer": "accent", "color_role": "warning"},
            {"type": "glow", "x": 0.0, "y": 1.0, "layer": "glow", "opacity": 0.18, "ldm": True},
        ],
    },
    {
        "id": "artistic-arc-motif",
        "styles": ("Artistic", "Modern Glow"),
        "tags": ("arc", "curve", "ornament", "background", "composition"),
        "composition": "Build an implied arc from separated short line segments and sparse ornament points. Preserve negative space around the gameplay path.",
        "geometry": [
            {"type": "line", "x": -18.0, "y": -8.0, "layer": "background", "color_role": "secondary"},
            {"type": "line", "x": 0.0, "y": 0.0, "layer": "background", "color_role": "primary"},
            {"type": "decoration", "x": 18.0, "y": -8.0, "layer": "accent", "color_role": "accent"},
        ],
    },
    {
        "id": "layered-depth-panels",
        "styles": ("Detailed Tech", "Artistic"),
        "tags": ("panel", "depth", "background", "layer", "block"),
        "composition": "Create depth using large low-contrast background panels, smaller inset panels, and a few foreground edge accents. Keep contrast behind the player low.",
        "geometry": [
            {"type": "block", "x": 0.0, "y": -24.0, "layer": "background", "opacity": 0.24},
            {"type": "decoration", "x": 0.0, "y": -17.0, "layer": "midground", "color_role": "secondary"},
            {"type": "line", "x": 0.0, "y": -10.0, "layer": "foreground", "color_role": "accent"},
        ],
    },
    {
        "id": "glow-column-rhythm",
        "styles": ("Modern Glow", "Extreme Demon"),
        "tags": ("column", "rhythm", "glow", "background", "vertical"),
        "composition": "Repeat vertical light columns with varied spacing and intensity. Use a clear rhythm rather than uniform wallpaper; mark decorative glow as LDM.",
        "geometry": [
            {"type": "line", "x": -20.0, "y": 0.0, "layer": "background", "color_role": "secondary"},
            {"type": "glow", "x": 0.0, "y": 0.0, "layer": "glow", "opacity": 0.20, "ldm": True},
            {"type": "line", "x": 20.0, "y": 0.0, "layer": "background", "color_role": "secondary"},
        ],
    },
    {
        "id": "organic-silhouette",
        "styles": ("Artistic",),
        "tags": ("organic", "silhouette", "shape", "background"),
        "composition": "Use asymmetric clusters of simple shapes with varied scale and intentional gaps. Balance the visual mass across the section instead of mirroring every element.",
        "geometry": [
            {"type": "decoration", "x": -14.0, "y": -4.0, "layer": "background", "color_role": "primary"},
            {"type": "decoration", "x": 4.0, "y": 5.0, "layer": "midground", "color_role": "secondary"},
            {"type": "decoration", "x": 17.0, "y": -9.0, "layer": "accent", "color_role": "accent"},
        ],
    },
    {
        "id": "industrial-bracework",
        "styles": ("Detailed Tech", "Extreme Demon"),
        "tags": ("industrial", "brace", "structure", "beam", "mechanical"),
        "composition": "Use diagonal braces and occasional support plates to make structures feel engineered. Keep braces behind and away from the gameplay route.",
        "geometry": [
            {"type": "line", "x": -12.0, "y": -12.0, "layer": "structure", "color_role": "primary"},
            {"type": "line", "x": 12.0, "y": 12.0, "layer": "structure", "color_role": "secondary"},
            {"type": "decoration", "x": 0.0, "y": 0.0, "layer": "joint", "color_role": "accent"},
        ],
    },
)


def retrieve_visual_references(
    *,
    style_mix: dict[str, float],
    instructions: str = "",
    section: dict[str, Any] | None = None,
    detail: str = "medium",
    density: str = "medium",
    limit: int = 5,
) -> list[dict[str, Any]]:
    """Return a deterministic, style- and intent-relevant subset for one design pass."""
    text = (instructions or "").lower()
    section_text = str(section or {}).lower()
    query = text + " " + section_text
    ranked: list[tuple[float, str, dict[str, Any]]] = []
    for item in _REFERENCES:
        style_score = sum(
            float(weight) for style, weight in style_mix.items()
            if style in item["styles"]
        )
        tag_score = sum(7.0 for tag in item["tags"] if re.search(r"\b" + re.escape(tag) + r"\b", query))
        score = style_score + tag_score
        if detail == "high" and any(tag in item["tags"] for tag in ("circuit", "panel", "brace", "ornament")):
            score += 5.0
        if density == "low" and any(tag in item["tags"] for tag in ("glow", "background")):
            score -= 3.0
        ranked.append((score, item["id"], item))
    ranked.sort(key=lambda entry: (-entry[0], entry[1]))
    chosen = []
    for score, _, item in ranked[:max(1, min(8, int(limit)))]:
        if score <= 0:
            continue
        chosen.append({
            "reference_id": item["id"],
            "style_matches": list(item["styles"]),
            "composition": item["composition"],
            "geometry_examples": item["geometry"],
        })
    return chosen
