# Disc layout, `FILELOC.DAT`, overlays, and RAM map

All addresses and sizes are **verified** from `dumpsxiso` v2.30 extraction of `rom/Nemuru Mayu (Japan).cue` and
MIPS disassembly of `SLPS_025.97` and overlays.

## ISO structure

- Single MODE2/2352 data track, 316,549 sectors (`744,523,248` bytes), 270 files across 9 directories.
- Root files:
  - `SYSTEM.CNF` (`BOOT = cdrom:\SLPS_025.97;1`, `TCB 4`, `EVENT 10`, `STACK = 801FFF00`)
  - `SLPS_025.97` (444,416 bytes = `0x6C800`)
  - `FILELOC.DAT` (16,384 bytes = `0x4000`, 512 × 32-byte slots; 267 populated)
- Subdirectories `SUB000/`–`SUB008/`: hold `DAT000.BIN`–`DAT133.BIN` (134 data/overlay/VAB files) and
  `DAT134.STR`–`DAT266.STR` (133 Mode 2 XA/MDEC `.STR` movies).

## `FILELOC.DAT` master CD index (**verified**)

Read at startup by `SLPS_025.97 @ 0x8002648C` (reads `0x2800` bytes = 5 sectors = 320 entries into RAM
`0x8012B920`). Every runtime CD read looks up the logical filename via `0x800269CC`, reads its BCD MSF and byte
size from `FILELOC.DAT`, and seeks directly by sector (`0x80026724(name, offset, size, dst_ram)`).

Record layout (32 bytes each, indices `0..266` match `DAT000..DAT266` 1-to-1):

| Offset | Size | Meaning |
|---|---|---|
| `0x00` | 24 | Null-padded ASCII logical filename (e.g. `game.bin`, `map.bin`, `openning.str`) |
| `0x18` | 3 | `CdlLOC` BCD MSF `(min, sec, frame)` of the file on disc (verified at `0x80026568`) |
| `0x1B` | 1 | `0x00` |
| `0x1C` | 4 | Little-endian `u32` byte size of the file (exact match to every `DATxxx` size on disc) |

> **Build requirement:** Whenever any rebuilt file changes size or LBA on disc, `FILELOC.DAT` MUST be regenerated
> from the rebuilt ISO's actual LBAs (converted to BCD MSF with the 2-second / 150-sector lead-in) and sizes.
> Because `0x8002648C` only reads `0x2800` bytes (320 entries), all 267 entries fit comfortably in the first 5 sectors.

## `SLPS_025.97` PS-X EXE header (**verified**)

- Header size: `0x800` bytes; file offset `0` corresponds to RAM `0x8000F800` (for `armips .open`).
- Text/code+data load address: `t_addr = 0x80010000`, `t_size = 0x6C000` (RAM `0x80010000..0x8007C000`).
- Entry point: `pc0 = 0x80027110`; initial stack `s_addr = 0x801FFFF0`.
- Main loop (`0x8001CC10`): loads `opening.bin` -> calls `0x80147394`, loads `game.bin` -> calls `0x8001CC94`
  (which loads `title.bin` and runs the title menu) -> calls `0x8014D950` (main game) -> loads `ending.bin`.

## RAM map and overlays (**verified**)

Overlay slot base addresses sit in `SLPS_025.97` at `0x8001005C..0x80010078`:
- `*(0x8001005C) = 0x80147390` — **Slot 1** (`opening.bin`, `game.bin`, `ending.bin`)
- `*(0x80010060) = 0x80163058` — **Slot 2** (`title.bin`, `prolog.bin`, `center.bin`, `dungeon.bin`)
- `*(0x80010064) = 0x801F3728` — **Slot 3** (`battle.bin`, `mapdebug.bin`, `evmenu00.bin`–`evmenu16.bin`)

Every overlay file starts with a 4-byte little-endian `u32` module ID (`0x04`–`0x1D`) that is loaded **at** the
slot base address (verified: `game.bin` file offset `0` = `0x80147390`, `dungeon.bin` file offset `0` = `0x80163058`,
`battle.bin` and `mapdebug.bin` file offset `0` = `0x801F3728`, so file offset `0x04` lands at `base + 4`).

