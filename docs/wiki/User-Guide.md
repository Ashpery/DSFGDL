# User Guide

This guide describes the intended DSFGDL user experience. It is a product workflow guide, not a claim that every screen or operation is already implemented in the current prototype.

## Workspace overview

The current Geode prototype opens a popup titled DSFGDL. It includes a decorative subtitle, a status panel, and four entries:
- Overview
- Designer
- Critic
- Export

In the prototype, these entries update a status label with placeholder messages. The full workspace is intended to grow into the main control surface for level analysis, decoration generation, visual review, and export.

## Overview

The planned Overview area should provide a clear summary of the current level and decoration session. Useful information includes:
- The selected level and detected input format.
- Whether level analysis has completed.
- The number and status of sections.
- The active style or style mix.
- Current decoration progress.
- Object-budget information.
- Any warnings about unsupported or malformed level data.
- Whether the source level is protected and a separate output copy is being used.

The repository's current prototype does not yet provide this full overview. These are guide-level descriptions of the intended workspace.

## Level analysis

Before generating decoration, DSFGDL is intended to inspect the level's structure and context. The README describes analysis of level structure, gameplay, objects, and visual context.

Analysis is important because decoration should respond to the level rather than being placed without understanding it. A level may have different gameplay modes, hazard patterns, object groupings, transitions, and existing visual motifs. The analysis stage should help the Designer understand where decoration can be added without making the gameplay harder to read.

A useful analysis result should distinguish:
- Existing gameplay objects.
- Existing decoration.
- Objects that define important paths or boundaries.
- Visual transitions and section boundaries.
- Areas that need more visual support.
- Areas where additional detail could obscure gameplay.

The project documentation does not define every internal analysis algorithm. Do not assume a particular detection method unless it is documented by the implementation.

## Section-based decoration

A section is a manageable portion of the level that can be designed, rendered, reviewed, and revised. The purpose is to keep the process controllable and allow local changes without treating the whole level as one indivisible output.

### Why sections matter

A long level may contain multiple visual themes or musical phrases. Processing it in sections can make it easier to:
- Focus the Designer on a smaller context.
- Review a specific area.
- Apply a local Ask AI instruction.
- Compare neighboring areas.
- Revise a section without unnecessarily regenerating the whole level.
- Track progress through a long decoration task.

### Section boundaries

Natural boundaries may include:
- A gameplay-mode transition.
- A new music phrase or drop.
- A background or environment change.
- A major palette change.
- A shift in visual density.
- A deliberate transition designed by the creator.

The repository does not specify a fixed section duration, width, or automatic segmentation rule. Those details should be taken from the implemented tool when available.

### Working on one section

The intended section workflow is:
1. Select a section.
2. Review its existing gameplay and decoration context.
3. Choose the relevant style mix.
4. Enter any local Ask AI instruction.
5. Generate a decoration plan.
6. Generate editable objects.
7. Render a preview.
8. Review Critic feedback.
9. Accept, revise, or regenerate the decoration.
10. Check the transition into adjacent sections.

The workflow should avoid silently changing gameplay. Decoration changes should remain separate from the source gameplay data.

## AI Designer

The Designer is the generation component. According to the project documentation, it is intended to:
- Analyze the selected section and its context.
- Create a structured decoration plan.
- Generate actual editable Geometry Dash objects.
- Follow the chosen style mix.
- Follow Ask AI instructions.
- Apply feedback from the Critic.

The Designer should produce level objects that can be edited in Geometry Dash. A rendered preview is useful for review, but a picture alone does not meet the project's requirement for editable decoration.

### Planning before generation

A structured plan can make generated work more coherent. A plan may describe the intended palette, shapes, structural motifs, lighting, background elements, and distribution of detail. The exact plan schema is an implementation detail and is not specified by the public documentation.

### Constraints

The Designer should respect:
- The source gameplay.
- The requested section scope.
- The selected style mix.
- Ask AI instructions.
- Object budgets and density preferences.
- LDM organization preferences.
- Visual continuity with neighboring sections.

If a request cannot be satisfied without changing gameplay, the safe behavior is to identify the conflict rather than silently modify the gameplay.

## AI Critic

The Critic is the review component. The project documentation says it should inspect rendered Geometry Dash previews together with relevant level data.

Its documented review targets include:
- Inconsistent details.
- Weak block design.
- Poor visual balance.
- Unclear gameplay.
- Cross-section consistency.

The Critic evaluates and recommends changes. The Designer performs the edits. This separation matters: the Critic should not be treated as a second independent object generator unless the implementation explicitly changes that architecture.

### A useful review cycle

1. Render the section in Geometry Dash.
2. Provide the preview and relevant level context to the Critic.
3. Receive structured findings.
4. Decide which findings are relevant.
5. Send applicable feedback to the Designer.
6. Generate a revised result.
7. Render again and compare.
8. Stop when the result meets the creator's requirements.

A good Critique should identify the affected area, explain the visual issue, and suggest a concrete direction. It should avoid vague feedback such as "make it better" without explaining what is wrong.

## Ask AI

Ask AI is the natural-language interface for directing the Designer. The user should not need to write JSON or supply internal object identifiers.

Ask AI is intended to support:
- A visual description.
- Local section instructions.
- Whole-level instructions.
- Follow-up refinements.
- Style changes.
- Palette adjustments.
- Block-design improvements.
- Background details.
- Other visual changes that can be represented as editable level objects.

### Scope

A local instruction should clearly identify that it applies to the current section. A whole-level instruction should explicitly say that it applies across the level. If a request is global but should preserve existing differences between sections, state that the instruction should maintain each section's identity.

### Follow-up instructions

Follow-ups should refine the current direction rather than restart the entire process unnecessarily. Examples:
- "Keep the current palette, but reduce the glow intensity."
- "Make the upper background more detailed while leaving the gameplay lane open."
- "Use fewer repeated shapes."
- "Carry the same mechanical motif into the next section."
- "The foreground is too busy; simplify it without removing the main structures."

These are illustrative examples. They do not imply that the current prototype executes Ask AI yet.

## Style mixing

A style mix combines the four documented styles using user-defined proportions. The proportions guide the overall visual direction. The README explicitly notes that they are not quotas for generating specific objects.

For example, a creator might use Modern Glow as the main influence and add a smaller amount of Detailed Tech. This should guide the overall appearance without requiring the system to generate a fixed number of glow objects or machines.

See [Styles and Decoration Controls](Styles-and-Controls.md) for details.

## Decoration controls

The project documentation identifies controls for:
- Detail.
- Density.
- Object budgets.
- Low Detail Mode organization.

These controls serve different purposes. Detail describes how elaborate the visual design should be. Density describes how much decoration occupies the available space. Object budgets help constrain complexity. LDM organization concerns how generated decoration is grouped or managed for lower-detail presentation.

The public docs do not specify numeric ranges or exact slider behavior. Do not invent values or assume a particular control layout.

## Export

The intended export workflow writes the decorated result to a separate copy. The source level should remain unchanged. Export is expected to support .gmd and .gdlvl, using the corresponding format handler.

After export, verify the output in Geometry Dash. Check that the level opens, gameplay remains intact, decoration is editable, and no source data was unintentionally lost.

## Session recovery

Progress recovery is intended to allow an interrupted decoration session to resume. A robust recovery workflow should preserve enough information to continue safely, including completed section work, relevant settings, and pending tasks. The exact persistence format and recovery interface are implementation details not defined in the current public documentation.

Do not treat a recovery file as a substitute for backing up the original level.
