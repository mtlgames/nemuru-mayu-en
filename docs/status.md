# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 2. Debug tool, not started. Phase 1 (research and recon) completed on 2026-12-29; all RE findings recorded
  and verified in `docs/re/`. No build yet.
- **Done:**
  - Phase 0 (setup): repo wired (hooks, `rom.sha1`, `tools/check.py`), PCSX-Redux qa-3, Japanese BIOS, mkpsxiso, armips,
    xdelta3 in `tools/`. `tools/doctor_check.py` and `emu.py --selfcheck` pass.
  - Phase 1 (research and recon):
    - Disc extracted (`dumpsxiso`); `FILELOC.DAT` master CD index (267 entries, 32 B each with BCD MSF + size) mapped
      and verified (`docs/re/disc-and-overlays.md`).
    - All 26 overlays (`0x04`–`0x1D`) mapped to exact PS1 RAM load slots (`0x80147390`, `0x80163058`, `0x801F3728`).
      Found leftover developer debug overlay `DAT097.BIN` (`mapdebug.bin`, ID `0x0C`).
    - Text engine verified (`docs/re/text.md`): Shift-JIS + native 1-byte half-width support (`0x8005B6FC` 12×12/8×12
      renderer, `0x80070BB4` 8×12 1-byte font — note `0x60`–`0x78` currently hold half-width dakuten hiragana, not
      lowercase `a`–`z`!). 50.4 KB Level-1 kanji font (`0x80063C10`–`0x800700F8`) is resident free space once translated.
    - All 34 dialogue control codes (`game.bin @ 0x8016070C`) disassembled with exact byte lengths, including signed
      relative jumps `0x16` (8 B) and `0x1E` (3 B).
    - All text containers and pointer formats mapped: `SLPS_025.97`, `game.bin`, `title.bin`, `prolog.bin`,
      `center.bin`, `dungeon.bin`, 12 `evmenu*.bin` overlays, `map.bin` (113 maps indexed by `dungeon.bin @ 0x801F2380`,
      inline VM opcodes `0x10`/`0x3A`), `enmfile.tbl` (700 × 24 B; byte 23 is a flag — never overwrite), `enmfile.bin`
      (630 entries indexed by `center.bin @ 0x546E8`), and `enmtbl.bin` + `enemy.bin` (504 battle enemy names at `+0x44`).
    - 16-bit halfword LZSS (`SLPS_025.97 @ 0x8005C274`) disassembled and roundtrip-verified (`docs/re/compression.md`).
    - Graphics-text survey complete (`docs/re/graphics.md`): almost all UI/menus/banners/main credits (`mcmfnt.bin`,
      `menugrp.bin`, `dnggrp.bin`, `actdrm.bin`, `dreamnad.bin`, `ending.str`, `title.bin` staff credits) are already
      English. Found 4 Japanese graphic assets: 2 prologue captions in `progrp.bin`, 22 contest-winner credit pages in
      `title.bin` (`0x3B91C`–`0x67463`), baked-in intro text in `openning.str` (`prorog.str` is its textless master!),
      and the `眠ル繭` title logo (kept Japanese per D5). Official character spellings found in credits: Izimu, Dakuro,
      Cirico, Kasoa, Mashiuru, You, In.
- **Next:** Phase 2: build the debug tool (`tools/debug/warp.lua`, `tools/debug/scenes.tsv`, string viewer, and
  `scene_states.py regen`) — check leftover `mapdebug.bin` (`DAT097.BIN`) and RAM scene/map/event state variables first.
- **Not checked:** keyboard input in the emulator's own window (needs a person at the screen; headless input works).
- **Open bugs:** none.
- **Waiting on the user:** nothing.
