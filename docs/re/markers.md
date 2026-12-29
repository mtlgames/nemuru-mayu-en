# Marker disc and width checks

Run `python -X utf8 tools/marker.py --check`. This needs Pillow for pixel checks, the skill
and the same disc tools as the regular build. Without `--check` the command only builds and
verifies the diagnostic image. All results below live under `work/qa/marker/`. The command
leaves `build/`, the translation fields and the original savestates alone.

## Insertion

The command verifies the source dump and all extracted fields, inserts markers in a temporary
tree and unpacks the rebuilt disc again to compare all 23 affected files byte for byte.
Look up a screen token in `index.json` for the script ID, display group, encoded payload and
line previews. For example, `[8A5]` is `center_02A356`. The shortest slots have bare base-36
codes. Four one-cell separators use their glyph as the key. The stat strips contain the
two-digit token followed by a column number, so 000 through 008 are the nine bestiary headings.
Treat the index as specific to this build.

* There are 10,855 marked rows and 13 data rows. The EXE+6C288 string is actually a table.
  At 8005BDB4 the code loads its address and uses twice the input byte as the index.
* The 30 entries with no local pointer match stay at the original offsets. Their bytes
  are verified on disc. None are silently dropped on the strength of a pointer scan.
  This does not prove all 30 have live callers.
* Preserve fixed slots and encode the control arguments including embedded zeroes. The
  marker builder fills unused VM operand bytes with dialogue NOP 1A. The five conditional
  jumps keep both ends at their original offsets, including the last jump to the trailing
  space, now a NOP. Recompute offsets if the translation moves any instruction.
* Strip FE/FF mode changes around text converted to ASCII. Keeping FE before an ASCII
  bracket rendered a heart on the save screen. Do not strip the delimiters themselves.

## Font and layouts

Keep the native 8 px single-byte advance. Install `latin.install` on the EXE bytearray for
the English build. Use plain ASCII in this path. Existing SJIS cells advance 12 px.
This avoids moving code or the VRAM buffers. Try widening or scrolling lists before
shortening names. The font test reads back screen pixels for ASCII 20–7E, doubled spaces,
and six consecutive 28×4 pages with a wide final glyph and descenders. The last letter
ends before the prompt arrow. The name test uses the real hero, spirit, item and magic
substitutions. These viewer tests inject long text into a 2 KiB scratch buffer. They do
not increase the capacity of a disc slot, the VM arena or a save record.

The 26 pointers at game.bin+4DC8 give the window descriptors. At 801526F4 the game copies
the width and height bytes at +1E and +1F to box+16 and +17. The stride is 920 bytes.
The width is in 12 px units. For the normal 19×4 box, x46 through x269 hold 28 letters.
The 29th letter starts a new line. Pre-wrap at words. The 17×3 bestiary uses 25 letters,
the 16×3 panel uses 24, and the 8×4 side panels use 12. Column offsets in map choices
are full cells. The 4, 7 and 9 splits have different left and right capacities.

## Evidence and limits

* `tour/` holds 33 cold-boot scene proofs and logs. `center_data/` and `center_parameter/`
  continue past the hub to the save summary and stat grid. `choice/` and `columns/`
  exercise VM opcode 3A with full-width rulers. `viewer/` holds the alphabet and page tests.
* `layout/<offset>/window_ink.png` tests each descriptor to its edges. The other ink shots
  inject a representative group ID and filler through that window. The viewer brings
  the layer forward and centers off-axis panels to avoid the dungeon HUD. The bare 56E4
  texture borrows the same-size 528C frame for display. These changes are debug-only.
  The pixel test accounts for the two corner highlights on 8×4 panels.
* `tools/windows.py` maps the source inventory to [42 budgets](../boxes.tsv). Use it
  when preparing translation batches. The first number of the note is the row count.
  The project checks `px` fields using the actual 8 px English advance. The skill's
  generic 2:1 Japanese-to-ASCII ratio cannot measure this 12:8 renderer. `self` marks
  automatic wrapping. `text.tsv` uses W to reserve space for dynamic insertions.
  Number, hero and register reservations are stress values. Check actual save names
  and context-specific substitutions again on the translated disc.
* Treat paths containing `layout/` as viewer evidence. They establish what fits in
  those windows. They cannot establish every caller's choice of window or prove the
  BIOS card manager, all labels assembled in code, every scroll path or every
  possible combination of names. Recheck those on the final routes. The width gate
  covers extracted text, and excludes [graphics and movies](graphics.md).
