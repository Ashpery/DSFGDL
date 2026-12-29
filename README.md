# DSFGDL
**Decoration Software For GD Levels** is a Geometry Dash level-processing mod. Its native editor workspace validates the open level's serialized objects, calculates bounds, divides the level into sections, reports data-integrity warnings, and saves a lossless DSFGDL project copy without modifying the source level.

## Main functions

- **Editor Integration:** opens a DSFGDL workspace for the level currently loaded in the Geometry Dash editor.
- **Level Validation and Analysis:** validates serialized object IDs and coordinates, then calculates object counts and spatial bounds.
- **Sectioning:** groups objects into 1,000-unit horizontal sections for later decoration work.
- **Integrity Review:** reports invalid input and section-boundary warnings before saving.
- **Level Export:** opens the system save picker to save the unchanged level data as a native `.gdlvl` file in a user-selected location, ready to import into Geometry Dash.
- **Original-Level Protection:** the pipeline never edits the open level or overwrites its game save.

AI generation, rendered-preview Critic review, direct file import, `.gmd` export, and applying generated objects are not implemented yet. Levels must first be opened in Geometry Dash; the pipeline works from the editor's in-memory level data and exports a native `.gdlvl` copy.

## What DSFGDL consists of

- **Geode mod (C++):** integrates DSFGDL into Geometry Dash and provides its in-game interface and local processing services.
- **Level pipeline:** validates serialized level data, computes analysis and section metadata, and writes a lossless `.gdlvl` copy.
- **Future AI services:** Designer and Critic integrations require a real generation/review backend and are not represented by mock responses in this prototype.

## Decoration styles

- **Modern Glow:** clean geometric structures, controlled glow, gradients, lighting, and polished effects.
- **Extreme Demon:** dense and intricate structures, detailed block designs, machinery, and dramatic visual effects.
- **Artistic:** atmospheric environments, scenery, creative compositions, and distinctive visual themes.
- **Detailed Tech:** futuristic machinery, layered structures, technical components, and complex mechanical details.

Styles can be combined using user-defined proportions. The proportions guide the overall visual direction; they are not quotas for generating specific objects.

## Current processing cycle

1. Open a level in the Geometry Dash editor and select **DSFGDL**.
2. The workspace validates the level data and computes its object bounds and sections.
3. Use **Analyze**, **Sections**, and **Review** to inspect the local processing results.
4. Select **Save .gdlvl** to write a native Geometry Dash level copy containing the exact source level data. The open level is not changed.

## Architecture

The Geode mod and Python backend communicate through a shared data format. The backend coordinates level analysis, section management, AI generation, preview review, and export. The Designer and Critic form an iterative creation-and-review cycle, while Ask AI gives users direct control over the visual direction.

## License

DSFGDL is licensed under the MIT License. See [LICENSE](LICENSE).
