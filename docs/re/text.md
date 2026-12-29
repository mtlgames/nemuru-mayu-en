# Text engine, fonts, control codes, and pointer formats

All findings below are **verified** by MIPS disassembly of `SLPS_025.97`, `game.bin`, `center.bin`, `dungeon.bin`,
and byte-level inspection of the disc files.

## Text encoding and orientation

- **Orientation:** Horizontal left-to-right.
- **Encoding:** Standard Shift-JIS (`cp932`) for Japanese + **built-in 1-byte half-width mode** for `0x20`–`0x80`
  and `0xA0`–`0xDF`, plus 41 custom Level-2 kanji (`0x80071C48`) and `0xFDxx` custom icon codes.
- **Byte classification (`SLPS_025.97 @ 0x8001E504`):**
  - Single-byte (`returns 1`): `b < 0x81`, `0xA0 <= b <= 0xDF`, or `b >= 0xFD`.
  - Two-byte Shift-JIS lead (`returns 0`): `0x81 <= b <= 0x9F` or `0xE0 <= b <= 0xFC`.
- **Two-byte Shift-JIS validity (`SLPS_025.97 @ 0x8001FE8C`):** `0x8140 <= word <= 0x9872` (Level 1), plus
  `0x8001FE9C` for `0xFDxx` and the 41 custom Level-2 kanji at `0x80071C48` (`孵罠詛煌蜥蜴穰憬儚甦咎彷徨冑拮嗅贄眩戌蝙蝠咆哮呟蛛蠍霸璧舐憑屹騙翔綺烙饉愕檻拗贅橙`).

## Embedded fonts and VRAM string renderers (`SLPS_025.97`, **verified**)

Every string is rasterized into a 4bpp RAM buffer with a 1 px drop shadow and uploaded to VRAM via `LoadImage`
(`0x80037748`):

| Function | Cell size | Font source | Width unit (VRAM halfwords) | Callers |
|---|---|---|---|---|
| `0x8001EED8` (`draw_ascii_6x8`) | 6×8 4bpp | `0x80060568` (`(c-0x10)*24` B) | 6 px (3 B) | Numeric/ASCII UI labels (EXE + overlays) |
| `0x8005B8D8` (`draw_str_8x8`) | 8×8 1bpp | `0x800703B4` (`c*8` B) | 2 hw (8 px) | LAY scripts (`0x8004B628`) |
| `0x8005B6FC` (`draw_str_12x12`) | **12×12 SJIS / 8×12 1-byte** | 12×12: `0x80061944` (non-kanji), `0x80063C10` (L1 kanji), `0x800700F8` (L2/icons), 17 B/glyph; **8×12 1-byte: `0x80070BB4` (12 B/glyph)** | **3 hw (12 px) full-width; 2 hw (8 px) 1-byte half-width** | **Main dialogue box (`game.bin @ 0x80157F94`), menus, UI across all overlays (55 callers!)** |
| `0x8005B5C0` (`draw_str_16x16`) | 16×16 BIOS / 8×12 1-byte | BIOS `Krom2RawAdd` (`B0:51` @ `0x8003384C`, wrapper `0x8003244C`, rasterizer `0x8001F6FC`); 1-byte: `0x80070BB4` | 4 hw (16 px) full-width; 2 hw (8 px) 1-byte | LAY scripts (`0x8004B748`, only 1 caller in EXE) |
| `0x8005BCAC` (`measure_str`) | Width helper | Same classification as `0x8005B6FC` | Sums `a1` (half=2) or `a2` (full=3) per char | Used by `0x8005B6FC` and `0x8005B9C4` |

### Critical font finding (`0x80070BB4`, 8×12 1-byte font, **verified**)

Inspection of the 1bpp bitmaps at `0x80070BB4` (`12` bytes per glyph) revealed:
- `0x20`–`0x5F`: ASCII space, punctuation, digits `0`–`9`, and **uppercase `A`–`Z`**.
- `0x60`–`0x78`: **Half-width dakuten hiragana (`じ`–`ヴ`), NOT lowercase ASCII `a`–`z`!** (`0x79`, `0x7A` are blank.)
- `0x80`–`0xFF`: Half-width hiragana and katakana (used via the 283-entry Shift-JIS-to-index table at `0x80071A10`
  when `0xFE`..`0xFF` half-width mode is active).

