# Development and Release Policy

DSFGDL is developed through internal prototype milestones. Commits on the
development branch are work-in-progress snapshots, not product releases.

## Release rule

Do not publish a version, tag a release, or distribute a release build until
AI decoration is functional.

A release candidate must demonstrate all of the following:

1. Import or read a Geometry Dash level without damaging the original.
2. Analyze the level and divide it into decoration sections.
3. Use an AI Designer to generate actual editable Geometry Dash objects.
4. Insert the generated objects into a separate level copy.
5. Render the decorated result in Geometry Dash.
6. Send rendered previews and relevant level data to the AI Critic.
7. Apply Critic feedback through the Designer.
8. Export the decorated copy while preserving original gameplay.

A menu, screenshot capture, backend connection, or mock AI response alone does
not satisfy the release requirement.

## Prototype sequence

1. Geode editor integration and native in-game UI.
2. Safe preview and screenshot capture.
3. Level-data transfer between Geode and Python.
4. First real AI-generated editable decoration.
5. AI Critic review and revision loop.
6. End-to-end testing and release validation.

Do not describe a milestone as complete until it has been built and tested.
