# DSFGDL Render Backend

This repository includes a Render-ready Python HTTP service.

## Deploy

1. In Render, create a **Web Service** and connect `Ashpery/DSFGDL`.
2. Select branch `feature/render-backend`.
3. Leave the Root Directory blank (repository root).
4. Set Build Command to `pip install -r requirements.txt`.
5. Set Start Command to `python -m backend`.
6. Deploy.

The service binds to `0.0.0.0` and reads Render's `PORT` environment variable automatically.

## Configure AI

In the Render service's Environment settings, add these variables:

- `DSFGDL_AI_BASE_URL`: base URL of an OpenAI-compatible API, without `/chat/completions`.
- `DSFGDL_AI_API_KEY`: provider API key. Add it only in Render's secret environment settings; never commit it.
- `DSFGDL_AI_MODEL`: exact model identifier supported by your provider.

The backend intentionally stays in API-free mode until all three values are present.

## Endpoints

- `GET /health` — service health and whether an AI provider is configured.
- `GET /v1/capabilities` — implemented versus planned features.
- `POST /v1/ask` — sends a text-only decoration-planning request to the configured model.

Example request body: `{"message":"Suggest a modern glow decoration theme for this section."}`

This backend returns text plans only. It does not yet generate level objects, inspect rendered Critic screenshots, or export `.gmd`/`.gdlvl` files.
