# DSFGDL
**Decoration Software For GD Levels** is an AI-powered Geometry Dash level decoration system. It analyzes existing levels, creates editable decorations, and refines them through visual review.

## Main functions

- **Level Import:** imports Geometry Dash levels in `.gmd` and `.gdlvl` formats.
- **Level Analysis:** reads level structure, gameplay, objects, and visual context.
- **Section-Based Decoration:** divides a level into sections for focused decoration and review.
- **AI Designer:** creates decoration plans and generates editable Geometry Dash objects.
- **AI Critic:** reviews rendered previews, identifies visual problems, and sends structured feedback to the Designer.
- **Live AI Conversation:** shows the Designer and Critic talking naturally with distinct personalities, including draft presentations, expressive feedback, acknowledgements, revisions, and approval.
- **Ask AI:** lets users give natural-language decoration instructions, refine results with follow-up requests, and choose whether instructions apply to a section or the whole level.
- **Style Mixing:** combines Modern Glow, Extreme Demon, Artistic, and Detailed Tech styles using user-defined proportions.
- **Decoration Controls:** adjusts detail, density, object budgets, and Low Detail Mode organization.
- **Progress Recovery:** saves decoration progress so an interrupted session can be resumed.
- **Level Export:** exports decorated levels in `.gmd` or `.gdlvl` format.
- **Original-Level Protection:** keeps generated decoration in a separate copy and preserves the source level and its gameplay.

## What DSFGDL consists of

- **Geode mod (C++):** integrates DSFGDL into Geometry Dash and provides its in-game interface.
- **Python backend:** coordinates level analysis, section management, generation, review, and export.
- **AI Designer:** plans and creates decorations as editable in-game objects.
- **AI Critic:** evaluates rendered previews and provides improvement feedback to the Designer.

## Decoration styles

- **Modern Glow:** clean geometric structures, controlled glow, gradients, lighting, and polished effects.
- **Extreme Demon:** dense and intricate structures, detailed block designs, machinery, and dramatic visual effects.
- **Artistic:** atmospheric environments, scenery, creative compositions, and distinctive visual themes.
- **Detailed Tech:** futuristic machinery, layered structures, technical components, and complex mechanical details.

Styles can be combined using user-defined proportions. The proportions guide the overall visual direction; they are not quotas for generating specific objects.

## How the AI decoration cycle works

1. DSFGDL analyzes the level and divides it into sections.
2. The AI Designer creates editable decoration for a section, using the selected styles and any Ask AI instructions.
3. Geometry Dash renders a preview of the section.
4. The AI Critic reviews the preview and sends structured feedback to the Designer.
5. The Designer responds and revises the decoration based on that feedback.
6. The Live AI Conversation panel displays their expressive conversation, drafts, reviews, and revisions as the cycle runs.
7. Completed sections are combined into a separate decorated level copy.

## Architecture

The Geode mod and Python backend communicate through a shared data format. The backend coordinates level analysis, section management, AI generation, preview review, and export. The Designer and Critic form an iterative creation-and-review cycle, while the Live AI Conversation panel exposes their collaboration and Ask AI gives users direct control over the visual direction.

## License

DSFGDL is licensed under the MIT License. See [LICENSE](LICENSE).
