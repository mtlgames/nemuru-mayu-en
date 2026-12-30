# Text insertion

`tools/insert.py` (called by `tools/build.py`) writes the English into a fresh unpack. No file changes size and no
sector moves, so `FILELOC.DAT` stays as it is.

## Build checks (`tools/build.py`, or `--audit` for a fresh unpack with no outputs; `tools/check.py` runs the audit)

- Writes (`tools/verify.py`): the allowlist comes from the original disc (pools, verified pointer slots, hook sites,
  the two kanji tables, asset spans), not from the writes themselves. Every logical write is logged with old and new
  bytes (`build/writes.log`); two writers may not overlap; `tools/romdiff.py` compares the log and the ranges.
- Relocations: every consumer of a rewritten `lui` high half is followed, every `lui` feeding an `addiu` is repointed
  (branch delay slots have twins), stale readers are searched, and no branch may land inside a hooked pair.
- Read-back: each table's built slots are decoded through dictionary and out-of-line references. The ids read back
  must be exactly `verify.inventory()`'s, taken from the script rows, so a skipped table fails.
- Files: last before packing, each patched file on disk must hold its audited buffer, every other file must be
  untouched and the file set unchanged.
- Leftover Japanese (`tools/leftover.py`): `jp_left.py` over text regions and program files. Exceptions, with their
  evidence, are in `docs/notes/japanese-kept.tsv`; it also fails if the scan would miss a known original string.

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
Two EXE hooks serve the glyphs: the lookup (`8001FDBC`) and the code check (`8001FE8C`). Narrow codes read the
build's glyphs; level-1 kanji (`889F`-`9872`), whose table now holds data, are drawn from the BIOS 16x15 font
(`Krom2RawAdd`) folded to 11x11. `tests/test_hook.py` assembles and runs them.

Dictionary codes only work in text drawn by the box engine: map messages and choices, bestiary descriptions, and the
groups marked `self` in `docs/boxes.tsv`. Never use them in a directly drawn field.

The dictionary (`tools/dictionary.py`) is rebuilt from the script at each build. A message still too long for its
operand goes out of line. A 3-byte operand has room for one code only, so such a message becomes its own dictionary
entry.

## Save summary (load, save and duel screens)

Every caller goes through `game.bin @ 0x8015138C` (title, `center.bin` three times, `evmenu10`): three records of two
sprites over a text texture at VRAM x `0x240`, in 4 px units. The original set each part at a fixed column, 24 px per
title. `draw_class_line` (`asm/hook.asm`) replaces it, with narrow strings the build makes from the script:

- The class row is free up to 32 units; the "LIFE POINT" label follows. A longer line puts the ability on a second
  screen line without the separator, drawn at texture row `0xD8` (`0xE4` for the duel screen's second fighter) and
  shown through the sprite's `v`. Rows from `0xCC` down were blank on the load and duel screens.
- A sprite of zero width draws a 256 px band, so unused sprites are moved off screen.
- The three load/save panels also measure the name (`name_fit`: over 120 px, the default name's one-byte letters are
  drawn narrow) and size the location sprite from the measured text (the original took 6 px a byte).

`tests/test_hook.py` runs both routines over every title and class and every legal name length.

## Free space

Both kanji glyph tables, `80063C10`-`800703B4`, in the EXE and therefore always resident. In order: the narrow and
tiny glyphs, the hook code, dictionary offsets and words, out-of-line table, scanner buffer, out-of-line strings
and overflow from the string pools. The build prints what is left.

## Narrow and tiny letters (`tools/narrow.py`)

A kanji code draws one 12x11 glyph. A narrow glyph holds two 5 px letters; a tiny one holds three 3 px letters on
each of two rows. They take codes the game never draws (leads `85`, `86`, `EB`-`EF`), so kanji keep theirs.
A pair of letters costs two bytes, one per letter.

## Pools

Strings reached by plain pointers are repacked in their pool; `lui`/`addiu` references, strings with no pointer and
heads of stride tables keep their place when they fit, else move to the EXE and are repointed (strings with no
pointer must fit: the build stops).
