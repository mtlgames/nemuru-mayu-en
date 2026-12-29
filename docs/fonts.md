# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| `tools/latin.py` | Original pixel drawings for this project | Repository licence | Yes | Single-byte text in the 8×12 renderer | Draw lowercase, grave accent, braces, pipe and tilde. Correct hash, asterisk and backslash. |

The build changes 34 glyphs in the player's executable. All other cells come from that disc.
The engine uses the bottom row and rightmost column for shadow. The maximum ink is 7×11.
See [the marker checks](re/markers.md) for the printable ASCII test.
