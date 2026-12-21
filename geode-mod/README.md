# DSFGDL Geode Mod

This directory contains the Geometry Dash integration.

## Current prototype milestone

- Geode mod project metadata and CMake configuration.
- An editor hook that adds a DSFGDL button.
- The button opens a native Geometry Dash alert.

This is an internal development prototype, not a release. It does not yet
perform AI decoration, render Critic previews, or modify level objects.

## Build

Build with the Geode SDK installed and the `GEODE_SDK` environment variable
pointing to that SDK. Configure and build this directory with CMake using the
toolchain and platform settings required by Geode.

## Compatibility

The initial metadata targets Geometry Dash Android 2.2091. This target has
not yet been compiled or tested on-device.
