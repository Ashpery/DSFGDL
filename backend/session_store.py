"""Session persistence for DSFGDL decoration progress recovery."""
from __future__ import annotations

import json
import os
import re
import time
from pathlib import Path
from typing import Any

SESSION_ID_RE = re.compile(r"^[A-Za-z0-9_-]{1,64}$")


class SessionError(ValueError):
    """Raised when a session identifier or payload is invalid."""


def _sessions_dir(base_dir: str | Path | None = None) -> Path:
    if base_dir is not None:
        root = Path(base_dir)
    else:
        env_dir = os.getenv("DSFGDL_SESSIONS_DIR", "").strip()
        root = Path(env_dir) if env_dir else Path(__file__).resolve().parent / ".dsfgdl_sessions"
    root.mkdir(parents=True, exist_ok=True)
    return root


def _validate_session_id(session_id: Any) -> str:
    if not isinstance(session_id, str) or not SESSION_ID_RE.fullmatch(session_id):
        raise SessionError("session_id must be 1-64 alphanumeric, '-' or '_' characters.")
    return session_id


def save_session(payload: dict[str, Any], *, base_dir: str | Path | None = None) -> dict[str, Any]:
    if not isinstance(payload, dict):
        raise SessionError("Session payload must be a JSON object.")
    session_id = _validate_session_id(payload.get("session_id"))
    data: dict[str, Any] = {
        "session_id": session_id,
        "level_name": str(payload.get("level_name", "Untitled"))[:120],
        "source_format": str(payload.get("source_format", "gdlvl"))[:16],
        "style_mix": payload.get("style_mix", {"Modern Glow": 100}),
        "sections": payload.get("sections", {}),
        "updated_at": int(time.time()),
    }
    if isinstance(payload.get("current_section"), int) and not isinstance(payload["current_section"], bool):
        data["current_section"] = max(0, payload["current_section"])
    if isinstance(payload.get("used_groups"), list):
        data["used_groups"] = sorted({
            int(x) for x in payload["used_groups"] if isinstance(x, int) and not isinstance(x, bool)
        })
    if isinstance(payload.get("used_color_channels"), list):
        data["used_color_channels"] = sorted({
            int(x) for x in payload["used_color_channels"] if isinstance(x, int) and not isinstance(x, bool)
        })
    target = _sessions_dir(base_dir) / f"{session_id}.json"
    tmp = target.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(target)
    return data


def load_session(session_id: Any, *, base_dir: str | Path | None = None) -> dict[str, Any]:
    sid = _validate_session_id(session_id)
    target = _sessions_dir(base_dir) / f"{sid}.json"
    if not target.is_file():
        raise SessionError(f"Session {sid!r} not found.")
    try:
        return json.loads(target.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise SessionError(f"Failed to read session {sid!r}: {exc}") from exc


def list_sessions(*, base_dir: str | Path | None = None) -> list[dict[str, Any]]:
    root = _sessions_dir(base_dir)
    items: list[dict[str, Any]] = []
    for path in sorted(root.glob("*.json")):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            items.append({
                "session_id": data.get("session_id", path.stem),
                "level_name": data.get("level_name", "Untitled"),
                "source_format": data.get("source_format", "gdlvl"),
                "updated_at": data.get("updated_at", 0),
                "section_count": len(data.get("sections", {})) if isinstance(data.get("sections"), dict) else 0,
            })
        except (OSError, json.JSONDecodeError):
            continue
    items.sort(key=lambda item: item["updated_at"], reverse=True)
    return items
