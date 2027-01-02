# DSFGDL AI Backend

This is the first working AI-service layer for the Designer/Critic workflow. It uses only the Python standard library.

## Configure

Set these environment variables:

- `GEMINI_API_KEY` — Gemini API key from Google AI Studio.
- `DSFGDL_API_BASE_URL` — Gemini-compatible API base URL (defaults to `https://generativelanguage.googleapis.com/v1beta/openai`).
- `DSFGDL_MODEL` — text/Designer model (defaults to `gemini-helium`).
- `DSFGDL_VISION_MODEL` — optional vision model for the Critic (defaults to the Designer model). Gemini models that accept image input should be selected.
- `DSFGDL_RESPONSE_FORMAT` — JSON response mode (`json_object` default, `auto` to retry without `response_format` if unsupported, or `off`/`none`).

Keep the API key on the backend. Never place it in the Geode mod or commit it to Git.

## Deploy on Render

A Render Blueprint is provided at the repository root in render.yaml. Create a Blueprint from this repository and select branch feat/render-deployment; Render will read the service configuration from that file.

The service runs from the backend directory, binds to 0.0.0.0, uses Render's injected PORT, and exposes GET /health as its health check. The backend currently uses only the Python standard library, so backend/requirements.txt is intentionally empty.

Before using the hosted service, set these secrets in the Render service environment:

- GEMINI_API_KEY — private Gemini API key from Google AI Studio.
- DSFGDL_API_BASE_URL — Gemini-compatible API base URL (defaults to https://generativelanguage.googleapis.com/v1beta/openai).
- DSFGDL_MODEL — Gemini model ID (defaults to gemini-helium).
- DSFGDL_ACCESS_TOKEN — a separate, long random token used by the Geode mod to authenticate with this backend.

The Blueprint enables DSFGDL_REQUIRE_AUTH=true. The public /health endpoint remains available for Render health checks; all other API routes require the bearer token. Enter the same DSFGDL_ACCESS_TOKEN value in the Geode mod's Backend Access Token setting. Never use the AI provider key as the backend access token, and never commit either secret to Git.

Render's free web service filesystem is temporary and the service may spin down when idle. Session checkpoint files may therefore be lost after a restart or redeploy on the free plan. Use persistent storage if durable session recovery is required.

## Run

From this directory:

```sh
python server.py --host 127.0.0.1 --port 8765
```

Use `--host 0.0.0.0` (or DSFGDL_HOST / DSFGDL_PORT) when connecting from an Android device on the same LAN. The server also honors Render's PORT environment variable.

## API

- `GET /health` — backend health and non-secret provider diagnostics.
- `GET /api/diagnostics` — provider configuration diagnostics (`api_key_configured`, `api_base_url`, `model`, `vision_model`, `response_format`).
- `POST /api/design` — create a section decoration plan (supports `detail`, `density`, `object_budget`, and `style_mix`).
- `POST /api/critic` — critique a rendered screenshot and decoration data.
- `POST /api/revise` — regenerate a plan using Critic issues and revision instructions.
- `POST /api/voice` — synthesize a short nonverbal WAV voice clip for the Designer or Critic.
- `POST /api/level/analyze` — import `.gmd`, `.gdlvl` (`level_base64` / `level_text`), or live editor `k4_string`, analyze bounds/objects/channels/groups, and split into decoration sections.
- `POST /api/level/decorate-section` — run the AI Designer on a section and return both the validated plan and serialized non-touch (`121,1`) GD 2.2 objects + `kS38` color entries.
- `POST /api/level/export` — serialize validated AI decoration plans into non-touch (`121,1`) GD 2.2 objects with allocated color channels (`kS38`) and groups (`57`), and export a separate `.gmd` or `.gdlvl` copy preserving all original gameplay.
- `GET /api/sessions` — list saved decoration sessions.
- `POST /api/sessions/save` — persist decoration session progress for recovery (`DSFGDL_SESSIONS_DIR`).
- `POST /api/sessions/load` — load a saved session by `session_id`.

See `examples/ai-pipeline-request.json` for the Designer request shape. Critic requests include `screenshot_base64` and optional `image_mime`.

## Style presets (first implementation)

The Designer and Critic accept `style_mix` with any combination of Modern Glow, Extreme Demon, Artistic, and Detailed Tech. Each preset has a built-in visual definition. Percentages are treated as relative weights and normalized to total 100; unknown names, negative values, values above 100, and an all-zero mix are rejected. For example, weights of 60, 50, and 75 are normalized proportionally. Natural-language `instructions` remain available for additional direction.

## Private Visual Reference Library

The AI Designer can retrieve up to three **real Geometry Dash screenshots** from `backend/vrl/` and send them as image inputs to the configured vision-capable model. References are selected using the requested style mix, section context, tags, detail, and density. The VRL is internal only: it has no user-facing UI or public endpoint.

The repository starts with an empty `backend/vrl/references.json` on purpose. Add only genuine screenshots that you own or have permission to use; see `backend/vrl/README.md` for the manifest format. Set `DSFGDL_VRL_DIR` to a persistent directory on the backend host if the reference images must survive redeploys. Missing or invalid images are ignored; each image is limited to 5 MB and at most three are attached to a Designer request.

## Character voices (first implementation)

`POST /api/voice` accepts JSON such as `{"character":"designer","text":"Decorating this section now","volume":0.55}`. Set `character` to `designer` or `critic`; `volume` is from 0 to 1. The response contains base64-encoded mono PCM WAV audio, its duration, and the generated syllable count. The voices are synthesized locally with Python's standard library: they are gibberish-like vocal tones, not text-to-speech, and do not speak or reproduce the message text. Designer and Critic use distinct pitch and timbre profiles. Keep playback volume/mute controls in the eventual UI.

## Tests

From the repository root:

```sh
python3 -m unittest discover -s backend -p "test_*.py" -v
```

## Current boundary

The backend supports `.gmd`, `.gdlvl`, and live `k4_string` import/export, section analysis, AI Designer/Critic/Revise, GD object serialization into separate level copies, and session persistence. The Geode C++ mod (`geode-mod/src/main.cpp`) connects to `/health`, `/api/level/analyze`, `/api/level/decorate-section`, `/api/level/export`, and `/api/sessions/save`, saving exported `.gmd` copies into the mod save directory. In-editor screenshot capture for the AI Critic and direct in-editor object insertion remain upcoming milestones. The backend uses Google Gemini through the documented OpenAI-compatible Chat Completions endpoint. The Critic sends screenshots as base64 data-URL image inputs; choose a Gemini model that supports image understanding. The transport format is OpenAI-compatible, but requests go to Google and use a Gemini API key. Character voice synthesis is available as a backend endpoint, but automatic playback is not wired into a dialogue interface yet.
