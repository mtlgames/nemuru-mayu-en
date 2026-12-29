# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| `tools/latin.py` | Original pixel drawings for this project | Repository licence | Yes | Single-byte text in the 8×12 renderer | Draw lowercase, grave accent, braces, pipe and tilde. Correct hash, asterisk and backslash. |

The build changes 34 glyphs in the player's executable. All other cells come from that disc.
The engine uses the bottom row and rightmost column for shadow. The maximum ink is 7×11.
See [the marker checks](re/markers.md) for the printable ASCII test.

Fonts for the redrawn graphics (`tools/gfx.py`). All are under the SIL Open Font License 1.1, which allows pictures made with
them in any release; the licence text sits beside each file.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| `fonts/LiberationSans-Bold.ttf` | github.com/liberationfonts/liberation-fonts, 2.1.5 | OFL 1.1 | Yes | Prologue crawl, contest credits | none |
| `fonts/LiberationSerif-Bold.ttf` | same release | OFL 1.1 | Yes | Prologue captions | none |
| `fonts/IMFellEnglish-Regular.ttf` | github.com/google/fonts `ofl/imfellenglish` | OFL 1.1 | Yes | Opening movie sentences | none (struck twice for weight) |
| `fonts/Cinzel-Variable.ttf` | github.com/google/fonts `ofl/cinzel` | OFL 1.1 | Yes | Opening movie questions | weight axis 800 |
| `gfx/plaque_font.txt` | Original pixel capitals for this project | Repository licence | Yes | Dungeon plaque | |
| `tools/narrow.py` | Original pixel letters for this project | Repository licence | Yes | In-game narrow text (two letters to a 12 px cell) and the tiny two-row letters | |
