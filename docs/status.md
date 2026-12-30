# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 8. QA in the emulator, not started. Phase 7 passed (`python -X utf8 tools/phase7_check.py`): the build has
  all the English text, graphics and movie frames (`docs/re/insertion.md`, `docs/re/graphics.md`).
- **Done:**
  - Phase 0 (setup): repo wired (hooks, `rom.sha1`, `tools/check.py`), PCSX-Redux qa-3, Japanese BIOS, mkpsxiso, armips,
    xdelta3 in `tools/`. `tools/doctor_check.py` and `emu.py --selfcheck` pass.
  - Phase 1 (research and recon): disc layout (`FILELOC.DAT`), all 26 overlays, text engine & 34 control codes, all
    text containers & pointer formats, LZ16 compression, and graphics-text survey verified in `docs/re/`.
  - Phase 2 (debug tool):
    - Mapped main loop, title/Sanctuary/dungeon dispatchers, leftover developer debug flag (`0x8007BDC8`), 106-map
      warp table (`dungeon.bin @ 0x801EDFA0`), VM opcodes (`0x10`/`0x13`/`0x23`/`0x38`/`0x6D`/`0x76`/`0x80`), and
      dialogue hooks (`game.bin @ 0x8015682C`, `0x80153C14`) in `docs/re/debug-and-state.md`.
    - Built `tools/debug/warp.lua` (with `GOD`, `NOENC`, `FAST`) and `tools/debug/scenes.tsv` covering 33 scenes across
      title/config/load/credits, prologue, Sanctuary hub + all 8 facilities + opened list entries (`center_item_equip`,
      `center_bestiary_list`, `center_bestiary_entry`, `center_bestiary_lore`), all 7 dungeon worlds/areas, in-dungeon
      camp menu, `evmenu` overlays (`02`/`11`/`15`), normal & boss battles (`battle.bin`), and `mapdebug` menu.
    - Mapped PS1 memory card save layout (`0x80128CF0`, `0x2C30` B, 86 chained-XOR 128 B frames @ `0x8003C68C`) in
      `tools/debug/save_layout.md`; built `tools/debug/save.py`, `tools/debug/make_saves.py`, and
      `tests/test_save_editor.py`; captured game-written `work/saves/base.mcd` and verified edited `stress_max.mcd` and
      `stress_mid.mcd` cold-boot loading into the Sanctuary via `--sav-cases`.
    - Built and verified `tools/debug/viewer.lua` string viewer: renders arbitrary batches (JP, protag `0x08`, multi-page
      `0x03 0x06`, 1-byte ASCII, color `0x10`) in the game's real dialogue box with per-page shots and `TEXT <id>` logs.
    - Verified `scene_states.py regen` exits 0 (`35/35 ok`: 33 states + proof shots in `work/states/`, 2 edited saves).
  - Phase 3 (identity build): `python -X utf8 tools/build.py --identity` passed. A fresh dumpsxiso/mkpsxiso v2.30
    rebuild matched all 744,523,248 bytes and the cue sheet names the rebuilt track. The check uses a temporary
    directory and preserves normal build outputs. All 7 tests passed, including `tests/test_identity.py`.
    The normal build produced `build/nemuru_en.bin` (SHA-1 `b6f8973e3e8cb5e9ce616044ea5f2bd7238ebef6`) and
    `build/nemuru_en.cue`. PCSX-Redux cold boot reached the main menu (`work/qa/smoke/final.png`).
  - Phase 4 (extract): `python -X utf8 tools/extract.py --check` passed against a fresh disc unpack.
    10,868 source rows (814,770 bytes) in 131 JSON banks, 12 blank/control-only data rows, two keyboards
    and EXE glyph maps. All 13 tests passed, including the slow disc checks. See `docs/re/extraction.md`
    for coverage, reference formats and exclusions. The map table has 110 records and 6,022 text fields.
    The 505 battle names include two records absent from the index.
  - Phase 5 (marker build): `python -X utf8 tools/marker.py --check` passed. 10,855 unique markers in
    23 files and 13 data rows including the newly identified conversion table. Cold smoke, 33/33 warps,
    all 26 window descriptors, all printable ASCII and six full pages verified. `boxes.py` reported zero
    problems for 42 groups. All 18 tests passed. See `docs/re/markers.md` for the image, token lookup,
    real scene vs viewer measurements, fixed-slot and branch handling, and limits of the check.
  - Phase 6 (translate): `python -X utf8 tools/phase6_check.py` passes. All 10,868 rows are in English or need none: 44 batches,
    each reviewed by codex, then 28 chapters read through until codex had read the final text of each and had nothing Critical or
    Important left (story pass 3 on, after the phase review failed; `tools/review.py story` compares each verdict with the text read). 1,640 lines were filled from another route by `tools/route_twins.py`.
    Speaker labels are held to the glossary by `tests/test_layout.py`, since `batches.py check` reads message bodies only.
    `docs/notes/review-rulings.tsv` holds the reason for each suggestion not taken, `docs/polish.md` the minor ones.
    Seven graphics groups drawn (`tools/gfx.py`, sources in `gfx/`, outputs in `gfx/out/`), the title logo kept (D5).
  - Phase 7 (insert, fit, check): `tools/build.py` puts in all text (`tools/insert.py`, `asm/hook.asm`), the name entry
    (`tools/keyboard.py`), the graphics (`tools/gfx_insert.py`) and the 211 movie frames (`tools/fmv_insert.py`), and stops on
    any write outside the declared ranges. 33/33 debug scenes pass on the built disc; long, dictionary and out-of-line
    messages checked in the string viewer; movie, plaque, credits list and name entry seen in game.
  - Phase 7 review findings (all five Important) fixed: kanji drawn from the BIOS font (D29), wrapping reserves the
    longest name (D30), build checks for writes, relocations, read-back and leftover Japanese
    (`docs/re/insertion.md`), run by `tools/check.py`. Seen in game: kanji tab, pick, confirm, dialogue, a loaded save.
  - Phase 7 second review (three Important) fixed: the save summary's title, name and place are whole
    (`docs/re/insertion.md` §Save summary; seen on the title LOAD and center DATA panels and the DUEL screen), and the
    build checks the files on disk and a per-table string inventory. Minor 2 fixed (tests unpack the disc if needed).
    Minor 1 (`boxes.py` on the final text in `tools/check.py`) is not done.
