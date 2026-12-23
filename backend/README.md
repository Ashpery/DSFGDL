# DSFGDL Python Backend

The initial backend foundation for Decoration Software For GD Levels.

## Current status

This is an API-free foundation, **not a working AI decorator yet**. It provides:
- a small HTTP service suitable for later communication with the Geode mod;
- health and capability endpoints;
- explicit API-key-free placeholder responses for AI operations;
- separate modules for Designer, Critic, Ask AI, and provider selection;
- automated tests using only Python's standard library.

No API key is required to run the current tests. No model is contacted and no Geometry Dash level is modified.

## Endpoints

- `GET /health` — service status.
- `GET /v1/capabilities` — implemented and unavailable capabilities.
- `POST /v1/ask` — currently returns `501 provider_not_configured`.

The service binds to `127.0.0.1` by default. It does not expose itself to the local network.

## Run

Requires Python 3.10 or newer.

```bash
python -m backend
```

Then open `http://127.0.0.1:8765/health`.

Run tests:

```bash
python -m unittest discover -s backend/tests -v
```

## Next stages

1. Choose and integrate a real model provider.
2. Add structured level-analysis input and validation.
3. Implement Designer object-generation behind a safe, editable output format.
4. Implement Critic review using actual rendered previews.
5. Connect the Geode mod to this service and test on-device.

Do not put API keys in source files, commits, issues, or logs. Provider credentials should eventually be supplied through environment variables or a secure local settings mechanism.
