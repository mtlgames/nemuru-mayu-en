# Graphics-drawn Japanese text survey

Completed in Phase 1 by static LZ16 unpacking of all 20 graphics archives and embedded overlay graphics, plus
`str2352.py` + `ffmpeg` keyframe extraction of the story `.STR` movies and inspection of the boot/menu emulator shots.

## Summary of findings (**verified**)

Almost all in-game UI graphics, ring menus, battle callouts, minigame text, and main staff credits are **already in
English** in the Japanese release. Seven groups are not. `python -X utf8 tools/gfx.py check` proves each one is drawn or kept.

| # | Screen / Asset | Source file & offset | Format & size | English source | State |
|---|---|---|---|---|---|
| 1 | Prologue caption 1 | `SUB000/DAT010.BIN` (`progrp.bin`) @ `0x02460` | 4bpp LZ16, `256×32` (CLUT @ `0x00000`) | `gfx/captions.tsv` | drawn |
| 2 | Prologue caption 2 | same file @ `0x02B1A` | 4bpp LZ16, `256×32` | `gfx/captions.tsv` | drawn |
| 3 | Contest-winner credits (22 pages) | `SUB000/DAT004.BIN` (`title.bin`) @ `0x3B91C`–`0x67463` | 4bpp LZ16, 21×`256×256` + 1×`256×144` (CLUT @ `0x2F2D6`, linear grey) | `gfx/credits_a.tsv`, `credits_b.tsv`, `credits_rows.tsv` | drawn |
| 4 | Opening movie text | `SUB008/DAT264.STR` (`openning.str`, 16.1 MB) | MDEC `320×240` @ 15 fps + XA audio | `gfx/fmv.tsv`, `gfx/fmv_frames.tsv` | masks drawn, frames composed by `tools/fmv_text.py` |
| 5 | Title logo (`眠ル繭`) | `SUB000/DAT004.BIN` (`title.bin`) @ `0x21B92` (`256×142` glow) & `0x2CC14` (`256×114` logo) | 8bpp LZ16 | none | **kept Japanese (D5)** |
| 6 | Prologue crawl (2 pages) | `SUB000/DAT009.BIN` (`prolog.bin`), below | 8bpp LZ16, `320×256` each | `gfx/crawl.tsv` | drawn |
| 7 | Dungeon plaque | `SUB001/DAT045.BIN` (`dnggrp.bin`) @ `0x01DEC` (size header; stream from `0x01DF0`) + cels in `dungeon.bin`, below | 4bpp LZ16, `256×16` | `gfx/plaque.json`, `gfx/plaque_font.txt` | drawn |

### Captions 1 and 2

`運命の時が訪れた貴様が精霊を解放する者か` and `クリスタルドールは破壊したこの４色を使い夢塔最上階へ来るが`, 16×16 cells, one cel per
character (`prolog.bin` file `0x304AC`, 49 cels of 14 bytes). Nothing in `prolog.bin` points at those cels, by pointer or by
`lui`/`addiu`, while the cels right after them are referenced normally. They look like leftovers of a cut scene (**guess**).
The redraw replaces the pixels anyway.

### Contest credits

One strip 256×5520, 495 lines, 11 px pitch: `いただき公募生活「覇王の剣」 応募総数 6728通`, `最優秀賞（敬称略） 宝塚市 樋口幸子`,
10 `最終選考合格者`, 447 `２次選考合格者`. The readings of names are the likeliest ones (the source has no furigana); doubtful
characters are listed in `docs/notes/credits.md`.

### Opening movie

The text is burned into `openning.str`; `SUB008/DAT265.STR` (`prorog.str`) is the same movie, frame for frame, without it.
Frames count from 1. No speech: a voice detector and Whisper found only music in both movies.

| Frames | Japanese |
|---|---|
| 73–142 | 魔書・眠ル繭の世界が、 / 封印から解き放たれる。 |
| 174–214 | 楽園か？ |
| 346–384 | 魔界か？ |
| 578–638 | 歴史の闇に葬られた書物 / 眠ル繭の謎とは？ |

