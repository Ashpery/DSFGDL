"""Minimal standard-library HTTP API for the DSFGDL backend."""

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from typing import Any

from .ask_ai import AskAI
from .designer import Designer
from .provider import ProviderNotConfigured, UnconfiguredProvider

HOST = os.environ.get("DSFGDL_HOST", "127.0.0.1")
PORT = int(os.environ.get("DSFGDL_PORT", "8765"))

_PROVIDER = UnconfiguredProvider()
_ASK_AI = AskAI(Designer(_PROVIDER))


def _json_bytes(payload: dict[str, Any]) -> bytes:
    return json.dumps(payload, ensure_ascii=False).encode("utf-8")


class DSFGDLHandler(BaseHTTPRequestHandler):
    server_version = "DSFGDL-Backend/0.1.0"

    def _send(self, status: int, payload: dict[str, Any]) -> None:
        body = _json_bytes(payload)
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:  # noqa: N802 - BaseHTTPRequestHandler API
        if self.path == "/health":
            self._send(200, {
                "ok": True,
                "service": "dsfgdl-backend",
                "version": "0.1.0",
                "ai_ready": False,
            })
            return
        if self.path == "/v1/capabilities":
            self._send(200, {
                "provider": _PROVIDER.name,
                "available": ["health", "capabilities"],
                "planned": ["ask_ai", "designer_generation", "critic_preview_review"],
                "note": "No model is configured; no AI generation is currently available.",
            })
            return
        self._send(404, {"error": "not_found", "message": "Unknown endpoint."})

    def do_POST(self) -> None:  # noqa: N802 - BaseHTTPRequestHandler API
        if self.path != "/v1/ask":
            self._send(404, {"error": "not_found", "message": "Unknown endpoint."})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length <= 0 or length > 64_000:
                self._send(400, {"error": "invalid_body", "message": "Expected a JSON body up to 64 KB."})
                return
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
            if not isinstance(payload, dict) or not isinstance(payload.get("message"), str):
                self._send(400, {"error": "invalid_request", "message": "Expected {message: string}."})
                return
            answer = _ASK_AI.handle(payload["message"])
            self._send(200, {"ok": True, "answer": answer})
        except (UnicodeDecodeError, json.JSONDecodeError):
            self._send(400, {"error": "invalid_json", "message": "Request body must be valid UTF-8 JSON."})
        except ProviderNotConfigured as exc:
            self._send(501, {"error": "provider_not_configured", "message": str(exc)})
        except ValueError as exc:
            self._send(400, {"error": "invalid_request", "message": str(exc)})

    def log_message(self, format: str, *args: Any) -> None:
        # Keep request logs concise and avoid printing request bodies or secrets.
        super().log_message(format, *args)


def main() -> None:
    server = ThreadingHTTPServer((HOST, PORT), DSFGDLHandler)
    print(f"DSFGDL backend listening on http://{HOST}:{PORT}")
    print("AI provider: unconfigured (API-free development mode)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping DSFGDL backend...")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
