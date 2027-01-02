# Private Visual Reference Library (VRL)

This directory contains **real Geometry Dash screenshots**, not generated placeholders or coordinate recipes.

## Add a reference

1. Add a screenshot you have permission to use under `images/` (`.png`, `.jpg`, `.jpeg`, or `.webp`).
2. Add an entry to `references.json`:

```json
[
  {
    "id": "unique-reference-id",
    "file": "images/example.png",
    "styles": ["Modern Glow", "Detailed Tech"],
    "tags": ["platform", "glow", "background"],
    "detail": "high",
    "density": "medium",
    "description": "Short factual description of the visible decoration."
  }
]
```

3. Only add genuine in-game captures, and record/retain the source and permission information alongside the reference when needed. Do not add screenshots copied from creators without permission.

The backend ranks entries by style mix and section/instruction tags, then sends up to three actual images to the configured vision-capable Designer model. Missing, invalid, oversized, or unsafe paths are ignored. Images are limited to 5 MB each.

## Storage

The default directory is this folder. Set `DSFGDL_VRL_DIR` to a persistent directory on the backend host if the screenshots should survive deploys. The manifest and image files must be deployed together. The repository intentionally starts with an empty manifest until real, permission-cleared screenshots are supplied.
