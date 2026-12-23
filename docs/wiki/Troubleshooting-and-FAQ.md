# Troubleshooting and FAQ

This page focuses on diagnosing the current prototype and on the expected full product. The first step in any investigation is to identify which build and milestone is being tested.

## Before troubleshooting

Record:
- DSFGDL version or commit.
- Geometry Dash version.
- Geode version.
- Platform and device.
- Whether the package came from GitHub Actions or a local build.
- The exact steps that reproduce the problem.
- The expected behavior.
- The actual behavior.
- Relevant logs and screenshots.

Without this information, it is easy to mistake an unimplemented feature for a bug or to investigate the wrong build.

## The DSFGDL button does not appear

Check:
1. Is DSFGDL installed and enabled in Geode?
2. Does the game load without reporting a mod error?
3. Is the `show-editor-button` setting enabled?
4. Are you opening a level in the editor?
5. Is the installed package the build you intended to test?

The current code checks the `show-editor-button` setting before adding the editor button. If the setting is disabled, the hook returns without adding it.

If the setting is enabled and the button still does not appear, collect the mod log and exact build information.

## The button appears but the popup does not open

Check whether:
- The game remains responsive after tapping the button.
- The popup appears behind another UI element.
- The mod log contains an error.
- The issue occurs in every level or only one.
- The issue occurs after restarting the game.

The current code attempts to create the popup and show it if creation succeeds. A failure may occur before or during popup initialization. A useful report should include the log around the button press.

## Designer, Critic, or Export only changes the status text

This is expected for the documented prototype. The current popup's four entries are placeholders. Selecting Designer, Critic, or Export updates the status label to say that the relevant tools are coming next.

This behavior does not prove that a backend request failed. The current Geode README explicitly states that AI decoration, Critic previews, and level-object modification are not yet implemented in the prototype.

## The selected style is displayed but does not change decoration

The current prototype reads the `default-style` setting and displays it in the popup. A displayed setting is not evidence that the AI Designer is connected or that style-based generation is available.

The metadata currently lists four allowed styles: Modern Glow, Extreme Demon, Artistic, and Detailed Tech.

## GitHub Actions says "Action required"

A workflow may be waiting for approval or permission before any build job starts. If the run has no executed jobs, this is not a compiler error.

What to do:
1. Open the exact workflow run.
2. Check whether GitHub offers an approval action.
3. If you are authorized and the workflow is expected, approve it using GitHub's interface.
4. Wait for the job to run.
5. If it fails, open the failed job and inspect the log.
6. Share the first meaningful error, not only the overall red status.

Do not edit source code to fix an approval gate. Resolve the workflow gate first.

## GitHub Actions fails during compilation

Open the failed job and identify the first compiler or CMake error. Later errors may be consequences of the first failure.

Useful details include:
- CMake version.
- Compiler and toolchain.
- Geode SDK version.
- Target platform.
- Exact source file and line from the error.
- Whether the failure happens locally and in CI.

Do not assume that a build failure is caused by the last changed file. Check the first error and the relevant build configuration.

## No .geode artifact is uploaded

The workflow expects the build process to produce a .geode package and then stages it for upload. If no package is found, inspect the build output and the artifact preparation step.

Possible categories include:
- Build did not complete.
- Build output directory differs from the workflow's expectation.
- Package generation failed.
- The artifact preparation step could not locate the package.
- Upload failed after packaging.

These are diagnostic categories, not claims about a particular failed run. Use the actual workflow log to identify the cause.

## The mod does not load after installation

Confirm:
- The package was built for the intended platform.
- The Geometry Dash and Geode versions match the declared target.
- The artifact is complete and not a renamed unrelated file.
- Geode reports the mod's load status.
- The log contains no dependency or metadata errors.

The repository's Geode README says Android 2.2091 has not yet been compiled or tested on-device. A CI artifact alone does not establish runtime compatibility.

## A level import or export fails

The full import/export pipeline is part of the product requirements, but the current prototype does not yet demonstrate the complete workflow.

For a format issue, include:
- Whether the file is .gmd or .gdlvl.
- Whether the failure occurs during detection, parsing, decoration, or export.
- Whether the same file can be opened in Geometry Dash.
- A minimal test file if it can be shared safely.
- The exact error message.

Never use the only copy of an important level as a test input.

## The exported level changes gameplay

Treat this as a critical data-preservation issue. Keep the original and failed output. Do not overwrite either file. Compare the original and exported level data and identify what changed.

The development policy requires preservation of original gameplay. A build should not be considered release-ready until this behavior is tested for both supported formats.

## Frequently asked questions

### Is DSFGDL a Geometry Dash mod or a separate program?

It is intended to be both a Geode mod and a Python backend. The Geode side provides in-game integration, while the backend coordinates analysis, decoration, review, and export.

### Does the current prototype automatically decorate levels?

No. The current Geode README says the prototype does not yet perform AI decoration or modify level objects.

### Does the current Critic inspect screenshots?

Not in the documented current prototype. Rendered preview review is part of the intended feature set, but the Geode README says Critic previews are not yet implemented.

### Can I tell the AI what to make?

Ask AI is a documented planned feature. It is intended to accept natural-language instructions for a section or the whole level, including follow-up refinements. Its full workflow is not yet verified in the current prototype.

### Which styles are planned?

Modern Glow, Extreme Demon, Artistic, and Detailed Tech.

### Can styles be mixed?

Yes, style mixing is part of the documented product design. User-defined proportions guide the overall visual direction and are not quotas for specific object types.

### Which formats are planned?

.gmd and .gdlvl for import and export.

### Will DSFGDL overwrite my original level?

The intended design is to keep generated decoration separate and export a decorated copy. The release policy requires original gameplay preservation. Always keep your own backup while testing development builds.

### Is the current Android target verified?

The metadata targets Geometry Dash Android 2.2091, but the Geode README says that target has not yet been compiled or tested on-device.

### Is a CI build a stable release?

No. A successful development workflow artifact is not automatically a stable release. The release policy requires all core workflows and preservation tests to be demonstrated first.

### What must be complete before version 1.0.0?

See [Development and Contributing](Development-and-Contributing.md). The required checks include both format handlers, analysis and sections, Ask AI, real editable Designer output, separate-copy insertion, Geometry Dash rendering, Critic review and revision, and gameplay preservation.

## Bug report template

Use this template when reporting an issue:

**Title:** Short description of the problem

**Build:** DSFGDL version or commit

**Platform:** Device and operating system

**Geometry Dash:** Version

**Geode:** Version

**Test level:** Format and relevant details

**Steps to reproduce:**
1. First step
2. Second step
3. Final step

**Expected result:** What should happen?

**Actual result:** What happened instead?

**Frequency:** Always, sometimes, or once

**Logs:** Relevant error output

**Attachments:** Screenshot or minimal test file, if appropriate

Avoid including passwords, tokens, private account information, or unrelated personal details.
