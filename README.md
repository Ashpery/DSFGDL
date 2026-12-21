# DSFGDL
**Decoration Software For GD Levels** is an AI-powered Geometry Dash level decoration system. It turns an existing level into a fully decorated version by analyzing its gameplay, designing visuals, creating editable in-game objects, and refining the result through visual review.

## What DSFGDL consists of

DSFGDL is made up of four main parts:

- **Geode mod (C++):** connects DSFGDL to Geometry Dash, provides access to level data, and imports the generated decoration into the game.
- **Python backend:** coordinates the decoration process, analyzes level structure, divides levels into sections, manages generation, and handles project data.
- **AI Designer:** creates decoration plans and turns them into Geometry Dash objects according to the selected visual style and level context.
- **AI Critic:** reviews rendered previews, detects visual problems, and gives the Designer specific feedback for revisions.

## How it works

1. The user selects a Geometry Dash level and a decoration style.
2. DSFGDL reads and analyzes the level's structure, gameplay, objects, and visual context.
3. The level is divided into sections so each part can be decorated and reviewed independently.
4. The AI Designer creates a decoration plan and generates the corresponding editable objects.
5. DSFGDL renders a preview of the section.
6. The AI Critic evaluates the preview and identifies issues such as weak block design, inconsistent details, poor visual balance, or unclear gameplay.
7. The Designer revises the section using the Critic's feedback. This review cycle repeats until the section meets the required quality.
8. DSFGDL moves to the next section and eventually combines the completed work into a separate decorated level.

## Decoration styles

DSFGDL includes four main visual styles:

- **Modern Glow:** clean geometric structures, controlled glow, gradients, lighting, and polished effects.
- **Extreme Demon:** dense and intricate structures, detailed block designs, machinery, and dramatic visual effects.
- **Artistic:** atmospheric environments, scenery, creative compositions, and distinctive visual themes.
- **Detailed Tech:** futuristic machinery, layered structures, technical components, and complex mechanical details.

Styles can be combined using user-defined proportions. The proportions guide the overall visual direction; they are not quotas for generating specific objects.

## Decoration controls

The decoration process includes controls for:
- **Style and style mixing** — choose one style or combine several.
- **Detail and density** — control how visually complex each section becomes.
- **Object budget** — set limits to help manage level size and performance.
- **Low Detail Mode awareness** — organize decoration so optional visual details can be disabled through LDM.
- **Section-by-section generation** — review and adjust individual parts without rebuilding the entire level.
- **Progress recovery** — save work and resume an interrupted decoration session.

## Level preservation

DSFGDL changes decoration, not the original gameplay. Existing gameplay objects, routes, timings, and hitboxes are preserved. Generated decoration is kept separate from the source level, and the finished result is exported as a new copy. The original level is never overwritten.

## Output

The result is a Geometry Dash level containing real, editable in-game objects. Previews are used for visual inspection and feedback; they are not the final output.

## Architecture

The Geode mod and Python backend communicate through a shared data format. The backend coordinates level analysis, section management, AI generation, preview review, and export. The AI Designer and AI Critic work as a repeated creation-and-review cycle, rather than requiring the user to manually prompt every individual decoration change.

## License

A license must be added to this repository before its code is redistributed or reused under open-source terms.