| Region / Slot | ID | Disc file | Logical name | RAM range | Size (bytes) | Growth room before next slot |
|---|---|---|---|---|---|---|
| Main EXE | — | `SLPS_025.97` | `SLPS_025.97` | `80010000`–`8007C000` | 442,368 (`0x6C000`) | Fixed (`BSS` follows) |
| EXE BSS / globals | — | — | — | `8007C000`–`80147390` | 832,400 (`0xCB390`) | `FILELOC.DAT` @ `8012B920` |
| Slot 1 | `0x04` | `DAT003.BIN` | `game.bin` | `80147390`–`80163054` | 113,860 (`0x1BCC4`) | **4 bytes** (do NOT grow!) |
| Slot 1 | `0x05` | `DAT002.BIN` | `opening.bin` | `80147390`–`8014739C` | 12 (`0x0000C`) | Stub (`jr $ra; nop`) |
| Slot 1 | `0x06` | `DAT008.BIN` | `ending.bin` | `80147390`–`8014739C` | 12 (`0x0000C`) | Stub (`jr $ra; nop`) |
| Slot 2 | `0x07` | `DAT004.BIN` | `title.bin` | `80163058`–`801D2A98` | 457,280 (`0x6FA40`) | ~134 KB before Slot 3 (check BSS) |
| Slot 2 | `0x08` | `DAT009.BIN` | `prolog.bin` | `80163058`–`801A311C` | 262,340 (`0x400C4`) | ~329 KB before Slot 3 (check BSS) |
| Slot 2 | `0x09` | `DAT015.BIN` | `center.bin` | `80163058`–`801EDA44` | 567,788 (`0x8A9EC`) | ~23.8 KB before Slot 3 (check BSS) |
| Slot 2 | `0x0A` | `DAT044.BIN` | `dungeon.bin` | `80163058`–`801F3728` | 591,568 (`0x906D0`) | **0 bytes** (exact fit to Slot 3; do NOT grow!) |
| Slot 3 | `0x0B` | `DAT123.BIN` | `battle.bin` | `801F3728`–`801FE324` | 44,028 (`0x0ABFC`) | ~7 KB before stack |
| Slot 3 | `0x0C` | `DAT097.BIN` | `mapdebug.bin` | `801F3728`–`801F8DEC` | 22,212 (`0x056C4`) | **Leftover debug overlay!** (Phase 2) |
| Slot 3 | `0x0D`–`0x1D` | `DAT098`–`114.BIN` | `evmenu00`–`16.bin` | `801F3728`–max `801F8681` | 476–20,313 | ~23–43 KB before `battle.bin` end (check BSS) |

> **Phase 2 tip:** `DAT097.BIN` (`mapdebug.bin`, ID `0x0C`) is a leftover developer map debug overlay still present on
> the disc (`" data no=   "` at `+4`). Investigate how it is invoked or leverage it alongside Lua warp hooks in Phase 2.

## Free-space candidates (**verified** addresses; verify zero external xrefs before writing)

1. **Unused 12×12 Level-1 Kanji font in `SLPS_025.97` (`0x80063C10`–`0x800700F8`, 50,408 bytes):**
   Resident in RAM at all times! Once Japanese kanji are translated to English, this 50 KB block is only ever read by
   `0x8001FDBC` (12×12 SJIS glyph lookup) for Shift-JIS codes `0x889F`–`0x9872`. Ideal for English VWF/font code,
   custom glyph tables, and relocated EXE/tight-overlay strings (`game.bin`, `dungeon.bin`).
2. **Unused 12×12 Level-2/custom kanji table (`0x800700F8`–`0x800703B4`, 700 bytes)** and **half-width SJIS lookup
   table (`0x80071A10`–`0x80071C9A`, 650 bytes)** in `SLPS_025.97`.
3. **Zero runs in `SLPS_025.97`** (candidates only — check xrefs/BSS before using):
   - `0x80072435`–`0x800734A0` (4,203 bytes)
   - `0x8007A3EC`–`0x8007A7F0` (1,028 bytes)
   - `0x8007BDA4`–`0x8007C000` (604 bytes, EXE tail padding)
4. **In `map.bin` and `enmfile.bin`**: both are external data archives indexed by offset/size tables (`dungeon.bin @
   0x801F2380` and `center.bin @ 0x801B7740`), so repacked records can grow freely as long as their directory tables
   and `FILELOC.DAT` are updated.

## Major non-overlay data/audio/video files

- **VAB soundbanks (`pBAV`):** 83 `.BIN` files (`jochu.bin`, `minise.bin`, `voice_*.bin`, `temple_*.bin`, etc.). No text.
- **3D/Model/Map data:** `map.rtr` (`DAT131.BIN`, 66.6 MB), `object.bin` (`DAT132.BIN`, 25.7 MB), `tenbo.lim`
  (`DAT116.BIN`, 88.9 KB), `tenbo.bin` (`DAT117.BIN`, 55.8 KB). No Shift-JIS text (verified by 3+kana scan).
- **Enemy data (contains text!):** `enmfile.tbl` (`DAT038.BIN`, 16.8 KB), `enmfile.bin` (`DAT039.BIN`, 6.6 MB),
  `enmtbl.bin` (`DAT124.BIN`, 10.1 KB) + `enemy.bin` (`DAT133.BIN`, 205.6 MB). See [text.md](text.md).
- **Map & event archive (contains text!):** `map.bin` (`DAT118.BIN`, 6.6 MB). See [text.md](text.md).
- **Graphics archives:** 20 `.BIN` files (`mcmfnt.bin`, `progrp.bin`, `dlselgrp.bin`, `congrp.bin`, `menugrp.bin`,
  etc.). See [compression.md](compression.md) and [graphics.md](graphics.md).
- **STR movies:** 133 `.STR` files (`DAT134.STR`–`DAT266.STR`, 327.9 MB total): 12 named story/cutscene FMVs and
  121 short dungeon transition/animation clips. See [graphics.md](graphics.md).
