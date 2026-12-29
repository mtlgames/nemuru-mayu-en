# Reverse-engineering notes

One file per subsystem (disc/overlays, text engine/pointers, compression, graphics survey). Every finding is marked
with how far it is proven:

- **verified** — proven by disassembly, decoded known strings, byte-exact unpack/offset math, or roundtrip test.
- **guess** — inferred from patterns; promote to verified before code depends on it.

Addresses are for the Redump Japan disc dump (`SLPS_025.97`, SHA-1 in `rom.sha1`).

## Prior work

Web searches across Romhacking.net, GitHub, and general PS1 translation forums (2026-12-29) found **no** public
open-source translation patch, disassembly, or file-format documentation for *Nemuru Mayu* (`SLPS-02597` / 眠ル繭).
All format documentation below is fresh reverse engineering from the disc image.

## Index

| File | Covers | State |
|---|---|---|
| [disc-and-overlays.md](disc-and-overlays.md) | ISO layout, `FILELOC.DAT` index, PS-X EXE header, RAM map, all 26 overlays (`0x04`–`0x1D`), free-space candidates, leftover `mapdebug.bin` | verified |
| [text.md](text.md) | Shift-JIS + native 1-byte half-width support, all 5 embedded fonts and 4 VRAM renderers, all 34 dialogue control codes (`game.bin`), all text containers and pointer formats (`SLPS_025.97`, overlays, `map.bin`, `enmfile.tbl`, `enmfile.bin`, `enmtbl.bin`/`enemy.bin`) | verified |
| [extraction.md](extraction.md) | Phase 4 source format, counts, byte coverage, exclusions and insertion hazards | verified |
| [markers.md](markers.md) | Marker image, Latin font, screen limits, window probes and remaining coverage | verified in the scenes and viewer described there |
| [insertion.md](insertion.md) | How the English is written: dialogue engine codes, dictionary, narrow glyphs, free space, pools | verified in the 33 debug scenes |
| [compression.md](compression.md) | 16-bit halfword LZSS (`0x8005C274`) decompression & recompression, CLUT + LZ16 image container streams | verified |
| [graphics.md](graphics.md) | Static sweep of all 20 graphics archives, embedded overlay graphics, and all 133 STR FMVs; official English character spellings from credits | verified |
| [debug-and-state.md](debug-and-state.md) | Game flow & overlay dispatchers, `DBG_FLAG` (`0x8007BDC8`), dungeon VM opcodes & warp table (`0x801EDFA0`), dialogue viewer hooks, save-state RAM map | verified |
