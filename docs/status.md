# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 9. Release done (`python -X utf8 tools/release.py --version 1.0 --force`): release candidate playtested
  across every chapter, all gates green, and `release/Nemuru_Mayu_EN_v1.0.zip` built, re-applied, and audited.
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
  - Phase 8 (QA in the emulator): `python -X utf8 tools/phase8_check.py` passes. `tools/tour.py` plays the built disc from
    cold boots: 69 scenes (also on the original disc, for pairs), all messages and choices of 109 maps, and every other string in
    the game's own windows; 10,833 of 10,855 strings were shown, the other 22 are symbols or English of the original
    (`docs/text_unshown.tsv`). codex read every contact sheet (`tools/visual_review.py`, brief `docs/visual-qa-brief.md`).
    Fixed on the way: cut goal, weapon-type and effect labels in the Sanctuary, the DUEL screen's labels, the crawl's
    centring, labyrinth notices, the doll's name, tiny labels off centre, "IPTotal", one-word last lines (the wrapper now
    tries every break), a save title that overlapped the hero's name (D32-D34). Word cues in dialogue ("Linked One", "Sealing
    King") reach the game's voice table, logged in the emulator. Of the 495 sheets, one verdict is the controller's own
    (`work/qa/verdicts/controller_1.tsv`, a misread "White B1"). The two prologue captions are redrawn but nothing in the
    game refers to them, so they were not seen.
  - Phase 9 (release): `python -X utf8 tools/release.py --version 1.0 --force` passes.
    - Release candidate `build/nemuru_en.bin` (744,523,248 B, CRC32 `F8D2F117`, SHA-1
      `7bb7e62baada5c527b7624adea2b2e7116cf9c90`) verified through `tools/build.py`, `tools/check.py` (94 passed,
      `batches.py lint` 0 problems, `gfx.py check` ok, `tools/boxes_check.py` 0 problems, `build.py --audit` ok), cold
      smoke (`work/qa/release-smoke`), `tools/leftover.py` (no Japanese left), `qa_gate.py check` (495 visual sheets +
      28 story chapters, `qa_gate.py scope` = 0 scenes to re-tour), `textcover.py` (10,833/10,855 shown, 22 waived),
      `tools/debug_off.py` (debug flag 0, warp stage 0, no debug code in `asm/hook.asm`), and `docs/polish.md` +
      `docs/bugs.md` all ticked.
    - Eight agent playtester sessions (~395 `play.py` steps across `ch1_opening` Parts 1–2, `ch2_sanctuary`, `ch3_red`,
      `ch4_white`, `ch5_blue`, `ch6_black`, `ch7_tower`, `ch8_paradise`) played every chapter, hub facility, labyrinth,
      and battle type on the release candidate; all 5 filed items in `docs/bugs.md` were verified against the original
      script and `docs/decisions.md` (D27, D30, D31) with 0 blockers or translation bugs found.
    - Four native 320x240 page screenshots committed in `docs/screenshots/` (`01-title.png`, `02-dialogue.png`,
      `03-play.png`, `04-menu.png`); `README.md` and `docs/release/README.md` filled with base/patched hashes,
      translation status, cold-boot note, emulator tested, and known issues.
    - Patch built and verified: `release/Nemuru_Mayu_EN_v1.0.xdelta` (5,010,343 B, SHA-1
      `8aba9141cd83b71c69cad64043d9cee0cb878f0b`; re-applied to clean original byte-for-byte; `patchaudit.py` ok, 5.0 MB
      carried, no original data) packaged into `release/Nemuru_Mayu_EN_v1.0.zip` (`Nemuru_Mayu_EN_v1.0.xdelta` +
      `README.md`).
- **Next:** v1.0 is published (D35): https://github.com/mtlgames/nemuru-mayu-en/releases/tag/v1.0. Fix player reports
  (`gh issue list --label bug`); a new release needs the owner's word.
  - A text edit makes its story chapter stale: `batches.py chapters`, `qa_gate.py init work/qa/story/manifest.tsv work/qa/story/chapters --glob "*.txt"`,
    `tools/review.py chapter NAME ...` (skips chapters whose current text was read), fix or rule on the findings, repeat until
    `tools/review.py verdicts` exits 0. Never write a verdict by hand.
  - Any change to the build: `tools/tour.py scenes`, `maps`, `texts`, `sheets` (blocks whose input did not change are skipped),
    then `tools/visual_review.py`, then `tools/phase8_check.py`, then `tools/release.py --version X.Y`.
- **Not checked:** keyboard input in the emulator's own window (needs a person at the screen; headless input works). The voice
  clips by ear.
- **Open bugs:** none known in the build. The same on the original disc, so left alone: maps 45, 51, 52, 53 and 56 crash after
  a debug warp (not in normal play as far as known), the field shows through the camp STATUS screen after a warp, and the
  arrow of a long spell list runs past its frame on SET MAGIC.
- **Waiting on the user:** nothing blocking. Three non-blocking design choices to confirm: all four saves are called "Mayu",
  without their number, in the console's own card manager, since only 8 bytes are free there (D32); kanji typed in the name
  entry come from the console's BIOS font, where dense ones look rough (D29); and erasing the 1-byte default name
  ("Cursed One") in the 2-byte Name Entry editor deletes two characters per Cross press until cleared (D27, D30).
