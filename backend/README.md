# DSFGDL AI Backend

This is the first working AI-service layer for the Designer/Critic workflow. It uses only the Python standard library.

## Configure

Set these environment variables:

- `DSFGDL_API_KEY` — API key for an OpenAI-compatible provider.
- `DSFGDL_API_BASE_URL` — API base URL (defaults to `https://api.openai.com/v1`).
- `DSFGDL_MODEL` — text/Designer model (defaults to `gpt-4o-mini`).
- `DSFGDL_VISION_MODEL` — optional vision model for the Critic (defaults to the Designer model).
- `DSFGDL_RESPONSE_FORMAT` — JSON response mode (`json_object` default, `auto` to retry without `response_format` if unsupported, or `off`/`none`).

Keep the API key on the backend. Never place it in the Geode mod or commit it to Git.

## Run

From this directory:

```sh
python server.py --host 127.0.0.1 --port 8765
```

Use `--host 0.0.0.0` (or `DSFGDL_HOST` / `DSFGDL_PORT`) when connecting from an Android device on the same LAN.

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

## Character voices (first implementation)

`POST /api/voice` accepts JSON such as `{"character":"designer","text":"Decorating this section now","volume":0.55}`. Set `character` to `designer` or `critic`; `volume` is from 0 to 1. The response contains base64-encoded mono PCM WAV audio, its duration, and the generated syllable count. The voices are synthesized locally with Python's standard library: they are gibberish-like vocal tones, not text-to-speech, and do not speak or reproduce the message text. Designer and Critic use distinct pitch and timbre profiles. Keep playback volume/mute controls in the eventual UI.

## Tests

From the repository root:

```sh
python3 -m unittest discover -s backend -p "test_*.py" -v
```

## Current boundary

The backend supports `.gmd`, `.gdlvl`, and live `k4_string` import/export, section analysis, AI Designer/Critic/Revise, GD object serialization into separate level copies, and session persistence. The Geode C++ mod (`geode-mod/src/main.cpp`) connects to `/health`, `/api/level/analyze`, `/api/level/decorate-section`, `/api/level/export`, and `/api/sessions/save`, saving exported `.gmd` copies into the mod save directory. The Geode workspace has a **Screenshot** action for the current designed section. It takes the serialized native GD object strings returned by the backend, temporarily creates those objects in the live `LevelEditorLayer`, applies the plan's colors/opacities to the temporary sprites, captures the editor through Cocos2d `CCRenderTexture`, and removes the temporary objects immediately after capture. It then opens an in-game preview popup with **Continue** and **Deny**. The user's original level is not intended to retain the temporary preview objects. This is a visual preview bridge; approved screenshot upload to `/api/critic-preview` and full Critic/revision automation from the popup remain follow-up work. Direct permanent object insertion remains separate from this temporary preview. The AI provider must support the Chat Completions API; the Critic additionally requires image input support. Character voice synthesis is available as a backend endpoint, but automatic playback is not wired into a dialogue interface yet.


## Sequential decoration orchestrator (new)

`decoration_pipeline.py` provides `run_decoration_pipeline(level, render_preview=...)`. It analyzes the level, designs each section within a global object budget, requests a rendered preview, sends that screenshot to the Critic, and revises rejected sections up to a configurable limit. It then exports a separate level copy and reports per-section approval, score, issues, revision count, and progress events.

The host must supply `render_preview(section, plan)`, returning `{"screenshot_base64": "...", "image_mime": "image/png"}`. The callback must render the current candidate in a real Geometry Dash-compatible preview; it is called again after each revision. The backend deliberately does not claim to provide screenshot rendering itself. The Geode/editor preview-capture bridge is still required before this orchestrator can be invoked end-to-end from the mod.

Run the added tests with the existing unittest command above.


## Rendered preview handoff

The backend exposes `POST /api/critic-preview` for a host-rendered section preview.
The request must include `screenshot_base64`, `image_mime` (PNG, JPEG, or WebP),
the analyzed `section`, and its `decoration_plan`. The route validates the image
payload and forwards the real screenshot to the Critic; it never fabricates a
preview from decoration JSON. Screenshots are limited to 12 MB.

This endpoint is the backend half of the Geode preview bridge. It does **not**
mean the in-game capture/injection adapter is complete: the Geode mod still
needs to render a temporary candidate in the editor, capture that rendered
frame, and POST it to this route. Until that adapter exists, do not mark a
section as visually reviewed or approved merely because a plan was generated.

