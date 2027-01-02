# DSFGDL Geode Mod

This directory contains the Geometry Dash integration for DSFGDL.

## In-game interface

Open the Geometry Dash level editor and press the **DSFGDL** button. The workspace provides these actions:

- **Overview:** check the backend connection and workspace status.
- **Analyze:** read the current level and divide it into sections.
- **Ask AI:** send decoration instructions to the AI Designer.
- **Screenshot:** capture the current editor view and open the approval preview. **Continue** sends the screenshot for AI inspection; **Deny** or closing the preview cancels the upload.
- **Design:** generate a decoration plan for the selected section.
- **Critic / Cycle:** review a decoration plan or run the Designer–Critic revision cycle.
- **Export:** save the decorated level as a separate `.gmd` copy.

The screenshot action is explicitly labelled **Screenshot** in the workspace action bar; it was previously labelled **Send**.

## Backend connection

The default backend URL is `https://dsfgdl.onrender.com`. It can be changed in DSFGDL's Geode settings under **Backend Connection**. The backend URL is a base URL; do not append an API route.

If the setting is reset after removing the mod's saved configuration, a fresh installation uses the hosted URL above rather than the local-development address `127.0.0.1:8765`.

A backend AI provider must be configured for model-backed decoration and screenshot inspection. If the hosted backend requires access authentication, configure the matching access token in the mod settings.

## Level safety

Generated decoration is exported as a separate `.gmd` file in the mod save directory. DSFGDL does not automatically insert generated objects into the live editor or overwrite the source level.

## Compatibility

Targets Geometry Dash Android `2.2081` with Geode `5.9.0` (Android64). This legacy branch uses `.github/workflows/build-legacy.yml` and is kept separate from the current Geode 6 build.
