"""Local HTTP API for the DSFGDL AI pipeline (Python standard library only)."""
from __future__ import annotations

import argparse
import base64
import binascii
import json
import os
import re
import hmac
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

from character_voices import synthesize_voice
from dsfgdl_ai import (
    AIError,
    critique_section,
    chat_with_designer,
    critique_decoration_plan,
    run_designer_critic_cycle,
    inspect_designer_screenshot,
    design_section,
    get_provider_diagnostics,
    revise_section,
)
from gd_level import (
    LevelFormatError,
    ParsedLevel,
    analyze_level,
    apply_decoration_to_level,
    export_level,
    import_level,
    import_raw_k4,
    serialize_decoration_plan,
)
from session_store import SessionError, list_sessions, load_session, save_session

MAX_BODY = 32 * 1024 * 1024
LOCAL_ORIGIN_RE = re.compile(r"^https?://(localhost|127[.]0[.]0[.]1)(:[0-9]+)?$")
SITE_FILE = Path(__file__).with_name("index.html")
FEATURE_FILE = Path(__file__).with_name("feature.html")


def _import_level_from_payload(payload: dict[str, Any]) -> ParsedLevel:
    filename = payload.get("filename")
    if filename is not None and not isinstance(filename, str):
        raise LevelFormatError("filename must be a string.")
    if isinstance(payload.get("level_base64"), str) and payload["level_base64"].strip():
        try:
            raw = base64.b64decode(payload["level_base64"].strip(), validate=True)
        except (binascii.Error, ValueError) as exc:
            raise LevelFormatError("level_base64 is not valid base64.") from exc
        return import_level(raw, filename=filename)
    if isinstance(payload.get("level_text"), str) and payload["level_text"].strip():
        return import_level(payload["level_text"].encode("utf-8"), filename=filename)
    if isinstance(payload.get("k4_string"), str) and payload["k4_string"].strip():
        level_name = payload.get("level_name") or "Editor Level"
        if not isinstance(level_name, str):
            raise LevelFormatError("level_name must be a string.")
        return import_raw_k4(payload["k4_string"], name=level_name)
    raise LevelFormatError("Request requires level_base64, level_text, or k4_string.")


def handle_level_analyze(payload: dict[str, Any]) -> dict[str, Any]:
    level = _import_level_from_payload(payload)
    section_width = payload.get("section_width", 900.0)
    return analyze_level(level, section_width=section_width)


def handle_decorate_section(payload: dict[str, Any]) -> dict[str, Any]:
    plan = design_section(payload)
    used_groups = {
        int(x) for x in payload.get("used_groups", [])
        if not isinstance(x, bool)
    }
    used_colors = {
        int(x) for x in payload.get("used_color_channels", [])
        if not isinstance(x, bool)
    }
    serialized = serialize_decoration_plan(
        plan,
        used_groups=used_groups,
        used_colors=used_colors,
        force_ldm=bool(payload.get("force_ldm", False)),
    )
    return {
        "plan": plan,
        "serialized": serialized,
    }


def handle_level_export(payload: dict[str, Any]) -> dict[str, Any]:
    level = _import_level_from_payload(payload)
    plans = payload.get("plans")
    if plans is None and isinstance(payload.get("decoration_plan"), dict):
        plans = [payload["decoration_plan"]]
    if not isinstance(plans, list) or not plans:
        raise LevelFormatError("Request requires a non-empty plans array (or decoration_plan).")

    output_name = payload.get("output_name")
    force_ldm = bool(payload.get("force_ldm", False))
    decorated, stats = apply_decoration_to_level(
        level,
        plans,
        output_name=output_name,
        force_ldm=force_ldm,
    )
    output_format = payload.get("output_format") or level.source_format
    exported_bytes = export_level(decorated, output_format=output_format)
    return {
        "format": str(output_format).lower(),
        "level_base64": base64.b64encode(exported_bytes).decode("ascii"),
        "stats": stats,
    }