> **Engine spike implication (Phase 5):** Because `0x8005B6FC` (`draw_str_12x12`), `0x8005B5C0` (`draw_str_16x16`),
> `0x8005BCAC`, and `game.bin`'s dialogue engine (`0x80155CB4`, `0x8015578C`, `0x80157F28`) **already support 1-byte
> ASCII natively** at 8 px width (2 VRAM halfwords vs 3 for Japanese = 1.5× characters per line!), populating
> `0x60`–`0x7E` in `0x80070BB4` with lowercase `a`–`z` gives working 8×12 English everywhere immediately. If tighter
> fitting is needed in Phase 5, we can hook `0x8005B6FC` / `0x80157F28` for a proportional VWF using the 50 KB of
> freed kanji font space at `0x80063C10`.

## Dialogue engine & control codes (`game.bin`, **verified**)

The dialogue box engine lives in `game.bin` (`DAT003.BIN`, loaded at `0x80147390`).
- Entry points: `0x80156800` (open box), `0x80156828` (run dialogue string), `0x801568C0` (close box).
- Character draw: `0x80157F28` copies 1 char via `0x8015578C`, calls `draw_str_12x12` (`0x8005B6FC`), and advances
  `cursor_x` (`0x39(box)`) by the returned VRAM halfwords (`2` for 1-byte ASCII, `3` for 2-byte SJIS).
- **Auto-wrap (`0x80155C38`):** checks `cursor_x + char_hw > box.max_chars * 3`; if true, invokes the `0x05` newline
  handler automatically. (English lines should still be explicitly pre-wrapped with `0x05` to avoid mid-word breaks.)
- **Control-code dispatch (`0x80157D48`):** matches byte against the 34-byte table at `0x8016070C`, dispatching to
  Table 1 (`0x80160730`, normal execution) or Table 2 (`0x801607BC`, fast-forward/skip):

