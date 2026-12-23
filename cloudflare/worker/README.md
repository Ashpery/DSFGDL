# DSFGDL Cloud AI Gateway

This is the cloud-hosted AI endpoint for DSFGDL. It allows the Geode mod to reach an AI model without running Python, Termux, Pydroid, or a computer at home.

## Current scope

- `GET /health` — service health.
- `GET /v1/capabilities` — provider and supported features.
- `POST /v1/ask` with `{"message":"..."}` — text-based decoration planning through Cloudflare Workers AI.
- The default model is `@cf/google/gemma-4-26b-a4b-it`.
- A basic per-IP rate limit is configured at 10 requests per minute.

This gateway does **not** yet create Geometry Dash objects, inspect Critic screenshots, import/export levels, or modify a level. It only provides the live text-model connection. The Python backend remains the local development/test implementation; this Worker is the cloud endpoint for tablet and Geode clients.

## Deployment (account owner / parent or guardian)

1. Sign in to the Cloudflare dashboard using the adult-managed account.
2. Open **Workers & Pages** and choose **Create application**.
3. Choose the GitHub repository `Ashpery/DSFGDL` and connect it.
4. Set the Worker root directory to `cloudflare/worker`.
5. Set the entry point to `src/index.js` if prompted. The configuration file is `wrangler.jsonc`.
6. Enable the Workers AI binding named `AI` (the configuration declares it).
7. Deploy the Worker and open its `workers.dev` URL.
8. Check `/health`, then `/v1/capabilities`.

Cloudflare's Git integration can build and deploy the Worker when changes are pushed to the connected repository. The account owner should review the deployment and usage dashboard.

## Test the endpoint

Send a POST request to `https://YOUR-WORKER.workers.dev/v1/ask` with JSON:

```json
{
  "message": "Suggest a dark blue modern-glow decoration theme for this section."
}
```

Expected successful response fields: `ok`, `provider`, `model`, and `answer`.

## Cost and safety

Workers AI currently documents a free allocation of 10,000 Neurons per day. Requests stop when the applicable free allowance is exhausted on the Free plan; some models require a paid plan. Check the current Cloudflare pricing and model availability before deployment.

The endpoint is public and does not yet have per-user authentication. The configured rate limiter is approximate and per Cloudflare location, so it is only a basic abuse guard, not a hard spending cap. Do not add a Cloudflare account API token or any account secret to the Geode mod, GitHub repository, or client code. The adult account owner should monitor usage and disable the Worker if unexpected traffic appears.

## Current integration boundary

The Geode mod is not connected to this URL yet. After the Worker is deployed, its URL can be added as a configurable backend endpoint in the mod. Keep the URL configurable rather than hardcoding an account-specific deployment URL into source code.
