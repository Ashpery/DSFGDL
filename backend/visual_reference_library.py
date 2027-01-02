"""Private screenshot-backed Visual Reference Library for DSFGDL.

References are real, curated Geometry Dash screenshots stored outside source code.
Each manifest entry points to an image file and includes descriptive metadata.
No synthetic/example imagery is bundled.
"""
from __future__ import annotations

import base64
import json
import os
import re
from pathlib import Path
from typing import Any

DEFAULT_ROOT = Path(__file__).with_name("vrl")
ALLOWED_MIME = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp"}
MAX_REFERENCE_BYTES = 5 * 1024 * 1024
MAX_REFERENCES = 3


def _root() -> Path:
    return Path(os.getenv("DSFGDL_VRL_DIR", str(DEFAULT_ROOT))).expanduser().resolve()


def _load_entries() -> list[dict[str, Any]]:
    root = _root()
    manifest = root / "references.json"
    try:
        raw = json.loads(manifest.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return []
    except (OSError, json.JSONDecodeError):
        return []
    if not isinstance(raw, list):
        return []
    return [item for item in raw if isinstance(item, dict)]


def _safe_image(root: Path, filename: Any) -> tuple[Path, str] | None:
    if not isinstance(filename, str) or not filename.strip():
        return None
    relative = Path(filename)
    if relative.is_absolute() or ".." in relative.parts:
        return None
    path = (root / relative).resolve()
    try:
        path.relative_to(root)
    except ValueError:
        return None
    mime = ALLOWED_MIME.get(path.suffix.lower())
    if not mime or not path.is_file():
        return None
    return path, mime


def retrieve_visual_references(
    *,
    style_mix: dict[str, float],
    instructions: str = "",
    section: dict[str, Any] | None = None,
    detail: str = "medium",
    density: str = "medium",
    limit: int = MAX_REFERENCES,
) -> list[dict[str, Any]]:
    """Load and rank real screenshot references; skip missing/invalid image files."""
    root = _root()
    query = (instructions + " " + str(section or {})).lower()
    ranked: list[tuple[float, str, dict[str, Any], Path, str]] = []
    for item in _load_entries():
        image = _safe_image(root, item.get("file"))
        if image is None:
            continue
        path, mime = image
        try:
            if path.stat().st_size <= 0 or path.stat().st_size > MAX_REFERENCE_BYTES:
                continue
        except OSError:
            continue

        styles = item.get("styles", [])
        tags = item.get("tags", [])
        if not isinstance(styles, list) or not isinstance(tags, list):
            continue
        style_score = sum(float(weight) for style, weight in style_mix.items() if style in styles)
        tag_score = sum(4.0 for tag in tags if isinstance(tag, str) and re.search(r"\b" + re.escape(tag.lower()) + r"\b", query))
        score = style_score + tag_score
        if detail == "high" and item.get("detail") == "high":
            score += 2
        if density == "low" and item.get("density") == "low":
            score += 1
        if score <= 0:
            continue
        ranked.append((score, str(item.get("id", path.stem)), item, path, mime))

    ranked.sort(key=lambda row: (-row[0], row[1]))
    chosen = []
    for _, reference_id, item, path, mime in ranked[:max(0, min(MAX_REFERENCES, int(limit)))]:
        try:
            data = path.read_bytes()
        except OSError:
            continue
        if not data or len(data) > MAX_REFERENCE_BYTES:
            continue
        chosen.append({
            "reference_id": reference_id,
            "description": str(item.get("description", ""))[:500],
            "styles": item.get("styles", []),
            "tags": item.get("tags", []),
            "mime": mime,
            "data_url": "data:" + mime + ";base64," + base64.b64encode(data).decode("ascii"),
        })
    return chosen