| Byte | Total len | Handler (T1) | Meaning (verified from disassembly) |
|---|---|---|---|
| `0x00` | 1 | `0x801538C8` | End of string (or pop sub-string stack `0x80155D64` if inside a variable substitution) |
| `0x01 <u8>` | 2 | `0x80153A68` | Wait / pause `<u8>` frames |
| `0x02 <u8>` | 2 | `0x80153BB8` | Set flag bits `(arg & 7) << 24` in `box.flags` |
| `0x03` | 1 | `0x80153C14` | Wait for button press (displays wait prompt icon) |
| `0x04` | — | `0x00000000` | Unused |
| `0x05` | 1 | `0x80153EB4` | Newline (`\n`) |
| `0x06` | 1 | `0x80154000` | Clear message box and reset cursor to top-left (often paired as `03 06`) |
| `0x07` | — | `0x00000000` | Unused |
| `0x08` | 1 | `0x80154124` | Insert protagonist name (`0x80020144` -> RAM `0x8013xxxx`) |
| `0x09 <u8>` | 2 | `0x80154154` | Insert spirit/character name (`0xFF` = active via `0x80022548`; `>= 0x80` = `reg[arg-0x80]`; lookup `0x80020150`) |
| `0x0A`, `0x0B` | — | `0x00000000` | Unused |
| `0x0C <u8>` | 2 | `0x801541C4` | Set text typing speed |
| `0x0D <u16>` | 3 | `0x80154238` | Set voice/SE parameter `box+0x2E` |
| `0x0E <u16>` | 3 | `0x80154284` | Set parameter `box+0x32` |
| `0x0F <u8>` | 2 | `0x801542D0` | Set parameter `box+0x36` |
| `0x10 <u8>` | 2 | `0x80154310` | Set text color (`arg & 7`) / speaker style flag (`(arg >> 1) & 8`) |
| `0x11 <u16>` | 3 | `0x801543C8` | Insert item name (`>= 0x8000` = `reg[arg-0x8000]`; lookup `0x80023DF8`) |
| `0x12 <u8>` | 2 | `0x80154434` | Insert magic/skill name (`>= 0x80` = `reg[arg-0x80]`; lookup `0x800240F4`) |
| `0x13` | 1 | `0x80154490` | Reset speed/voice params to defaults (`0x80160AB4`–`0x80160AC8`) |
| `0x14` | 1 | `0x80154528` | Reset speed/color to instant/default |
| `0x15 <u8 reg> <u32 fmt>` | 6 | `0x801545D8` | Format & insert integer from `reg[b1]` via `0x8005C104` |
| `0x16 <s16 rel> <u8 reg> <u32 val>` | **8** | `0x801546B4` | **Conditional relative jump:** if `reg[b3] == val`, `ptr += s16(b1..b2)`, else `ptr += 8` |
| `0x17 <u8 idx> <u32 val>` | 6 | `0x80154730` | Set message register `reg[idx] = val` (`0x80152698`) |
| `0x18 <u8 sfx>` | 2 | `0x80154788` | Play sound effect (`0x8001D5AC`) |
| `0x19 <u8>` | 2 | `0x801547B8` | No-op (skip 2 bytes) |
| `0x1A` | 1 | `0x801547C0` | No-op (skip 1 byte) |
| `0x1B <u16>` | 3 | `0x801547C8` | Insert string via `0x80024474` (`>= 0x8000` = register) |
| `0x1C <u8 reg>` | 2 | `0x80154834` | Insert string pointer from `reg[b1]` (`*(0x80162FE4 + reg*4)`) |
| `0x1D <u8>` | 2 | `0x80154870` | Insert string via `0x8002441C` (element/location table `0x80071F64`) |
| `0x1E <s16 rel>` | **3** | `0x80154B50` | **Unconditional relative jump:** `ptr += s16(b1..b2)` |
| `0x1F <u16 width>` | 3 | `0x80154A40` | Right-align cursor: `cursor_x = (box.max_chars * 12 - width) / 8` |
| `0xFE` | 1 | `0x801539D4` | Enable half-width Shift-JIS mode (bit 27 of `box.flags`) |
| `0xFF` | 1 | `0x80153A1C` | Disable half-width Shift-JIS mode |

> **Extractor / inserter warning:** `0x16` and `0x1E` carry signed 16-bit relative byte offsets inside strings! Any
> string containing `0x16` or `0x1E` must split or recalculate relative offsets on re-insertion.

## Text containers and pointer formats

Phase 4 supersedes the initial string estimates. See [extraction.md](extraction.md) for exact counts,
checked boundaries, non-text exclusions and relocation constraints. Offsets in the script are file-relative.

