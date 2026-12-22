# DSFGDL Geode Mod

This directory contains the Geometry Dash integration.

## Current prototype milestone

- Geode mod project metadata (`geode 6.1.0`, Android64 `2.2091`) and CMake configuration.
- Editor hook (`EditorUI::init`) adding the DSFGDL button and opening `DSFGDLWorkspace`.
- Async `web::WebRequest` integration with the Python backend:
  - `GET /health` connection indicator on workspace open.
  - Live level extraction (`LevelEditorLayer::getLevelString()` / `m_level`) sent to `POST /api/level/analyze` for section splitting and section navigation.
  - Ask AI prompt input + style/budget settings sent to `POST /api/level/decorate-section`.
  - Separate-copy `.gmd` export via `POST /api/level/export` saved into the mod save directory, plus session snapshot persistence via `POST /api/sessions/save`.

This is an internal development prototype, not a release. In-editor screenshot capture for the AI Critic and direct in-editor object insertion remain upcoming milestones.

## Build

Build with the Geode SDK installed and the `GEODE_SDK` environment variable
pointing to that SDK. Configure and build this directory with CMake using the
toolchain and platform settings required by Geode.

## Compatibility

Targets Geometry Dash Android `2.2091` on Geode `6.1.0`. Compiled in CI via GitHub Actions (`geode-sdk/build-geode-mod-docker@v1`).