class Handler(BaseHTTPRequestHandler):
    server_version = "DSFGDL-Backend/0.3.0"

    def _cors_origin(self) -> str:
        configured = os.getenv("DSFGDL_CORS_ORIGIN", "").strip()
        if configured:
            return configured
        origin = self.headers.get("Origin", "").strip()
        if origin and LOCAL_ORIGIN_RE.fullmatch(origin):
            return origin
        return "http://localhost"

    def _send(self, status: int, payload: dict[str, Any]) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", self._cors_origin())
        self.end_headers()
        self.wfile.write(body)

    def _send_homepage(self, include_body: bool = True) -> None:
        try:
            body = SITE_FILE.read_bytes()
        except OSError:
            self._send(503, {"ok": False, "error": "DSFGDL homepage file is unavailable."})
            return
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-cache")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        if include_body:
            self.wfile.write(body)


    def _send_feature_page(self, include_body: bool = True) -> None:
        try:
            body = FEATURE_FILE.read_bytes()
        except OSError:
            self._send(503, {"ok": False, "error": "DSFGDL feature page is unavailable."})
            return
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-cache")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        if include_body:
            self.wfile.write(body)

    def _authorize(self) -> bool:
        required = os.getenv("DSFGDL_REQUIRE_AUTH", "false").strip().lower() in {"1", "true", "yes"}
        if not required:
            return True
        expected = os.getenv("DSFGDL_ACCESS_TOKEN", "").strip()
        if not expected:
            self._send(503, {"ok": False, "error": "Backend access token is not configured."})
            return False
        supplied = self.headers.get("Authorization", "")
        if not hmac.compare_digest(supplied, "Bearer " + expected):
            self._send(401, {"ok": False, "error": "Unauthorized. Configure the DSFGDL backend access token in the mod settings."})
            return False
        return True

    def do_OPTIONS(self) -> None:
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", self._cors_origin())
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")
        self.end_headers()

    def do_HEAD(self) -> None:
        request_path = urlsplit(self.path).path
        if request_path in {"/", "/index.html"}:
            self._send_homepage(include_body=False)
        elif request_path == "/feature.html":
            self._send_feature_page(include_body=False)
        elif request_path == "/health":
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.end_headers()
        else:
            self.send_response(404)
            self.end_headers()

    def do_GET(self) -> None:
        request_path = urlsplit(self.path).path
        if request_path in {"/", "/index.html"}:
            self._send_homepage()
        elif request_path == "/feature.html":
            self._send_feature_page()
        elif request_path == "/health":
            diag = get_provider_diagnostics()
            self._send(200, {
                "ok": True,
                "service": "DSFGDL AI backend",
                "version": "0.3.0",
                "diagnostics": diag,
                "result": {
                    "service": "DSFGDL AI backend",
                    "version": "0.3.0",
                    "diagnostics": diag,
                },
            })
        elif not self._authorize():
            return
        elif self.path == "/api/diagnostics":
            self._send(200, {"ok": True, "result": get_provider_diagnostics()})
        elif self.path == "/api/sessions":
            self._send(200, {"ok": True, "result": {"sessions": list_sessions()}})
        else:
            self._send(404, {"error": "Not found"})

    def _read_json_body(self) -> dict[str, Any]:
        raw_len = self.headers.get("Content-Length", "0")
        try:
            size = int(raw_len)
        except ValueError as exc:
            raise AIError("Invalid Content-Length header.") from exc
        if size <= 0 or size > MAX_BODY:
            raise AIError(f"Request body must be between 1 byte and {MAX_BODY // (1024 * 1024)} MB.")
        chunks = bytearray()
        remaining = size
        while remaining > 0:
            chunk = self.rfile.read(remaining)
            if not chunk:
                raise AIError("Unexpected EOF while reading request body.")
            chunks.extend(chunk)
            remaining -= len(chunk)
        payload = json.loads(bytes(chunks).decode("utf-8"))
        if not isinstance(payload, dict):
            raise AIError("Request body must be a JSON object.")
        return payload

    def do_POST(self) -> None:
        if not self._authorize():
            return
        routes = {
            "/api/design": design_section,
            "/api/critic": critique_section,
            "/api/designer/chat": chat_with_designer,
            "/api/critic/plan": critique_decoration_plan,
            "/api/design/critic-cycle": run_designer_critic_cycle,
            "/api/designer/inspect-screenshot": inspect_designer_screenshot,
            "/api/revise": revise_section,
            "/api/voice": synthesize_voice,
            "/api/level/analyze": handle_level_analyze,
            "/api/level/decorate-section": handle_decorate_section,
            "/api/level/export": handle_level_export,
            "/api/sessions/save": save_session,
            "/api/sessions/load": lambda p: load_session(p.get("session_id")),
        }
        handler = routes.get(self.path)
        if handler is None:
            self._send(404, {"error": "Not found"})
            return
        try:
            payload = self._read_json_body()
            if self.path == "/api/voice":
                result = handler(
                    payload.get("character"),
                    payload.get("text"),
                    payload.get("volume", 0.55),
                )
            else:
                result = handler(payload)
            self._send(200, {"ok": True, "result": result})
        except (AIError, LevelFormatError, SessionError, ValueError, TypeError) as exc:
            self._send(400, {"ok": False, "error": str(exc)})
        except Exception as exc:
            self.log_error("Unhandled backend error: %s", exc)
            self._send(500, {"ok": False, "error": "Internal backend error"})


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    default_host = os.getenv("DSFGDL_HOST", "127.0.0.1")
    # Render supplies PORT at runtime. Keep DSFGDL_PORT as the local override.
    raw_port = os.getenv("PORT", os.getenv("DSFGDL_PORT", "8765"))
    try:
        default_port = int(raw_port)
    except ValueError as exc:
        raise ValueError(f"PORT/DSFGDL_PORT must be an integer, got {raw_port!r}.") from exc

    parser = argparse.ArgumentParser(description="DSFGDL Python AI & Level Pipeline Backend")
    parser.add_argument(
        "--host",
        default=default_host,
        help="Interface to bind (default: DSFGDL_HOST or 127.0.0.1; use 0.0.0.0 on Render/LAN).",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=default_port,
        help="TCP port to listen on (default: Render PORT, DSFGDL_PORT, or 8765).",
    )
    args = parser.parse_args(argv)
    if not (1 <= args.port <= 65535):
        parser.error("--port must be between 1 and 65535")
    return args


def main(argv: list[str] | None = None) -> None:
    args = parse_args(argv)
    print(f"DSFGDL backend listening on http://{args.host}:{args.port}")
    ThreadingHTTPServer((args.host, args.port), Handler).serve_forever()


if __name__ == "__main__":
    main()