| Source file | Disc file | RAM base | Est. strings / size | Pointer / storage format |
|---|---|---|---|---|
| `SLPS_025.97` | `SLPS_025.97` | `0x8000F800` (off 0) | ~699 (~8.5 KB) | Direct `u32` pointer tables + `lui`/`addiu` refs: area/floor names (`0x80010C40..0x80011366`, ptrs @ `0x80061768`), items (`0x8001242C..0x80013525`, 12B records @ `0x8001137C`), spells (`0x80015F54..0x80016D4E`, ptrs @ `0x80071E54` / `0x80024474`), spirit/char names (`0x80071D34`, 24 ptrs), `str_1D` (`0x80071F64`, 20 ptrs), name-entry charset (`0x800791D5..0x80079324`), UI/system strings (`0x8007BA88..0x8007BD90`) |
| `game.bin` | `SUB000/DAT003.BIN` | `0x80147390` | ~20–59 (~0.4 KB) | `u32` pointers + `lui`/`addiu` (`0x4B38..0x4D10`: race/class/UI labels). **Do NOT grow file** (relocate overflow to `SLPS_025.97` freed kanji space) |
| `title.bin` | `SUB000/DAT004.BIN` | `0x80163058` | ~60 (~2.8 KB) | `u32` pointers + `lui`/`addiu` (config menu help strings: `ＤＥＦＡＵＬＴ：初期設定位置に戻す`, etc.) |
| `prolog.bin` | `SUB000/DAT009.BIN` | `0x80163058` | ~55 (~15.5 KB) | `u32` pointers + `lui`/`addiu` (`0x3075C..0x3A731`: prologue narration & doll selection) |
| `center.bin` | `SUB000/DAT015.BIN` | `0x80163058` | ~1,050 (~112 KB) | `u32` pointer tables + `lui`/`addiu` (`0x1F669..0x8957A`: sanctuary dialogue, spirit conversations, skill/upgrade descriptions, filing/menu text) |
| `dungeon.bin` | `SUB001/DAT044.BIN` | `0x80163058` | ~109 (~2.4 KB) | `u32` pointers + `lui`/`addiu` (`0x55804..0x8A773`: dungeon HUD/popup messages). **Do NOT grow file** |
| `evmenu02`–`16.bin` | `SUB003/DAT100`–`114.BIN` | `0x801F3728` | ~230 (~20 KB) | `u32` pointers + `lui`/`addiu` in 12 active overlays (`evmenu02,03,05,06,07,08,09,10,11,14,15,16`: observatory, injection room, config, status/unit help, discard prompts, magic equip, jump point, memory-card save/load `BISLPS-02597`, hideout, mist event, Lawrence's shadow) |
| `map.bin` | `SUB003/DAT118.BIN` | External | **6,022** | **110 maps** indexed by 40-byte records in `dungeon.bin @ 0x801F2380` (file `0x8F328`). Event chunk offset is `words[2] & 0x07FFFFFF`, size `words[8] & 0x0001FFFF`. Inline dialogue uses opcodes `0x10`, `0x3B`, `0x42`, choices use `0x3A`. |
| `enmfile.tbl` | `SUB001/DAT038.BIN` | External | **700** (16.8 KB) | Fixed **24-byte records** (`700 × 24 = 16,800` B): bytes `0..22` = NUL-terminated enemy name; **byte `23` is a non-zero flag/type byte (`0x40`, `0x50`, `0x84`, `0xF0`, etc.) — NEVER overwrite byte 23!** |
| `enmfile.bin` | `SUB001/DAT039.BIN` | External | **630 names + 630 descriptions** | Bestiary indexed by 630 `(u32 offset, u32 size)` pairs in `center.bin @ 0x546E8` (RAM `0x801B7740`), with 0 or 2 bytes of alignment between records. Each starts with `u32 hdr_len` (offset to CLUT `00 01 01 00`), 24B name at +4, stats, and description at +55 decimal. |
| `enmtbl.bin` + `enemy.bin` | `SUB004/DAT124.BIN` + `DAT133.BIN` | External | **505 names** | 503 × 20-byte records (`u16 id, u16 extra, u32 offset, size1, offset2, count`) plus an end marker. Names occupy 24 bytes at +0x44. The archive has two additional unindexed copies. |
| `battle.bin` | `SUB004/DAT123.BIN` | `0x801F3728` | **1** | HUD `ＤＣ　ＧＥＴ` at +0x10. |

> **Verified clean (no player-facing Japanese text):** `opening.bin`, `ending.bin`, `evmenu00/01/04/12/13.bin`,
> `mapdebug.bin`, `map.rtr`, `object.bin`, `tenbo.lim`, `tenbo.bin`, all 83 VAB soundbanks.

## Word table that cues on dialogue (`game.bin` `004B00`–`004D18`)

70 words, never shown. The code at `0x801523DC` scans every message for these bytes, takes the longest match at each position and
stores up to 20 group numbers per box (**verified** in the disassembly). The printer uses them modulo a count; that they pick
the spirits' voice clips is a **guess**. Groups are listed in `docs/notes/hub.md`.

Matching is by exact bytes, so the English entries are the parts of words that occur in dialogue in both cases or all
inflections (`hite` for White/white, `enem` for enemy/enemies, `etern` for eternal/eternity). `tests/test_batches.py` checks that each one occurs in the finished
script and that none leaks into a visible line. Phase 7: keep the group numbers beside the words, and watch the slot sizes.
