# Installation and Compatibility

This page describes the repository's current Geode integration and the requirements stated by the project. It intentionally avoids inventing a downloadable release or claiming that an unverified build works on every device.

## Current compatibility target

The Geode mod metadata currently declares:
- Geometry Dash Android: 2.2091
- Geode: 6.1.0
- Mod identifier: `ashper.dsfgdl`
- Mod version in metadata: 0.2.1

The Geode-side README explicitly says that the Android target has not yet been compiled or tested on-device. Therefore, these values should be read as the configured target, not as a guarantee of verified compatibility.

The project may later support additional platforms or versions, but this page should only list a platform as supported after a build and runtime test have been completed for it.

## Installing a development build

The repository's development workflow uses GitHub Actions to build an Android64 Geode package. A successful workflow artifact is a development build, not automatically a stable product release.

A typical testing process is:

1. Open the DSFGDL repository on GitHub.
2. Open the Actions tab.
3. Select the relevant build workflow run.
4. Confirm that the workflow completed successfully.
5. Download the artifact produced by that exact run.
6. Check that the artifact is the expected Geode package.
7. Install it through the normal Geode mod installation process for the device.
8. Launch Geometry Dash and confirm that the mod loads.
9. Open a test level in the editor and check for the DSFGDL button.

The exact artifact name and workflow may change as the repository evolves. Always use the artifact from the run you intend to test; do not reuse an old package and assume it contains the latest code.

## Workflow approval is not a compile failure

GitHub Actions may require workflow approval before jobs run, particularly for certain contributions or branch contexts. A run that is marked as waiting for approval or action required, with no build jobs executed, is not evidence that the C++ code failed to compile.

Use this distinction:
- **Success:** the workflow completed successfully. Inspect the artifact and test it.
- **Failure:** one or more jobs actually ran and failed. Open the failed job and inspect the first meaningful error.
- **Action required / approval pending:** the workflow has not yet run because GitHub is waiting for an approval or permission step.
- **Cancelled / skipped:** inspect the run details to understand why no build was performed.

Do not modify source code merely to address an approval gate. First resolve the workflow permission or approval requirement, then inspect the actual build result.

## Building the Geode mod locally

The repository's CMake configuration requires:
- CMake 3.21 or newer.
- C++23 support.
- A configured Geode SDK.
- The `GEODE_SDK` environment variable pointing to the installed SDK.

The CMake project checks that `GEODE_SDK` exists and stops configuration with an explanatory error if it does not. It then adds the Geode SDK and calls `setup_geode_mod` for the DSFGDL target.

A local build should use the platform toolchain and configuration expected by the installed Geode SDK. The exact commands depend on the platform, SDK installation, and Geode build environment. Do not copy build commands from an unrelated Geode version without checking that they match the SDK in use.

### Common CMake configuration problems

**GEODE_SDK is not set**

CMake cannot find the SDK path. Set the environment variable to the actual installed SDK directory, then re-run configuration.

**The SDK path is wrong**

A path may exist but still not be a valid Geode SDK checkout or package. Confirm that the expected SDK CMake files are present and that the path points to the SDK root.

**C++ standard errors**

The project requests C++23. Use a compiler/toolchain supported by the selected Geode SDK and capable of compiling the required standard.

**Platform mismatch**

A desktop build configuration is not a substitute for an Android64 build. Confirm the toolchain and target platform before interpreting a successful local build as Android compatibility evidence.

## Repository workflow

The current GitHub Actions workflow is configured to build Android64 when relevant Geode files or the workflow itself change, and it also supports manual dispatch. It uploads a Geode artifact after locating the package produced by the build process.

A useful CI check includes:
- The workflow actually starts.
- The Android64 build job runs.
- The build step succeeds.
- A .geode package is produced.
- The expected package is copied to the artifact staging directory.
- Artifact upload succeeds.
- The artifact can be downloaded and inspected.
- The package can be installed and tested in Geometry Dash.

A green workflow is necessary but not sufficient for a release. Runtime testing is still required.

## Settings currently declared in mod.json

### Show DSFGDL editor button

The `show-editor-button` setting controls whether the editor integration adds the DSFGDL button. Its default is true.

### Compact editor button

The `compact-editor-button` setting chooses between the smaller and larger button scale. Its default is true.

### Default decoration style

The `default-style` setting is a string setting with four allowed values:
- Modern Glow
- Extreme Demon
- Artistic
- Detailed Tech

The current popup displays the selected default style. The setting does not, by itself, prove that a functioning decoration engine is available.

## Updating a development build

When testing a newer build:
1. Record the previous build identifier or commit.
2. Keep backups of any test levels.
3. Install the new package using the normal Geode process.
4. Confirm the mod version shown by Geode.
5. Re-run the same short test procedure.
6. Compare behavior against the previous build.
7. Keep logs for any regression.

If a new build fails but the previous one worked, record the two exact build identifiers and the smallest reproducible test case. This is more useful than saying only that "the latest version is broken."

## Compatibility reporting template

When reporting a compatibility problem, include:
- Device model (if relevant).
- Android version.
- Geometry Dash version.
- Geode version.
- DSFGDL version or commit.
- Whether the build was obtained from CI or built locally.
- Whether the mod appears in Geode's installed-mod list.
- Whether the game launches.
- Whether the editor button appears.
- Whether opening the popup causes an error.
- Relevant log output and a screenshot, if available.

Avoid posting private account details or unrelated personal information in public bug reports.