`tools/fmv_text.py` measured the colour of the Japanese text in each of the 211 frames and draws the English in that colour
over the clean frame. The build (`tools/fmv_insert.py` with `tools/mdec.py`) re-encodes only those frames into their own
sectors, taking the clean picture from the player's own disc. Version 2 STR frames; the MDEC run/level codes are kept for
every macroblock the two movies share, and the frame's quantiser step goes up (at most 3) when the English needs the room.
The Japanese glow also tints a soft rectangle around the lettering, so "differs from the clean movie" decides what is
redrawn. mkpsxiso recomputes the sectors' EDC/ECC.

### Prologue crawl

White text with a glow; the palette gives the colour gradient. An index is a brightness, 0–255. Image headers in `prolog.bin`
are `u16 x, y, w (halfwords), h`, then the LZ16 stream. All four decode to the VRAM contents of the running crawl.

| Page | Left 256 px (`w` 128) | Right 64 px (`w` 32) |
|---|---|---|
| 1 | header `0x1D8EE`, palette of 256 colours `0x1D8F6`, stream `0x1DAF6`–`0x25EBA` | stream `0x25ECC`–`0x26808` |
| 2 | stream `0x2681A`–`0x2FB48` | stream `0x2FB5A`–`0x304AA` |

Rows are 14 px apart, 18 to a page, centred.

### Dungeon plaque

Glyph sheet: `256×16` image, VRAM halfword x 384 y 256, rows v 120 and v 128, CLUT `0x7D3E`. The layout is data in `dungeon.bin`
(`SUB001/DAT044.BIN`, base `0x80163058`):

- Cel pointers `0x801BB69C` → labyrinth `0x801BB6B0` (6 sprites), tower `0x801BB6FA` (6), 迷宮入口 `0x801BB744` (2), 鏡の間
  `0x801BB75E` (3), 迷宮の夢 `0x801BB784` (3). A cel is `u16 count`, then 12 bytes a sprite: `u8 flag, u8 h, s16 x, s16 y, u16 w, u8 u, u8 v
  (page v − 64), u16 clut`.
- The code at `0x801C3668`/`0x801C3744` rewrites sprite 0 from the spirit table `0x801BB39C` (4 × 6 bytes: `s16 x, u8 u, pad, u8 w, pad`)
  and sprite 4 from the floor table `0x801BB3B4` (19 × 8 bytes: `s16 x labyrinth, s16 x tower, u8 u, pad, u8 v, pad`). It draws 5
  sprites on floors 1–9 and 6 (the tens digit) from floor 10.
- `gfx/out/plaque_cels.json` holds the English values for all of these: same addresses and counts, no code change. The digits (u 160–199)
  and the animated dots (u 64–95, second row) are copied from the disc.
- The frame is 48 px wide in its top and bottom bands but only about 30 px at its waist (y −10 to 8), so long words go
  in the bands: "LABYRINTH / OF / IZIMU / B1".

Proof of the Japanese under `work/qa/marker/tour/`: `prologue_intro.png`, `dng_red_1f.png`, `dng_white_1f.png`, `dng_blue_1f.png`,
`dng_black_1f.png`, `dng_tower_1f.png`, `dng_mirror.png`, `dng_paradise.png`. The plaque also shows in battle and camp.

## Assets verified already in English or pure artwork (0 Japanese text)

- **`mcmfnt.bin` (`DAT025.BIN`, 27 images):** 100% English zodiac ring menu labels (`NEW`, `LOAD`, `CONFIG`, `CREDIT`,
  `MORNING`/`MIDDAY`/`EVENING`/`MIDNIGHT`, `DREAM`, `DATA`, `PARAMETER`, `ITEM`, `CONNECT`, `MAGIC`, `FILING`,
  `LESSON`, `HUMANITY`, `BUILD`, `DUNGEON`, `IMAGE TRAINING`, `UNIT`, `DOLL`, `SPIRIT`, `TRANSFORM`, `EQUIP`,
  `IP-EXCHANGE`, `SPIRIT MAGIC`, `SUPPORT MAGIC`, `SECRET MAGIC`, `ALMIGHTY MAGIC`, `CODING MAGIC`, `MONSTER DATA`,
  `BIRD VIEW`, `STRONG`, `SITUATION`, `REST`, `SUN`, `MOON`, `LOW`/`NEUTRAL`/`HIGH`, etc.).
