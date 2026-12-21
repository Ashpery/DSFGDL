# DSFGDL
**Decoration Software For GD Levels** is a planned AI-powered tool for creating editable decorations for Geometry Dash levels.

> **Project status:** Early development / planning. Features below describe the intended design and are not yet claimed to be implemented.

## What it aims to do
DSFGDL is designed to decorate a level automatically, working through it section by section while preserving the original gameplay.

### Planned workflow
1. Select a Geometry Dash level.
2. Read its level data and analyze its layout.
3. Split the level into manageable sections.
4. Generate a decoration plan for each section.
5. Create editable in-game objects.
6. Render previews and have an AI Critic review them.
7. Revise problems and continue through the level.
8. Export the result as a separate level copy.

## Planned decoration styles
- **Modern Glow** — clean structures, glow, gradients, and lighting.
- **Extreme Demon** — dense, detailed structures and dramatic effects.
- **Artistic** — atmospheric scenery and creative compositions.
- **Detailed Tech** — layered futuristic machinery and technical detail.

Styles should be mixable and adjustable rather than locked presets.

## Core design goals
- Preserve original gameplay and hitboxes.
- Generate actual editable Geometry Dash objects, not just preview images.
- Keep the original level untouched and export a separate copy.
- Decorate section by section with preview-and-revision loops.
- Support configurable detail, object budgets, and Low Detail Mode awareness.
- Save progress so interrupted decoration jobs can resume.

## Intended architecture
- **Geode mod (C++):** in-game integration and level-data exchange.
- **Python backend:** analysis, planning, decoration generation, and orchestration.
- **AI Designer:** proposes and creates decoration.
- **AI Critic:** reviews rendered previews and requests specific improvements.

The exact model providers, communication protocol, and rendering implementation are still to be determined.

## Development roadmap
- [ ] Define the level-data exchange format.
- [ ] Build a minimal Python backend.
- [ ] Create a Geode integration prototype.
- [ ] Generate editable decorations for a small test section.
- [ ] Add preview rendering and AI Critic feedback.
- [ ] Add style controls and section-by-section automation.
- [ ] Test export/import and verify gameplay preservation.
- [ ] Expand platform support after testing.

## Platform support
Windows, Android, Linux, and iOS are possible targets, but **none should be considered supported until builds and workflows are tested**. Geode and Geometry Dash platform limitations will affect what can be shipped.

## Safety of edits
DSFGDL should never overwrite the source level. Generated work should be saved separately, with backups and a clear way to recover previous output.

## Contributions
Early contributions, design discussion, testing, and issue reports are welcome. Please describe your environment and include reproducible steps when reporting a problem.

## License
No license has been selected yet. Until one is added, the repository's contents are not granted an open-source license by default.
