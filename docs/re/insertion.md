# Text insertion

`tools/insert.py` (called by `tools/build.py`) writes the English into a fresh unpack. No file changes size and no
sector moves, so `FILELOC.DAT` stays as it is. Every write is declared, and the build stops if a byte changed
outside the declared ranges.

## Why nothing grows

The dungeon loads a map's grid and event chunk at `0x80163178` and the next buffer starts at `0x80176978`. The
largest chunk already uses all but about 200 bytes of that, while the English needs up to 4 KB more per map. So map
messages stay in their VM operands.

## Dialogue engine (`asm/hook.asm`)

The control byte list at `8016070C` has no handler for 04, 07, 0A and 0B. Both handler tables (dialogue `80160730`,
draw-at-once `801607BC`) get one:

| Code | Meaning |
|---|---|
| `07 n`, `0A n`, `0B n` | expand dictionary word `bank*255 + n-1` as a sub-string (same mechanism as `1B`) |
| `04 lo hi` | continue at entry `(lo-1) + (hi-1)*255` of the out-of-line table |

The voice-cue scanner (`801523CC`) reads raw bytes, so the hook first spells the message out into a scratch buffer.
Dictionary codes only work in text drawn by the box engine: map messages and choices, bestiary descriptions, and the
groups marked `self` in `docs/boxes.tsv`. Never use them in a directly drawn field.

The dictionary (`tools/dictionary.py`) is rebuilt from the script at each build. A message still too long for its
operand goes out of line. A 3-byte operand has room for one code only, so such a message becomes its own dictionary
entry.

## Free space

Both kanji glyph tables, `80063C10`-`800703B4`, in the EXE and therefore always resident. In order: the narrow and
tiny glyphs, the hook code, dictionary offsets and words, out-of-line table, scanner buffer, out-of-line strings
and overflow from the string pools. The build prints what is left.

## Narrow and tiny letters (`tools/narrow.py`)

A kanji code draws one 12x11 glyph. A narrow glyph holds two 5 px letters; a tiny one holds three 3 px letters on
each of two rows. They take the codes from `889F` upwards, so a narrow letter costs one byte.

## Pools

Strings reached by plain pointers are repacked in their pool; `lui`/`addiu` references, strings with no pointer and
heads of stride tables keep their place when they fit, else move to the EXE and are repointed (strings with no
pointer must fit: the build stops).
