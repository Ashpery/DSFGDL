# File Formats and Level Safety

DSFGDL is intended to import and export Geometry Dash levels in .gmd and .gdlvl formats. The project documentation describes a shared internal level representation so that analysis and decoration can operate consistently across both formats.

## Supported formats

### .gmd

The project lists .gmd as a supported import and export format. The corresponding format handler is intended to read the level into the shared internal representation and write the decorated result back out.

### .gdlvl

The project also lists .gdlvl as a supported import and export format. The format should follow the same high-level pipeline as .gmd: detect the format, parse the source, process a shared representation, and export using the matching handler.

### Format detection

The documented workflow includes format detection so that the appropriate import/export handler can be selected. The exact detection logic is an implementation detail. A robust implementation should not rely only on a filename extension if the file contents can provide stronger evidence.

## Shared internal representation

The AI decoration pipeline is intended to use a shared internal level representation. This allows the Designer and Critic workflow to be consistent regardless of which supported file format was used as input.

The shared representation should preserve the information needed to:
- Understand the level's structure.
- Distinguish gameplay from decoration.
- Identify section boundaries.
- Add generated decoration.
- Retain data that is not part of the requested changes.
- Export the decorated result in the selected format.

The public documentation does not define the complete internal schema. Do not assume undocumented field names, object encodings, or conversion behavior.

## Data preservation

The project documentation explicitly calls for retaining level information that is not part of decoration changes and reporting unsupported or malformed data rather than silently discarding it.

This is a critical safety requirement. A converter that successfully writes a file but silently drops unsupported data is not a safe converter.

A useful import/export validation process should compare the original and exported level for:
- Gameplay structure.
- Object properties unrelated to decoration.
- Triggers and their relevant settings.
- Colors and channels.
- Groups and links.
- Level metadata.
- Other format-specific fields supported by the parser.

The exact comparison method depends on the implementation. The principle is that decoration should not silently alter unrelated source data.

## Original-level protection

The README and function documentation describe a separate decorated copy. The original level should remain unchanged.

A safe workflow should:
1. Preserve the source file.
2. Create a separate working representation.
3. Store generated decoration separately from original gameplay.
4. Combine the generated decoration into an output copy.
5. Export to a new file or level copy.
6. Verify the result independently.

Do not overwrite the only copy of a source level during testing. Keep a backup even when the software claims to preserve the original.

## Gameplay preservation

The development policy requires preservation of original gameplay. This means decoration generation should not unintentionally move, remove, or alter gameplay objects.

The project should test that:
- Existing gameplay objects remain present.
- Their positions and relevant properties are unchanged.
- Generated decoration does not block or obscure critical routes.
- Triggers continue to behave as intended.
- Export and re-import do not damage gameplay data.

Visual readability is also important. An object can remain technically unchanged but become difficult to see because decoration is placed over it. The Critic is intended to review rendered previews for unclear gameplay, while data-level validation should protect the underlying objects.

## Editable output

The Designer is intended to create actual editable Geometry Dash objects. A flattened screenshot or a single image object would not satisfy the stated requirement.

Editable output should be inspectable in the Geometry Dash editor. Creators should be able to select and modify generated objects. The exact grouping and organization strategy is an implementation detail.

## Export workflow

The intended export process is:
1. Select the desired output format.
2. Validate the internal level representation.
3. Combine generated decoration with the preserved source data.
4. Write the output using the matching format adapter.
5. Report any unsupported or malformed data.
6. Re-open the exported result.
7. Verify gameplay and decoration.
8. Keep the source unchanged.

A successful write operation alone is not enough. The exported file should be reopened and tested.

## Recovery and backups

Progress recovery is one of the documented product functions. It is intended to let a creator resume an interrupted session.

Recovery should not replace source backups. Keep:
- The original source level.
- The latest known-good exported copy.
- Any session or progress data that the implementation exposes.
- The build identifier used to generate the output.

If a session is corrupted, return to the original level and the last known-good output rather than repeatedly overwriting the same file.

## Test matrix

A meaningful format test plan should include both supported formats and more than one kind of level.

| Test category | What to verify |
|---|---|
| Basic import | A simple valid level parses successfully. |
| Complex import | More complicated structures remain represented. |
| Malformed input | Errors are reported clearly. |
| Unsupported data | Unsupported fields are not silently discarded. |
| Round-trip | Import followed by export preserves unrelated data. |
| Decoration insertion | Generated objects are added to a separate copy. |
| Gameplay preservation | Existing gameplay remains unchanged. |
| Re-import | Exported output can be opened and parsed again. |
| Runtime | Exported level opens in Geometry Dash. |
| Editability | Generated objects can be selected and edited. |

## Troubleshooting format problems

**The file is not recognized**

Confirm the file is a valid level file and that the format is one of the supported types. Record the extension and any parser error. Do not rename a file to a different extension as a substitute for conversion.

**The import succeeds but the level looks different**

Compare the source and imported representation. Determine whether the issue is caused by parsing, unsupported data, rendering, or the preview environment.

**The export succeeds but Geometry Dash cannot open it**

Preserve the failed output and the original. Record the format, file size, build, and any export log. Do not overwrite the source while investigating.

**Gameplay changed after decoration**

Treat this as a high-priority correctness issue. Compare the original gameplay data with the exported copy and identify the first changed object or property. Do not distribute the result as a safe decorated copy until the cause is understood.

## Safety checklist

- [ ] Original source is backed up.
- [ ] Input format is correctly identified.
- [ ] Import errors are reported.
- [ ] Unsupported data is not silently discarded.
- [ ] Generated decoration is stored separately.
- [ ] Output is a separate copy.
- [ ] Gameplay data is preserved.
- [ ] Exported file can be reopened.
- [ ] Generated objects are editable.
- [ ] The final level is tested in Geometry Dash.
