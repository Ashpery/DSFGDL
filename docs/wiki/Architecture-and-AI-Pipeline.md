# Architecture and AI Pipeline

DSFGDL is designed as a Geode mod connected to a Python backend. The architecture separates the in-game integration from the processing workflow while using a shared internal representation of the level.

## High-level components

### Geode integration

The Geode mod is written in C++ and integrates with Geometry Dash. Its responsibilities include:
- Adding an entry point to the editor.
- Providing the in-game workspace.
- Interacting with the current editor context.
- Supporting safe preview capture and data transfer as those features are implemented.
- Presenting user-facing controls and status.

The current source code hooks EditorUI initialization, creates a DSFGDL button, and opens a popup. The popup contains four placeholder navigation entries. The current code does not yet implement the complete backend pipeline.

### Python backend

The Python backend is intended to coordinate:
- Level analysis.
- Section management.
- Decoration planning.
- AI Designer requests.
- AI Critic review.
- Progress recovery.
- Export coordination.

The repository's public README describes this architecture at a high level. The exact backend modules, APIs, transport, and persistence schema should be documented from implementation as they become available; this page does not invent those details.

### Shared level representation

The shared internal representation is intended to normalize the two supported file formats for processing. This means the higher-level decoration pipeline should not need separate design logic for every source format.

The representation must carry enough information to understand the level, preserve source data, add decoration, and export through the appropriate adapter.

## Intended data flow

The high-level flow is:

1. The Geode interface identifies the level or obtains the level data.
2. The format adapter imports the source into a shared representation.
3. The analysis stage inspects structure, gameplay, objects, and visual context.
4. The section manager divides the level into manageable portions.
5. The Designer receives section context, style settings, and Ask AI instructions.
6. The Designer creates a plan and editable decoration objects.
7. Geometry Dash renders a preview.
8. The Critic inspects the preview with relevant level data.
9. Structured feedback is passed to the Designer.
10. The Designer revises the decoration.
11. Completed sections are combined with preserved source data.
12. The export adapter writes a separate decorated copy.

This is the intended architecture, not a claim that all stages currently exist in the repository.

## Designer and Critic responsibilities

The Designer and Critic have different roles.

**Designer**
- Creates decoration plans.
- Generates editable Geometry Dash objects.
- Follows style preferences and Ask AI instructions.
- Applies revision feedback.

**Critic**
- Reviews rendered previews.
- Identifies visual issues.
- Considers gameplay readability.
- Checks visual balance and consistency.
- Sends structured recommendations to the Designer.

The Critic should not be confused with the component that directly edits objects. The documented division of responsibility is that the Critic evaluates and recommends while the Designer performs edits.

## Why rendered previews matter

An object list does not fully describe the visual result. Scale, layering, color, blending, glow, camera position, and the interaction of gameplay with decoration can affect what the player sees.

The planned pipeline therefore includes rendering in Geometry Dash and sending previews to the Critic. This gives the review stage access to the actual visual result rather than relying only on a text description of objects.

Preview review should be paired with level data. A screenshot alone may not explain which objects are gameplay, which are decoration, or how a visual issue relates to the level structure.

## Structured feedback

The public documentation says the Critic sends structured feedback to the Designer. It does not publish a complete feedback schema.

A useful feedback item should, at minimum, communicate:
- What visual issue was detected.
- Where it occurs.
- Why it matters.
- What kind of change may improve it.
- Whether it affects gameplay readability or only visual polish.

This is a design recommendation for useful feedback, not a claim about the current serialized schema.

## Section context and consistency

Section-based processing introduces a context problem: a section can look good by itself but fail to connect to its neighbors.

The intended system should consider relevant neighboring context when designing or reviewing a section. That context may include palette, recurring shapes, lighting, environmental motifs, and transition structure.

The public documentation confirms that the Critic should compare sections to maintain consistency. It does not specify the exact amount of neighboring context supplied to each AI request.

## Original-level protection in the architecture

A safe architecture separates source gameplay from generated decoration. This makes it easier to:
- Avoid accidental gameplay edits.
- Regenerate a section without rebuilding the source.
- Track generated objects.
- Remove or revise AI-generated work.
- Export a separate copy.
- Compare the output against the original.

The release policy requires the original gameplay to be preserved and verified with test files.

## Error handling principles

A robust pipeline should fail visibly and safely. In particular:
- Invalid input should produce a useful error.
- Unsupported data should be reported, not silently discarded.
- Failed generation should not corrupt the source level.
- Failed preview capture should not be treated as a successful Critic review.
- Failed export should leave the original intact.
- Interrupted sessions should be recoverable where supported.

These principles follow from the project's preservation and release requirements.

## Performance considerations

AI decoration can create large object counts and complex visual effects. Performance should be considered throughout the pipeline, not only after generation.

Relevant factors include:
- Object count.
- Effect complexity.
- Glow and blending.
- Number of layers.
- Preview rendering cost.
- Device capabilities.
- LDM organization.
- Section size.

The public documentation identifies detail, density, object budgets, and LDM organization as controls. It does not define a universal performance threshold.

## Architecture status

The current Geode source includes:
- Geode, EditorUI modification, and Popup headers.
- A popup workspace class.
- A status label.
- Four placeholder navigation buttons.
- Reading and displaying the default-style setting.
- An EditorUI hook that conditionally adds the DSFGDL button.
- A handler that opens the popup.

The Geode README explicitly says that AI decoration, Critic preview rendering, and level-object modification are not implemented in the current prototype. The Python backend workflow and end-to-end integration must be verified separately.

## Future implementation documentation

As components are implemented, update this page with:
- Module names and responsibilities.
- Actual data formats and schemas.
- Geode-to-backend communication method.
- Backend startup and shutdown behavior.
- Error codes and recovery behavior.
- Preview capture details.
- Generation and Critic request formats.
- Export and persistence behavior.
- Tests proving the implementation works.

Do not publish speculative implementation details as facts.
