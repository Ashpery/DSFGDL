# DSFGDL
**Decoration Software For GD Levels** is an AI-powered Geometry Dash level decoration system. It analyzes existing levels, creates editable decorations, and refines them through visual review.

## Main functions

- **Level Import:** imports Geometry Dash levels in `.gmd` and `.gdlvl` formats.
- **Level Analysis:** reads level structure, gameplay, objects, and visual context.
- **Section-Based Decoration:** divides a level into sections for focused decoration and review.
- **AI Designer:** creates decoration plans and generates editable Geometry Dash objects.
- **Ask AI:** lets users give natural-language decoration instructions, refine results with follow-up requests, and choose whether instructions apply to a section or the whole level.
- **AI Critic:** reviews structured decoration plans and returns actionable revision feedback.
- **Screenshot action:** the in-game workspace has a clearly labelled **Screenshot** button. It captures the editor view and opens an approval preview; Continue sends it for AI Designer inspection, while Deny or closing the preview cancels the upload.
- **Style Mixing:** combines Modern Glow, Extreme Demon, Artistic, and Detailed Tech styles using user-defined proportions.
- **Decoration Controls:** adjusts detail, density, object budgets, and Low Detail Mode organization.
- **Progress Recovery:** saves decoration progress so an interrupted session can be resumed.
- **Level Export:** the backend supports `.gmd` and `.gdlvl`; the current Geode workspace exports a separate `.gmd` copy.
- **Original-Level Protection:** keeps generated decoration in a separate copy and preserves the source level and its gameplay.

## Supported Android build targets

| Build | Geometry Dash | Geode | Architecture |
|---|---|---|---|
| Current | 2.2091 | 6.1.0 | Android64 |
| Legacy | 2.2081 | 5.9.0 | Android64 |

The legacy build has its own branch and GitHub Actions workflow so it does not change the current Geode 6 build. See [the legacy build workflow](.github/workflows/build-legacy.yml).

## What DSFGDL consists of

- **Geode mod (C++):** integrates DSFGDL into Geometry Dash and provides its in-game interface.
- **Python backend:** coordinates level analysis, section management, generation, review, and export.
- **AI Designer:** plans and creates decorations as editable in-game objects.
- **AI Critic:** evaluates generated decoration plans and provides improvement feedback to the Designer.
- **AI Designer screenshot inspection:** checks a user-approved screenshot of the current editor view and reports visible decoration strengths and issues.

## Decoration styles

- **Modern Glow:** clean geometric structures, controlled glow, gradients, lighting, and polished effects.
- **Extreme Demon:** dense and intricate structures, detailed block designs, machinery, and dramatic visual effects.
- **Artistic:** atmospheric environments, scenery, creative compositions, and distinctive visual themes.
- **Detailed Tech:** futuristic machinery, layered structures, technical components, and complex mechanical details.

Styles can be combined using user-defined proportions. The proportions guide the overall visual direction; they are not quotas for generating specific objects.

## How the current decoration workflow works

1. DSFGDL analyzes the level and divides it into sections.
2. The AI Designer creates an editable Geometry Dash decoration plan for a section, using the selected style and Ask AI instructions.
3. The AI Critic reviews the structured plan and can request a revision.
4. The user can capture the current editor view. DSFGDL opens a screenshot preview before any upload.
5. **Continue** sends the screenshot to AI Designer for visual inspection; **Deny** or closing the preview cancels the upload.
6. Export creates a separate decorated .gmd copy; the source level is not overwritten.

The screenshot approval popup is a consent gate for sending the captured image. It does not itself apply generated objects to the live editor.

## Backend connection

Fresh installations default to the hosted DSFGDL backend at `https://dsfgdl.onrender.com`. The URL can be changed in DSFGDL's Geode settings. If an existing installation retained an older saved setting, update it there once; changing the default does not overwrite a user's already-saved preference.

## Architecture

The Geode mod and Python backend communicate through a shared data format. The backend coordinates level analysis, section management, AI generation, preview review, and export. The Designer and Critic form an iterative creation-and-review cycle, while Ask AI gives users direct control over the visual direction.

## Release notes

See [CHANGELOG.md](CHANGELOG.md) for version history and release-candidate notes.

## License

DSFGDL is licensed under the MIT License. See [LICENSE](LICENSE).
