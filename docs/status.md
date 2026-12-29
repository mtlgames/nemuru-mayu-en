# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 4. Text extraction, not started. Phase 3 completed on 2026-12-29. The build still contains the original Japanese.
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
- **Next:** Phase 4. Extract the documented text ranges into `script/`, prove full coverage and test that
  decoding and re-encoding reproduces the original bytes. `tools/build.py` exposes `unpack(folder)` for a fresh
  `tree/` and `layout.xml` in an existing empty folder.
- **Not checked:** keyboard input in the emulator's own window (needs a person at the screen; headless input works).
- **Open bugs:** none.
- **Waiting on the user:** nothing.