- **`menugrp.bin` (`DAT017.BIN`, 12 images):** 100% English buttons (`NEXT`, `PREVIOUS`, `CANCEL`, `OK`, `SPECIAL`,
  `STATUS`, `NAME`, `EXIT`, `YES`, `NO`, `DECIDE`, `PARAMETER`, `POWER`, `LIFE`, `TECH`, `SPEED`, `RANK`, `SAVE`,
  `RECORD`, `IMAGE`, `BACK`, etc.).
- **`dnggrp.bin` (`DAT045.BIN`, 10 images):** 100% English HUD & battle banners (`YES`, `NO`, `RESET`, `CANCEL`,
  `DONE`, `RETURN`, `ImagePoint`, `Coding`, `Life Point`, `miss`, `return`, `attack`, `magic clash`, `death match`,
  `spiritual guard`, `trap!`, `get`, `Kill Shot`).
- **`actdrm.bin` (`DAT037.BIN`, 36 images) & `dreamnad.bin` (`DAT028.BIN`, 46 images):** 100% English minigame text
  (`3 2 1 start!`, `slim bar`, `wide bar`, `miss`, `multi ball`, `time extend`, `power up down weapon`, `circle`,
  `speed`, `bad`, `good`, `great`, `parameter`, `spiritual guard`, `attack`).
- **`title.bin` (`DAT004.BIN` @ `0x0AE32`–`0x3B91B`):** Asmik Ace logo, copyright card (`©2000 Asmik Ace Entertainment
  Inc. / YUKINORI TOKORO / KEN-ICHI SHINJO`), `PUSH ANY BUTTON`, and all 8 pages of main staff credits (`0x2F2FA`–
  `0x3B91B`) are already in English.
- **Pure artwork / portraits / models (no text):** `dlselgrp.bin` (146 imgs), `congrp.bin` (42 imgs), `mcm.bin` (20
  imgs), `drtime.bin` (1 img), `itemmode.bin` (92 imgs), `mcmsoul.bin` (4 imgs), `dngspfc.bin` (53 spirit portraits),
  `entgrp.bin` (7 imgs), `btlgrp.bin` (85 battle BGs), `mcmcoc.bin`, `cocimg_s.bin`, `cocimg_l.bin`, `mcmup.bin`,
  `mcmmlast.bin` (`MORNING` already English), `itemgrp.bin`, `itemgrps.bin`.
- **STR movies checked:**
  - `ending.str` (`DAT266.STR`, 38.6 MB, 55 keyframes): **100% English staff credits + `fin`!**
  - `prorog.str` (`DAT265.STR`, 16.5 MB): textless version of `openning.str`!
  - `haouroom.str` (`DAT262.STR`), `henshin.str` (`DAT263.STR`), `alche.str` (`DAT261.STR`): pure 3D CGI, no text.
  - Remaining 127 transition/animation STRs (`sun.str`, `moon.str`, `doll_*.str`, `r2*.str`, `w2*.str`, `b2*.str`,
    `k2*.str`, etc.): short 3D transition clips (**guess:** no text; spot-check during Phase 8 tour).

## Official English character & term spellings (from `ending.str` & `title.bin` credits, **verified**)

Per Decision D2 (*Official English names where they exist*), these spellings appear verbatim in the game's own English
credits (`title.bin @ 0x3484A` & `ending.str` frames 26–30, 48):

| Japanese | Official English (from credits) |
|---|---|
| イズィム | **Izimu** |
| ダクロ | **Dakuro** |
| シリコ | **Cirico** |
| カソア | **Kasoa** |
| マシウル | **Mashiuru** |
| ヨウ | **You** |
| イン | **In** |
| 覇王の剣 | **HAO no KEN** (or *Sword of the Overlord* in prose; note for Phase 6 glossary) |
