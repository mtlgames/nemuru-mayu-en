# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 1. Research and recon, not started. Phase 0 (setup) passed on 2026-12-29 (`tools/doctor_check.py`).
  No build yet.
- **Done:** repo wired (hooks, `rom.sha1`, `tools/check.py`), PCSX-Redux qa-3, Japanese BIOS, mkpsxiso, armips and
  xdelta3 in `tools/`. `emu.py --selfcheck` passes on the original disc (boot, input, Lua). `tools/routes/boot.txt`
  reaches the main menu in about 1,700 frames.
- **Seen so far:** the main menu is a zodiac ring with NEW, CONFIG, LOAD and CREDIT already in English. The intro movie
  has Japanese text drawn into the video (first line reads 魔書・眠ル繭の世界が...), so the graphics survey needs a row
  for movie text. Look at it with `emu.py ... --frames 6000 --shot-every 300 --sheet` and no input.
- **Next:** phase 1: extract the disc with `dumpsxiso`, look for earlier patches, record encoding, pointers, text ranges,
  free space and the graphics-text survey in `docs/re/`.
- **Not checked:** keyboard input in the emulator's own window. It needs a person at the screen; headless input works.
- **Open bugs:** none.
- **Waiting on the user:** nothing.
