"""Local HTTP API for the DSFGDL AI pipeline (Python standard library only)."""
from __future__ import annotations

import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from dsfgdl_ai import AIError, design_section, critique_section, revise_section
from character_voices import synthesize_voice

MAX_BODY = 12 * 1024 * 1024


class Handler(BaseHTTPRequestHandler):
    server_version = "DSFGDL-Backend/0.1"

    def _send(self, status: int, payload: dict) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "http://localhost")
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self) -> None:
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "http://localhost")
        self.send_header("Access-Control-Allow-Methods", "POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def do_GET(self) -> None:
        if self.path == "/health":
            self._send(200, {"ok": True, "service": "DSFGDL AI backend"})
        else:
            self._send(404, {"error": "Not found"})

    def do_POST(self) -> None:
        routes = {
            "/api/design": design_section,
            "/api/critic": critique_section,
            "/api/revise": revise_section,
            "/api/voice": synthesize_voice,
        }
        handler = routes.get(self.path)
        if handler is None:
            self._send(404, {"error": "Not found"})
            return
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if size <= 0 or size > MAX_BODY:
                raise AIError("Request body must be between 1 byte and 12 MB.")
            payload = json.loads(self.rfile.read(size).decode("utf-8"))
            if not isinstance(payload, dict):
                raise AIError("Request body must be a JSON object.")
            if self.path == "/api/voice":
                result = handler(
                    payload.get("character"),
                    payload.get("text"),
                    payload.get("volume", 0.55),
                )
            else:
                result = handler(payload)
            self._send(200, {"ok": True, "result": result})
        except (AIError, ValueError, TypeError) as exc:
            self._send(400, {"ok": False, "error": str(exc)})
        except Exception as exc:
            self.log_error("Unhandled backend error: %s", exc)
            self._send(500, {"ok": False, "error": "Internal backend error"})


if __name__ == "__main__":
    host = os.getenv("DSFGDL_HOST", "127.0.0.1")
    port = int(os.getenv("DSFGDL_PORT", "8765"))
    print(f"DSFGDL backend listening on http://{host}:{port}")
    ThreadingHTTPServer((host, port), Handler).serve_forever()
