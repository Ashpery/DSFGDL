# DSFGDL Functions

This document describes the user-facing functions of DSFGDL.

> **Implementation status:** The items below describe the intended product
> workflow, not currently available features. The current Geode workspace
> processes level data already loaded in the editor, validates object IDs and
> coordinates, divides objects into horizontal sections, and saves a lossless
> native `.gdlvl` copy using the plist and nested gzip/base64 encoding used by
> Geometry Dash. It does not import files into the editor, export `.gmd`, generate
> decorations, or provide an AI service.

## Level Import and Export

- **Import `.gmd`:** open Geometry Dash levels in the `.gmd` format.
- **Import `.gdlvl`:** open Geometry Dash levels in the `.gdlvl` format.
- **Export `.gmd`:** save the decorated result in the `.gmd` format.
- **Export `.gdlvl`:** save the decorated result in the `.gdlvl` format.
- **Format Detection:** identify the input format and use the corresponding import/export handler.
- **Data Preservation:** retain level information that is not part of the decoration changes and report unsupported or malformed data instead of silently discarding it.

The AI decoration pipeline uses a shared internal level representation, so the decoration functions work consistently across both formats.

## Ask AI

**Ask AI** is the natural-language instruction interface built into the Geometry Dash editor.

Users can:
- Describe the visual changes they want in ordinary language.
- Apply an instruction to the current section or the whole level.
- Give follow-up instructions to refine the current decoration.
- Request style changes, palette adjustments, block-design improvements, background details, and other visual changes.

DSFGDL supplies the relevant level data, style settings, and existing decoration context to the AI Designer. Users do not need to write JSON or provide object IDs.

## AI Designer

- Analyze the selected section and its context.
- Create a structured decoration plan.
- Generate actual editable Geometry Dash objects.
- Follow the selected style mix and Ask AI instructions.
- Apply AI Critic feedback to improve the decoration.

## AI Critic

- Inspect rendered Geometry Dash previews together with relevant level data.
- Detect visual issues such as inconsistent details, weak block design, poor visual balance, and unclear gameplay.
- Compare sections to maintain consistency across the level.
- Send structured improvement instructions to the AI Designer.

The Critic evaluates and recommends changes; the Designer performs the edits.

## Section-Based Decoration

- Divide levels into manageable decoration sections.
- Generate and review each section independently.
- Keep neighboring sections visually consistent.
- Combine completed sections into the decorated output.

## Decoration Styles and Controls

Available styles:
- **Modern Glow**
- **Extreme Demon**
- **Artistic**
- **Detailed Tech**

Users can mix styles using proportions and control decoration detail, density, object budgets, and Low Detail Mode organization.

## Level Preservation and Recovery

- Keep the original level unchanged.
- Store generated decoration separately from original gameplay.
- Export the result as a separate level copy.
- Maintain recoverable decoration progress and undoable generated changes.
