# DSFGDL AI Backend

This is the first working AI-service layer for the Designer/Critic workflow. It uses only the Python standard library.

## Configure

Set these environment variables:

- `DSFGDL_API_KEY` — API key for an OpenAI-compatible provider.
- `DSFGDL_API_BASE_URL` — API base URL (defaults to `https://api.openai.com/v1`).
- `DSFGDL_MODEL` — text/Designer model (defaults to `gpt-4o-mini`).
- `DSFGDL_VISION_MODEL` — optional vision model for the Critic (defaults to the Designer model).

Keep the API key on the backend. Never place it in the Geode mod or commit it to Git.

## Run

From this directory:

```sh
python server.py
```

The server binds to `127.0.0.1:8765` by default.

## API

- `GET /health` — backend health.
- `POST /api/design` — create a section decoration plan.
- `POST /api/critic` — critique a rendered screenshot and decoration data.
- `POST /api/revise` — regenerate a plan using Critic feedback.
- `POST /api/voice` — synthesize a short nonverbal WAV voice clip for the Designer or Critic.

See `examples/ai-pipeline-request.json` for the Designer request shape. Critic requests include `screenshot_base64` and optional `image_mime`.

## Style presets (first implementation)

The Designer and Critic accept `style_mix` with any combination of Modern Glow, Extreme Demon, Artistic, and Detailed Tech. Each preset has a built-in visual definition. Percentages are treated as relative weights and normalized to total 100; unknown names, negative values, values above 100, and an all-zero mix are rejected. For example, weights of 60, 50, and 75 are normalized proportionally. Natural-language `instructions` remain available for additional direction.

## Character voices (first implementation)

`POST /api/voice` accepts JSON such as `{"character":"designer","text":"Decorating this section now","volume":0.55}`. Set `character` to `designer` or `critic`; `volume` is from 0 to 1. The response contains base64-encoded mono PCM WAV audio, its duration, and the generated syllable count. The voices are synthesized locally with Python's standard library: they are gibberish-like vocal tones, not text-to-speech, and do not speak or reproduce the message text. Designer and Critic use distinct pitch and timbre profiles. Keep playback volume/mute controls in the eventual UI.

## Current boundary

The Designer produces a validated intermediate decoration-object schema. These objects are not yet serialized into native Geometry Dash level object strings, and the Geode mod does not yet call this HTTP API or render generated objects. The next integration milestone is the GD object serializer/importer and the Geode-to-Python transport. The AI provider must support the Chat Completions API; the Critic additionally requires image input support. Character voice synthesis is available as a backend endpoint, but automatic playback is not wired into a dialogue interface yet because that interface does not exist in the current prototype.
