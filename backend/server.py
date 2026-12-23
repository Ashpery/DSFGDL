"""HTTP API for the DSFGDL backend."""

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from typing import Any

from .ask_ai import AskAI
from .designer import Designer
from .provider import ProviderNotConfigured, provider_from_env

HOST = os.environ.get("DSFGDL_HOST", "0.0.0.0")
PORT = int(os.environ.get("PORT", os.environ.get("DSFGDL_PORT", "8765")))

_PROVIDER = provider_from_env()
_ASK_AI = AskAI(Designer(_PROVIDER))


def _json_bytes(payload: dict[str, Any]) -> bytes:
    return json.dumps(payload, ensure_ascii=False).encode("utf-8")


class DSFGDLHandler(BaseHTTPRequestHandler):
    server_version = "DSFGDL-Backend/0.2.0"

    def _send(self, status: int, payload: dict[str, Any]) -> None:
        body = _json_bytes(payload)
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:  # noqa: N802 - BaseHTTPRequestHandler API
        if self.path == "/health":
            self._send(200, {
                "ok": True,
                "service": "dsfgdl-backend",
                "version": "0.2.0",
                "ai_ready": _PROVIDER.name != "unconfigured",
            })
            return
        if self.path == "/v1/capabilities":
            configured = _PROVIDER.name != "unconfigured"
            self._send(200, {
                "provider": _PROVIDER.name,
                "available": ["health", "capabilities", "ask_ai"] if configured
                    else ["health", "capabilities"],
                "planned": ["designer_generation", "critic_preview_review"],
                "note": "Ask AI returns text plans only; level-object generation and Critic preview review are not implemented.",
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
            message = payload["message"].strip()
            if not message or len(message) > 4_000:
                self._send(400, {"error": "invalid_message", "message": "Message must contain 1 to 4000 characters."})
                return
            answer = _ASK_AI.handle(message)
            self._send(200, {"ok": True, "answer": answer})
        except (UnicodeDecodeError, json.JSONDecodeError):
            self._send(400, {"error": "invalid_json", "message": "Request body must be valid UTF-8 JSON."})
        except ProviderNotConfigured as exc:
            self._send(501, {"error": "provider_not_configured", "message": str(exc)})
        except ValueError as exc:
            self._send(400, {"error": "invalid_request", "message": str(exc)})
        except RuntimeError:
            self._send(502, {"error": "model_request_failed", "message": "The AI provider could not complete the request. Check its configuration and usage limits."})

    def log_message(self, format: str, *args: Any) -> None:
        # Keep request logs concise; never log request bodies or credentials.
        super().log_message(format, *args)


def main() -> None:
    server = ThreadingHTTPServer((HOST, PORT), DSFGDLHandler)
    print(f"DSFGDL backend listening on {HOST}:{PORT}")
    print(f"AI provider: {_PROVIDER.name}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping DSFGDL backend...")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
