# Script extraction

Run `python -X utf8 tools/extract.py --check` from the repository root. It checks the dump SHA-1,
unpacks into a temporary directory, decodes the original strings and encodes each back to its exact
source bytes, including the NUL. It compares every source field with the committed JSON and checks
the keyboard tables. It leaves translations, notes and review state alone. Without `--check` the
command writes an initial dump and refuses to overwrite existing files. `--lang` defaults to `en`.

## Inventory

| Source | Rows | Bytes with terminators |
|---|---:|---:|
| EXE | 729 | 9,929 |
| game, title, prolog | 199 | 9,952 |
| center | 1,113 | 117,588 |
| dungeon, battle | 83 | 2,384 |
| 12 evmenu overlays | 257 | 21,905 |
| Map VM messages and choices | 6,022 | 581,198 |
| Master names | 700 | 8,998 |
| Bestiary | 1,260 | 55,039 |
| Battle names | 505 | 7,777 |
| **Total** | **10,868** | **814,770** |

The 131 JSON files in `script/` are arrays in source order (index order for enemy records).
Each ID has a bank and a hexadecimal file offset. Repeated lines retain separate IDs.
`offset`, `size` and `max` are decimal bytes. Size counts the terminator. Max excludes it
and gives the original payload budget or the usable capacity of a fixed name field.
It does not predict how much will fit on screen. `box` is preliminary. Use `tools/windows.py`
for the display groups. The target field starts blank. Keep the 13 `data` rows intact, including
12 control-only and blank fields and the 128-entry ASCII conversion table at EXE+6C288.

`tools/tbl.py` is the skill's vendored table codec. `tbl/jp.tbl` supplies the game controls.
The extractor adds CP932 glyphs, preserving spaces and full-width punctuation. Control arguments
are hex bytes in disc order. `{br}` is 05, `{press}{clear}` is 03 06. A zero argument is
part of the control. The final `{end}` is implicit. Unknown bytes roundtrip as `[XX]`.

## Executables and keyboards

`tools/text_ranges.py` lists half-open pools by file. Only zero padding can separate messages in
a pool. The gate checks the EXE floor, item, spell, spirit, skill and element pointer tables
independently and scans the EXE and all 26 overlays for uncovered runs of three or more
double-byte characters ending in NUL, optionally after a prompt. The exceptions in
`check_runs` are image data, code and a truncated copy of the LP description at center+1F669
(the same fragment occurs at +45669). File names, save IDs, pointer arrays and executable
instructions stay outside the pools.

`ptr` lists candidate references within the same binary. Integers are little-endian address
literals, including unaligned fields. Pairs are offsets of LUI and ADDIU/ORI instructions.
Validate references before patching instructions. A high half may serve multiple users.
30 rows have no such local match. Keep these in place until the caller is known. Offsets in
`jumps` are relative to the start of the message. In `center_02A356`, five 16 commands
skip individual stat upgrades. Recalculate each signed displacement from its opcode after edits.

`tbl/keyboard.json` records layout data outside translation batches. Prolog+30E98 and
center+58790 each contain 48 groups, each with a page-count byte and 100 bytes per page
(50 two-byte cells). The gate checks both copies and compares the glyphs. The EXE includes
a glyph/icon conversion table at +62210 and little-endian punctuation words at +699D4.
The bytes following the latter at +69A16 are outside the contiguous punctuation table.
Preserve page and cell counts when changing the keyboard.

## Events

The 110 map records start at dungeon+8F328. For each event chunk check its end against
the next chunk, next map or archive end. The bytes following map 109 are a different table.
Map 98 has no Japanese text runs. The other 109 maps each have a script file.

| Opcode | Length field | Fields |
|---|---|---:|
| 10 | u8 | 5,543 |
| 3B | u8 | 41 |
| 42 | u16 LE | 212 |
| 3A | u8 per option | 226 |

`command` points at the VM opcode. The length immediately before `offset` excludes the NUL
and occupies `length_width` bytes. A 3A menu has two matching count bytes, then four layout
and selection bytes, length, text and NUL per option. Preserve control-only instructions,
including 10 02 10 nn 00 color changes. Do not treat lengths inside a message as opcodes.
The gate validates whole operands and scans the complete archive for leftover double-byte
runs of three or more characters. The exception at +531718 is a sequence of 4Cxx offsets.

## Enemy copies

Join all three banks by `enemy`. Every physical copy agrees with its master name.
Keep byte 23 of each 24-byte master record untouched. Names there allow 22 bytes plus NUL.
The other two archives have 24-byte slots including NUL. Bestiary descriptions start at
+0x37 and leave two or three zero bytes after the terminator before the CLUT.
The battle index ends with ID FFFF. A separate header sweep found two unindexed name slots
at +0xCFEDC (ID 0) and +0x17F1E64 (ID 54), both marked `indexed: false`.

## Limits of the check

This verifies the source inventory on the supported dump. The event scanner recognizes
text operands and checks gaps without interpreting arbitrary VM control flow. The gate
cannot establish reachability, find every code-built label, detect text drawn as graphics,
or measure box widths. Check the marker build in the emulator and use the separate
[graphics survey](graphics.md) for image text.
