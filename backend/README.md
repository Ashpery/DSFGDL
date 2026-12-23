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

## Configure a free AI provider

The backend uses the OpenAI-compatible Chat Completions API. **AI by TryFlama** documents this compatible endpoint and currently advertises free API access:

- Base URL: `https://ai.tryflama.com/v1`
- Example model ID: `deepseek-v4.1-flash-1017` (check the provider's live model catalog before configuring it)
- API key: create and store it only in the hosting provider's secret environment settings.

TryFlama's terms require users under 18 to use the service only with the supervision and consent of a parent or legal guardian, who accepts the terms on their behalf. Do not create an account or API key unless that requirement is met. Provider availability, model IDs, and free access can change.

In the Render service's Environment settings, the variables are:

- `DSFGDL_AI_BASE_URL=https://ai.tryflama.com/v1`
- `DSFGDL_AI_API_KEY` = your private provider key (secret; never commit it)
- `DSFGDL_AI_MODEL=deepseek-v4.1-flash-1017`

The backend intentionally stays in API-free mode until all three values are present. Never put the API key in the Geode mod, client-side code, a public repository, screenshots, or chat messages.

Other providers can be used by changing these three environment variables, provided they implement the OpenAI-compatible `/chat/completions` endpoint and response format.

## Endpoints

- `GET /health` — service health and whether an AI provider is configured.
- `GET /v1/capabilities` — implemented versus planned features.
- `POST /v1/ask` — sends a text-only decoration-planning request to the configured model.

Example request body: `{"message":"Suggest a modern glow decoration theme for this section."}`

This backend returns text plans only. It does not yet generate level objects, inspect rendered Critic screenshots, or export `.gmd`/`.gdlvl` files.
