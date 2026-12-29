# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 7. Insert, fit, check, in progress. The normal build now has all the English text (see
  `docs/re/insertion.md`); the 33 debug scenes pass on it. Left: graphics re-import, name entry keyboards,
  `docs/polish.md`, then story pass for edited chapters and the phase check.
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
- **Next:** Phase 7. `layout.compose(row)` gives the exact string to encode for a row. Nothing of the English has been on screen yet.
  1. Fonts: 6 px letters, two to a 12 px glyph of an unused kanji, for rows where `layout.is_narrow()` is true (D12); tiny two-row
     letters for the 24 px cells (`layout.MICRO`). Lowercase and full punctuation in the name entry keyboards.
  2. Insertion: map messages over 255 bytes need opcode 0x42 with a u16 length (`docs/re/extraction.md`); relocate what outgrows its
     slot; speaker labels come from `tbl/speakers.tsv` and `tbl/speaker_fixes.tsv`.
  3. Graphics: offsets, headers and palettes for all seven groups are in `docs/re/graphics.md`. The build composes the 211 movie frames with
     `tools/fmv_text.py` from the player's disc and re-encodes only those.
  4. Test on screen first, because the original never does it: `{wait:78}{clear}` in 26 item descriptions (page change without a button);
     the blank second row of `center_04E8C4` and `center_04E8D5`; leading ASCII spaces in picture frames and warnings
     (`layout.is_centred`); the title screen's own text box (`docs/boxes.tsv` row `title`, measured in the viewer only).
  5. Tick `docs/polish.md`. Its open lines are the phase 6 review's Minor findings (in-game pilot first, voice cue words, one-bit
     lettering) and the wording notes of story pass 3; apply the wording in one go, since each edit makes a chapter stale.
  6. A text edit makes its story chapter stale: `batches.py chapters`, `qa_gate.py init work/qa/story/manifest.tsv work/qa/story/chapters --glob "*.txt"`,
     `tools/review.py chapter NAME ...` (skips chapters whose current text was read), fix or rule on the findings, repeat until
     `tools/review.py verdicts` exits 0. Never write a verdict by hand.
- **Not checked:** keyboard input in the emulator's own window (needs a person at the screen; headless input works).
- **Open bugs:** none.
- **Waiting on the user:** nothing.
