# Getting Started

This page introduces the DSFGDL workflow and explains how to approach the project without confusing the intended product with the current prototype.

## 1. Understand the two parts

DSFGDL is planned as two cooperating components:

- **Geode mod (C++):** runs inside Geometry Dash and provides the in-game entry point and editor interface.
- **Python backend:** coordinates level analysis, section management, AI generation, preview review, and export.

The Geode side is where the creator interacts with DSFGDL. The backend is intended to handle the more involved processing. They are expected to exchange level data through a shared internal representation.

A working button or popup is only the beginning of this system. The full workflow also requires reliable transfer of level data, format adapters, actual generated objects, preview capture, Critic feedback, and safe export.

## 2. Check the build status first

Before following a tutorial or looking for a feature, check the repository's current status. In particular:

1. Read the project README for the intended feature list.
2. Read DEVELOPMENT.md for milestone and release requirements.
3. Read geode-mod/README.md for the current Geode prototype state.
4. Check recent commits and CI workflow results for the exact branch or build you are using.

Do not assume that a feature is available simply because it has a page in this wiki. The wiki explains the planned product unless a page explicitly states that a feature has been implemented and verified.

## 3. Expected first-use workflow

The intended end-to-end experience is expected to look like this:

1. Open a level in the Geometry Dash editor.
2. Open the DSFGDL workspace from the editor interface.
3. Import or select the level data for processing.
4. Let DSFGDL inspect the level and establish its structure and visual context.
5. Divide the level into sections.
6. Choose a visual style or a style mix.
7. Set decoration preferences such as detail, density, object budget, and LDM organization.
8. Use Ask AI to describe the desired appearance or a specific change.
9. Ask the Designer to create editable decoration for the selected section.
10. Render the section in Geometry Dash.
11. Ask the Critic to inspect the rendered preview.
12. Review the Critic's findings and allow the Designer to revise the decoration.
13. Repeat section by section, checking consistency between neighboring sections.
14. Combine completed decoration into a separate copy.
15. Export and verify the decorated copy while keeping the source level unchanged.

This sequence describes the intended pipeline. The current prototype does not yet complete these steps.

## 4. Preparing a level for a future decoration session

A useful source level should be saved before experimentation. Keep a known-good original copy and avoid using the only copy of a level as a test target. If a level has unusual triggers, custom objects, complex gameplay interactions, or format-specific data, note those details before testing an importer.

It is useful to know:
- Which level format you are testing (.gmd or .gdlvl).
- Whether the level uses custom objects or unusual editor features.
- Whether the level contains gameplay-critical triggers or carefully timed effects.
- Which sections are intended to remain visually simple.
- Which visual elements are already part of the original level.
- Whether the level has a strict object budget or performance target.

These notes help distinguish a decoration issue from an import, conversion, or rendering issue.

## 5. Choosing a section

Section-based decoration is intended to make the process easier to control. Rather than asking the Designer to handle an entire long level in one operation, the creator can focus on a portion, review it, and continue.

A good section boundary should be visually and musically sensible. A transition, change of gameplay mode, background shift, or major color change can be a natural boundary. However, section boundaries should not be treated as isolated walls: neighboring sections still need consistent palettes, motifs, lighting, and structural language.

When deciding how to divide a level, consider:
- Major gameplay changes.
- Music phrases and drops.
- Background or environment transitions.
- Changes in color palette.
- Changes in visual density.
- Areas where the creator wants a different style emphasis.

The project documentation describes section-based processing, but does not currently prescribe a fixed section length or automatic boundary algorithm.

## 6. Writing a useful Ask AI instruction

Ask AI is intended to understand natural-language instructions. A strong instruction states the desired visual result, the target area, and any constraints that should not be broken.

For example:
- "Make this section feel like a cold industrial facility, using dark metal shapes and restrained cyan lighting."
- "Keep the existing block design, but make the background less empty."
- "Reduce visual density around the wave path so the gameplay reads clearly."
- "Use the same palette and mechanical motifs as the previous section."
- "Make the transition into the next section smoother without changing the gameplay."

These examples are illustrative prompts, not claims that the current prototype can execute them.

Avoid instructions that contradict each other. If a result is too dense and too empty at the same time, specify which part should be dense and which part should stay open. If the request applies only to one section, make that scope explicit. If the request should affect the whole level, say so.

## 7. Reviewing generated work

A useful review should consider more than whether the decoration looks impressive in isolation. Check:
- Does the decoration support the intended theme?
- Is the gameplay route readable?
- Are important hazards and movement spaces visually clear?
- Do objects align with the level's visual rhythm?
- Are repeated shapes consistent?
- Does the section connect naturally to its neighbors?
- Is the object count reasonable?
- Does the result remain performant on the target device?
- Is the original gameplay unchanged?

The planned Critic is intended to help identify visual issues, but creator review remains important.

## 8. What to do if you only see the prototype popup

If the DSFGDL button opens a popup with Overview, Designer, Critic, and Export entries, and selecting them only changes a status label, that matches the documented prototype behavior. It does not mean the AI backend has failed to respond; those actions are currently placeholders.

For this prototype, focus testing on whether:
- The mod loads.
- The editor button appears when enabled.
- Hiding the button through the setting works.
- The popup opens reliably.
- The UI remains usable at the target resolution.
- The build installs and starts without errors.

Record the exact build and platform. Do not report missing AI generation as a regression unless that feature has been implemented in the build being tested.

## 9. A simple first-test checklist

- [ ] Confirm the Geometry Dash version.
- [ ] Confirm the Geode version.
- [ ] Confirm the DSFGDL build or commit.
- [ ] Keep a backup of the test level.
- [ ] Confirm the mod loads.
- [ ] Confirm the editor button appears.
- [ ] Open and close the workspace several times.
- [ ] Test the editor-button visibility setting.
- [ ] Test the compact-button setting.
- [ ] Test each available default-style value.
- [ ] Record any crash, missing UI, or layout issue.
- [ ] Keep logs and screenshots with the report.

## 10. Where to go next

Read [Installation and Compatibility](Installation-and-Compatibility.md) for the current build setup, [User Guide](User-Guide.md) for the planned full workflow, and [Troubleshooting and FAQ](Troubleshooting-and-FAQ.md) if the mod does not behave as expected.
