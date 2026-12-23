# Development and Contributing

This page explains the project's development expectations and release policy. DSFGDL is developed through internal prototype milestones. Development commits are work-in-progress snapshots, not product releases.

## Source of truth

Use the repository files to verify current implementation:
- README.md describes the project and intended main functions.
- DEVELOPMENT.md defines the release rule and prototype sequence.
- geode-mod/README.md describes the current Geode prototype.
- geode-mod/mod.json declares mod metadata and settings.
- geode-mod/src/main.cpp contains the current Geode-side implementation.
- .github/workflows/build.yml defines the Android64 CI workflow.

This wiki provides a readable guide, but it should not override implementation or the release policy.

## Release rule

Do not publish a stable version, tag a release, or distribute a release build until AI decoration is functional.

A release candidate must demonstrate all of the following:

1. Import and parse both supported Geometry Dash level formats: .gmd and .gdlvl.
2. Export decorated results in the supported format workflow without damaging the original.
3. Analyze the level and divide it into decoration sections.
4. Accept user instructions through Ask AI and pass them to the AI Designer.
5. Use an AI Designer to generate actual editable Geometry Dash objects.
6. Insert generated objects into a separate level copy.
7. Render the decorated result in Geometry Dash.
8. Send rendered previews and relevant level data to the AI Critic.
9. Apply Critic feedback through the Designer.
10. Preserve original gameplay and verify both level formats with test files.

A menu, screenshot capture, backend connection, file-picker mockup, or mock AI response alone does not satisfy the release requirement.

## Prototype sequence

The repository's development policy lists this sequence:

1. Geode editor integration and native in-game UI.
2. Safe preview and screenshot capture.
3. Level-format detection and import/export adapters for .gmd and .gdlvl.
4. Level-data transfer between Geode and Python.
5. Ask AI instruction interface and prompt-to-decoration workflow.
6. First real AI-generated editable decoration.
7. AI Critic review and revision loop.
8. End-to-end testing and release validation.

The order provides a practical progression from the in-game entry point to a verified end-to-end workflow. A milestone should not be described as complete until it has been built and tested.

## Current Geode prototype

The Geode README describes the current prototype as containing:
- Project metadata and CMake configuration.
- An editor hook that adds a DSFGDL button.
- A native Geometry Dash alert popup.

It explicitly states that the prototype does not yet perform AI decoration, render Critic previews, or modify level objects. The Android target has not yet been compiled or tested on-device.

The source code currently:
- Includes Geode, EditorUI modification, and Popup headers.
- Defines a DSFGDL workspace popup.
- Displays a status label.
- Creates Overview, Designer, Critic, and Export buttons.
- Updates the status label when those buttons are selected.
- Reads the default-style setting and displays it.
- Hooks EditorUI initialization.
- Adds the DSFGDL button when the show-editor-button setting is enabled.
- Opens the workspace popup when the button is selected.

This is an interface milestone, not the completed product.

## Build configuration

The CMake file:
- Requires CMake 3.21.
- Requests C++23.
- Defines the DSFGDL project.
- Collects C++ source files under src.
- Builds a shared library.
- Requires the GEODE_SDK environment variable.
- Adds the Geode SDK and calls setup_geode_mod.

The Android64 GitHub Actions workflow builds the Geode mod using the Geode SDK build container and stages the resulting .geode package as an artifact.

A CI workflow should be evaluated in stages: did it start, did the job run, did compilation succeed, was the package produced, was the artifact uploaded, and was the package tested in-game? These are separate checks.

## Testing expectations

Testing should cover more than compilation.

### Geode integration tests

- Mod metadata is accepted.
- The mod loads in the intended Geode version.
- The editor hook runs.
- The editor button appears when enabled.
- The button is hidden when the setting is disabled.
- Compact and normal button scales behave as expected.
- The popup opens and closes safely.
- The popup layout works at supported resolutions.
- The default style setting is displayed correctly.

### Format tests

- .gmd import.
- .gdlvl import.
- Format detection.
- Valid input.
- Malformed input.
- Unsupported data handling.
- Round-trip preservation.
- Export and re-import.

### AI pipeline tests

- Ask AI receives the intended scope and instruction.
- Designer receives level and style context.
- Designer produces editable objects.
- Objects are inserted into a separate copy.
- Geometry Dash renders the result.
- Critic receives the rendered preview and relevant level data.
- Critic findings are structured and actionable.
- Designer can apply feedback.
- A revised preview can be inspected.

### Preservation tests

- Original source remains unchanged.
- Gameplay objects remain unchanged.
- Generated decoration is distinguishable from source objects.
- Export does not silently discard unrelated data.
- Failed operations do not corrupt the original.
- Recovery can resume an interrupted session where supported.

## Reporting implementation status

Use precise status labels:
- **Implemented:** code exists.
- **Built:** the relevant target compiles.
- **Tested:** a defined test was run.
- **Verified:** the expected behavior was observed and recorded.
- **Planned:** intended but not implemented.
- **Unverified:** implementation or runtime behavior has not been confirmed.

For example, a setting present in mod.json is implemented as metadata, but its full downstream effect may still be unverified. A successful compile proves that the code built, not that the feature works in-game.

## Contribution guidelines

Before changing code:
1. Identify the exact issue or milestone.
2. Read the relevant implementation and docs.
3. Determine what behavior is expected.
4. Make the smallest change that addresses the issue.
5. Build the intended platform.
6. Run the relevant tests.
7. Update documentation to match the verified behavior.

Avoid unrelated refactors during a focused bug fix. Preserve existing user work and do not overwrite level files or branches without authorization.

## Documentation updates

When a feature is implemented:
- Update the relevant wiki page.
- Mark the feature status accurately.
- Document user-visible controls.
- Document important limitations.
- Add troubleshooting information.
- Link or describe the test evidence.
- Keep the README concise and aligned with the actual product.

When behavior changes, remove stale instructions rather than leaving conflicting versions in the guide.

## Geode listing assets

Before the first public Geode release, prepare:
- The final mod description.
- A cover image.

The development policy says these are release-preparation tasks, not prerequisites for internal prototype commits.

## Stable release checklist

- [ ] Both .gmd and .gdlvl import correctly.
- [ ] Both format workflows preserve unrelated data.
- [ ] Analysis and section management work.
- [ ] Ask AI sends instructions to the Designer.
- [ ] Designer generates editable Geometry Dash objects.
- [ ] Generated objects are inserted into a separate copy.
- [ ] Geometry Dash renders the decorated level.
- [ ] Critic reviews rendered previews and relevant data.
- [ ] Designer applies Critic feedback.
- [ ] Original gameplay is preserved.
- [ ] End-to-end tests pass for both formats.
- [ ] Android target is built and tested on-device.
- [ ] Geode description and cover image are ready.
- [ ] Documentation matches verified behavior.

## Project roadmap note

The public documentation should describe the currently promised main functions. Additional ideas or experimental systems should not be presented as released features until they are implemented and tested. Keep private planning notes separate from user-facing feature claims.
