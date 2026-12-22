# DSFGDL Geode Mod

This directory contains the Geometry Dash integration.

## Current prototype milestone

- The editor hook adds a DSFGDL button and opens the native workspace for the
  level currently open in the editor.
- The local pipeline validates serialized level objects, computes bounds,
  builds 1,000-unit sections, and reports data-integrity warnings.
- **Save .gdlvl** opens the system save picker and writes a lossless native
  Geometry Dash level copy to a user-selected location without modifying the
  open level.

This is an internal development prototype. AI decoration, rendered Critic
previews, direct file import, `.gmd` export, and generated-object insertion are
not implemented.

## Build

Build with the Geode SDK installed and the `GEODE_SDK` environment variable
pointing to that SDK. Configure and build this directory with CMake using the
toolchain and platform settings required by Geode.

## Compatibility

The initial metadata targets Geometry Dash Android 2.2091. This target has
not yet been compiled or tested on-device.
