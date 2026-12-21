# Development and Release Policy

DSFGDL is developed through internal prototype milestones. Commits on the
development branch are work-in-progress snapshots, not product releases.

## Release rule

Do not publish a version, tag a release, or distribute a release build until
AI decoration is functional.

A release candidate must demonstrate all of the following:

1. Import and parse both supported Geometry Dash level formats: `.gmd` and `.gdlvl`.
2. Export decorated results in the supported format workflow without damaging the original.
3. Analyze the level and divide it into decoration sections.
4. Accept user instructions through an "Ask AI" interface and pass them to the AI Designer.
5. Use an AI Designer to generate actual editable Geometry Dash objects.
6. Insert generated objects into a separate level copy.
7. Render the decorated result in Geometry Dash.
8. Send rendered previews and relevant level data to the AI Critic.
9. Apply Critic feedback through the Designer.
10. Preserve original gameplay and verify both level formats with test files.

A menu, screenshot capture, backend connection, file-picker mockup, or mock AI
response alone does not satisfy the release requirement.

## Prototype sequence

1. Geode editor integration and native in-game UI.
2. Safe preview and screenshot capture.
3. Level-format detection and import/export adapters for `.gmd` and `.gdlvl`.
4. Level-data transfer between Geode and Python.
5. "Ask AI" instruction interface and prompt-to-decoration workflow.
6. First real AI-generated editable decoration.
7. AI Critic review and revision loop.
8. End-to-end testing and release validation.

## Geode listing assets

Before the first public Geode release, prepare the final mod description and
a cover image. These are release-preparation tasks, not prerequisites for
internal prototype commits.

Do not describe a milestone as complete until it has been built and tested.
