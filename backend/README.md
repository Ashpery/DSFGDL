# DSFGDL Python backend

The first format adapter lives in `dsfgdl.formats.gdlvl`.

## GDLVL decoding

The adapter decodes both Base64+GZIP layers, reads Geometry Dash's plist-style
container, and extracts the inner `kS` level string.

```python
from pathlib import Path
from dsfgdl.formats.gdlvl import decode_gdlvl, analyze_level, export_level_data

decoded = decode_gdlvl(Path("level.gdlvl").read_bytes())
report = analyze_level(decoded.level_string)
payload = export_level_data(decoded)
```

Run the tests from this directory with:

```bash
python -m pytest
```

## Current scope and known limits

- The outer plist metadata and nested compressed level string are decoded.
- Standard semicolon-delimited object records are parsed as numeric
  key/value pairs. Fields `1`, `2`, and `3` are used as object ID, X, and Y.
- Pipe-delimited records are preserved byte-for-byte as special entries. They
  are not counted as ordinary objects or interpreted yet.
- The raw level string is retained in exports to avoid losing unsupported data.
- This is an initial `.gdlvl` adapter, not yet a complete `.gmd` importer,
  lossless editor, or Geometry Dash object-schema implementation.
- Trigger semantics, groups, colors, object relationships, and special
  metadata still require dedicated parsing and validation against more levels.
