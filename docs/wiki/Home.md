# DSFGDL Wiki

**Decoration Software For GD Levels (DSFGDL)** is a project intended to help Geometry Dash creators plan, generate, inspect, and refine level decoration with AI assistance. The project combines an in-game Geode interface with a Python backend. Its central idea is to make decoration an iterative, editable process rather than a one-click effect that hides how a level is built.

This wiki is the long-form guide to the project. It explains the intended workflow, the project architecture, decoration styles, controls, file handling, safety principles, troubleshooting, and development status. It is written to distinguish the design goals from capabilities that have actually been implemented and tested.

> **Status notice:** The repository currently describes an early Geode prototype. The documented product workflow is the intended feature set, not proof that every feature is already available. The current Geode prototype adds an editor button and opens a workspace popup with placeholder sections. AI decoration, Critic preview review, level-object modification, and Android on-device testing are not yet verified as complete.

## Start here

- [Getting Started](Getting-Started.md) — project concepts and the expected first-use flow.
- [Installation and Compatibility](Installation-and-Compatibility.md) — what the current prototype targets and what is needed to build it.
- [User Guide](User-Guide.md) — the planned editor workflow, sections, Designer, Critic, and Ask AI.
- [Styles and Decoration Controls](Styles-and-Controls.md) — the four named styles and the controls described by the project.
- [File Formats and Level Safety](File-Formats-and-Safety.md) — .gmd, .gdlvl, preservation, export, and recovery.
- [Architecture and AI Pipeline](Architecture-and-AI-Pipeline.md) — how the Geode side and Python side are intended to cooperate.
- [Troubleshooting and FAQ](Troubleshooting-and-FAQ.md) — common questions and careful diagnosis.
- [Development Status and Contributing](Development-and-Contributing.md) — milestones, verification rules, and release policy.

## What DSFGDL is intended to do

The project README describes these main functions:

1. Import Geometry Dash levels in .gmd and .gdlvl formats.
2. Analyze level structure, gameplay, objects, and visual context.
3. Divide a level into sections so decoration can be generated and reviewed in manageable areas.
4. Use an AI Designer to plan and create editable Geometry Dash decoration objects.
5. Accept natural-language instructions through Ask AI.
6. Render previews in Geometry Dash and have an AI Critic inspect them.
7. Send structured Critic feedback back to the Designer for revisions.
8. Mix Modern Glow, Extreme Demon, Artistic, and Detailed Tech styles.
9. Adjust decoration detail, density, object budgets, and Low Detail Mode organization.
10. Recover progress after an interrupted session.
11. Export a decorated result as a separate level copy, preserving the original level and gameplay.

These functions form the product vision. Refer to the development status page before treating any individual function as available in a particular build.

## The guiding principles

### Decoration should remain editable

The intended output is made from real Geometry Dash objects, not a flattened picture. This matters because creators should be able to inspect, move, recolor, remove, or otherwise edit generated decoration in the level editor. A screenshot can help the AI evaluate a result, but it is not a substitute for editable level data.

### The original level must be protected

The source level is treated as input, not as a disposable workspace. Generated decoration is intended to be stored separately and combined into a separate decorated copy. A successful workflow must preserve gameplay and retain source information that is not part of the decoration changes.

### The creator remains in control

Ask AI is designed to accept ordinary-language directions and follow-up refinements. Style proportions and decoration controls guide generation. The AI Designer creates changes; the Critic evaluates previews and recommends improvements. The creator decides what to request and whether the resulting look is acceptable.

### Review should be visual and iterative

The planned loop includes a Geometry Dash render preview. The Critic should evaluate what the game actually displays, not only an abstract object list. Its feedback is structured so that the Designer can revise the decoration. This is intended to reduce issues such as inconsistent details, poor balance, unclear gameplay, and abrupt transitions.

## Terminology

| Term | Meaning |
|---|---|
| Source level | The original level supplied for decoration. |
| Decorated copy | A separate output containing generated decoration. |
| Section | A manageable portion of a level processed and reviewed as a unit. |
| Designer | The AI component intended to plan and create editable decoration objects. |
| Critic | The AI component intended to inspect rendered previews and suggest fixes. |
| Ask AI | Natural-language instructions from the creator to the Designer. |
| Style mix | User-defined proportions of the available visual styles. |
| Object budget | A limit or target used to manage decoration complexity. |
| LDM | Low Detail Mode organization for generated decoration. |
| Shared representation | The internal level-data model used to make the pipeline consistent across input formats. |

## Project identity

The Geode mod metadata identifies the mod as `ashper.dsfgdl`, named DSFGDL, and lists Geometry Dash Android 2.2091 as its target. The repository's mod metadata currently specifies Geode 6.1.0 and version 0.2.1. Those metadata values describe the repository configuration; they do not establish that the current build has passed device testing.

The project is licensed under the MIT License. Consult the repository's LICENSE file for the complete license text.

## How to use this wiki

Treat pages describing user workflows as explanations of the planned product unless the page explicitly labels a function as implemented and verified. Treat the development page and current repository files as the source of truth for milestone status. When reporting a bug, include the exact build, device/platform, level format, steps, expected result, actual result, and relevant log or screenshot. Avoid assuming that a missing planned feature is a regression in the current prototype.

## Current prototype at a glance

The Geode-side README describes the current prototype as having:
- Geode project metadata and CMake configuration.
- An editor hook that adds a DSFGDL button.
- A native Geometry Dash alert popup.

The popup currently contains Overview, Designer, Critic, and Export buttons. The buttons update a status message indicating that the corresponding tools are coming next. They are interface placeholders, not evidence that the corresponding AI workflows are connected.

The current repository also has a development and release policy that requires real import/export, analysis, section management, AI Designer object generation, rendered Critic review, revision, and preservation tests before a stable release. See [Development and Contributing](Development-and-Contributing.md).
