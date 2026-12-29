# Compression and graphics container formats

All findings below are **verified** by disassembly of `SLPS_025.97`, byte-exact unpacking of 15+ archives, and a
passing decompression/recompression roundtrip test.

## 16-bit halfword LZSS (`SLPS_025.97 @ 0x8005C274`, **verified**)

Called by `0x8004BBD8` (LAY graphics uploader `0x8004BB78`) and `0x8005C944` (sprite/texture bank uploader
`0x8005C7C0`), plus direct calls from `center.bin` (4) and `dungeon.bin` (3). **No text is compressed** — LZ16 is
used exclusively for 2D graphics, UI sheets, minimaps, and portraits.

### Algorithm (`decompress_lz16(dst, src, dst_len)`)

- Rounds `dst_len` up to an even byte count: `dst_len = (dst_len + 1) & ~1`.
- Reads streams of **16-bit little-endian halfwords (`u16`)** in groups of 16 tokens:
  1. Read `flags = u16(src)`; `src += 2`.
  2. For `bit` from `15` down to `0` (`0x8000` down to `0x0001`):
     - Read `tok = u16(src)`; `src += 2`.
     - If `(flags & (1 << bit)) != 0`: **Literal** — write `tok` (`u16`) to `dst`, `dst += 2`.
     - Else: **Back-reference**:
       - `disp_words = tok & 0x03FF`
       - `count_words = ((tok >> 10) & 0x003F) + 2` (copies `2..65` halfwords = `4..130` bytes)
       - `back_bytes = 0x800 - (disp_words << 1)` (distance `2..2048` bytes behind current `dst`)
       - Copy `count_words` halfwords sequentially from `dst - back_bytes` to `dst` (supports overlapping RLE copies).
     - Stop immediately if `dst == dst_end`.
- **Implementation detail:** The MIPS assembly loads all 16 token halfwords at once (`2($a1)..0x20($a1)`) and advances
  `$a1 += 0x22` after all 16 bits, so the final group in a stream may be read up to 34 bytes past its start (though
  the stream terminates at the exact consumed token byte offset in sequential archives — verified byte-exact on all
  27 chunks of `mcmfnt.bin`, `progrp.bin`, `menugrp.bin`, `dlselgrp.bin`, `congrp.bin`, `mcm.bin`, `drtime.bin`,
  `dreamnad.bin`, `itemmode.bin`, `mcmsoul.bin`, `actdrm.bin`, `dnggrp.bin`, `dngspfc.bin`, `entgrp.bin`, `btlgrp.bin`,
  `mcmcoc.bin`, `cocimg_s.bin`, `mcmup.bin`, `mcmmlast.bin`, and 30 credit pages of `title.bin`).

### Roundtrip verification

- Tested on `mcmfnt.bin[0]` (`NEW LOAD CONFIG CREDIT`, `160×24` 4bpp = `1,920` raw bytes):
  - Decompressed `524` compressed bytes (`+4` byte header = `528` = `0x0210`, matching `game.bin @ 0x80149E28` to the byte).
  - Greedy LZ16 recompressor produced `544` bytes; re-decompressing matched all `1,920` pixels byte-for-byte.

## Graphics container layout (**verified**)

Sequential graphics archives (`progrp.bin`, `menugrp.bin`, `dnggrp.bin`, `congrp.bin`, `dlselgrp.bin`, `btlgrp.bin`,
etc.) pack alternating CLUT and LZ16-compressed image records:

- **CLUT record (uncompressed):** `u16 width` (`16` for 4bpp or `256` for 8bpp), `u16 height` (`1..N` palettes),
  followed by `width * height * 2` bytes of raw PS1 15-bit BGR555 colors.
- **Image record (LZ16-compressed):** `u16 width_hw` (VRAM 16-bit halfwords: pixel width = `width_hw * 4` for 4bpp,
  `width_hw * 2` for 8bpp), `u16 height`, followed by `decompress_lz16(..., width_hw * height * 2)` bytes.
- Optional `0x0000` 2-byte alignment padding between records (seen in `congrp.bin @ 0x7B1E`).
- `mcmfnt.bin` (`DAT025.BIN`) has no CLUTs — only 27 back-to-back 4bpp LZ16 image records indexed by 16-byte entries
  in `game.bin @ 0x80149E28` (`u16 offset, u16 size, ...`).
- `itemgrp.bin` (`DAT030.BIN`) and `cocimg_l.bin` (`DAT033.BIN`) prepend a `u32` index table before the CLUT+LZ16 records.