- **Next:** Phase 8 (QA in the emulator).
  Things phase 8 must look at, none seen on screen yet:
  1. A floor-select menu (script opcode 3A) in a real map: its options now use the engine codes (`docs/re/insertion.md`).
     The menu code draws through the same handlers as the dialogue box, but the string viewer can't show it (it stalls on a
     bare 3A on the original disc too).
  2. A bestiary description that continues out of line, and the voice clips on lines with "Linked One" or "Sealing King".
  3. `{wait:78}{clear}` in 26 item descriptions (page change without a button); the blank second row of `center_04E8C4` and
     `center_04E8D5`; leading ASCII spaces in picture frames and warnings (`layout.is_centred`); the title screen's own text
     box (`docs/boxes.tsv` row `title`, measured in the viewer only).
  4. The contest credits pages and the two prologue captions (read back from the build, not yet shot in game).
  - A text edit makes its story chapter stale: `batches.py chapters`, `qa_gate.py init work/qa/story/manifest.tsv work/qa/story/chapters --glob "*.txt"`,
    `tools/review.py chapter NAME ...` (skips chapters whose current text was read), fix or rule on the findings, repeat until
    `tools/review.py verdicts` exits 0. Never write a verdict by hand.
- **Not checked:** keyboard input in the emulator's own window (needs a person at the screen; headless input works).
- **Open bugs:**
  1. DUEL screen (CONNECT, needs a second card): the labels "Duel", "Quest Time", "Lv" and "win" come out garbled
     ("QuesTime", "wjn"), likely sprites cut for the full-width originals. The original disc shows them whole. Seen by
     calling the screen's builder `center.bin @ 0x801E7480` from a per-frame hook after warping to `center_data`,
     with two records poked at `0x8012AD60` (`+0` title, `+3` class) and `0x8012AD70`.
  - Not seen on screen: the `evmenu10` save panel (same code as the other two, hook bytes checked at build).
- **Waiting on the user:** nothing blocking. Kanji in the name entry now come from the console's BIOS font, shrunk; dense
  ones look rough (D29).
