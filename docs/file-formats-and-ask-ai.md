# File Formats and Ask AI Requirements

This document records product requirements. It does not claim that these
features are implemented yet.

## Geometry Dash level formats

DSFGDL must support both:

- `.gmd`
- `.gdlvl`

The format layer should detect the input format, parse it into a shared
internal level representation, and preserve information that DSFGDL does not
need to modify.

The decoration pipeline should operate on this shared representation rather
than having separate AI logic for each file extension.

Import/export requirements:

1. Identify the format from the file contents where possible, not only the
   filename extension.
2. Parse the level into a common representation containing original objects,
   gameplay-relevant data, groups, colors, triggers, and other required fields.
3. Keep original data and generated decoration distinguishable.
4. Export to the appropriate supported format without overwriting the source.
5. Validate round-trip integrity with test files for both formats.
6. Report unsupported or malformed files clearly; never silently discard data.

The exact format specifications and compatibility edge cases must be
verified against real sample files before implementation is considered done.

## Ask AI interface

The native Geometry Dash interface must include an **Ask AI** entry point.

Users should be able to type natural-language instructions such as:

- "Make this section Detailed Tech with restrained glow."
- "Keep the current palette, but make the block design more varied."
- "Add depth to the background without making gameplay harder to read."

The instruction should be sent to the AI Designer as project/section context,
not treated as an unrestricted command to rewrite the whole level.

Expected behavior:

1. The user chooses whether the instruction applies to the current section
   or the whole level.
2. DSFGDL supplies the relevant level data, style settings, and existing
   decoration context to the model.
3. The Designer converts the request into a structured decoration plan and
   editable object changes.
4. The Critic reviews the resulting rendered preview.
5. The user can review the proposed changes before they are committed to the
   separate output copy.

The interface should support follow-up instructions and preserve conversation
context for the current decoration job. It must not require users to write
technical JSON or object IDs.

Safety and integrity rules:

- Never modify original gameplay objects unless the user explicitly enables
  a separate, clearly labeled gameplay-editing feature in the future.
- Never overwrite the source level.
- Treat AI output as untrusted until validated by the level-data layer.
- Reject invalid object data and changes outside the selected scope.
- Keep an undoable record of generated changes.

## Geode mod listing assets

Before public release, prepare:
- A clear, accurate Geode mod description.
- A cover image matching the final mod identity and interface.

Do not present placeholder artwork or unfinished feature claims as final
listing assets.
