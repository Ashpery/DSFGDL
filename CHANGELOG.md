# DSFGDL Changelog

All notable changes to DSFGDL are documented here.

## 0.3.0 — Release candidate (2027-01-02)

### Major feature: screenshot approval before AI inspection
- Captured editor screenshots now open in an in-game preview before upload.
- **Continue** explicitly approves sending the screenshot to the configured AI Designer backend.
- **Deny** or closing the preview cancels the upload.
- The screenshot is kept local unless the user chooses Continue.
- Screenshot size and file-read checks remain in place before the preview is shown.

### Other changes
- Synchronized the Geode mod metadata, CMake project version, backend health version, and build artifact name to 0.3.0.
- Updated the project documentation to distinguish plan review from screenshot inspection and to clarify that export creates a separate .gmd copy.
- Kept the existing Geode mod icon at geode-mod/logo.png; it was not replaced with an unverified asset.

### Legacy compatibility build
- Added a separate Android64 build target for Geometry Dash 2.2081 and Geode 5.9.0.
- Added an isolated GitHub Actions workflow and a version-specific Geode artifact name.
- Kept the current Geometry Dash 2.2091 / Geode 6.1.0 build unchanged.
- This legacy target must pass its own CI build before its package is considered usable.

### Release status
This is a release candidate, not a published public release. The repository's release policy still requires a verified end-to-end demonstration of generated editable objects, rendered output, and original-gameplay preservation before public distribution.
