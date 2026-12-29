# Graphics-drawn Japanese text survey

Completed in Phase 1 by static LZ16 unpacking of all 20 graphics archives and embedded overlay graphics, plus
`str2352.py` + `ffmpeg` keyframe extraction of the story `.STR` movies and inspection of the boot/menu emulator shots.

## Summary of findings (**verified**)

Almost all in-game UI graphics, ring menus, battle callouts, minigame text, and main staff credits are **already in
English** in the Japanese release. The marker tour extended the static inventory.

| # | Screen / Asset | Source file & offset | Format & size | Japanese text seen | Phase 6–7 plan |
|---|---|---|---|---|---|
| 1 | Prologue caption 1 | `SUB000/DAT010.BIN` (`progrp.bin`) @ `0x02460` | 4bpp LZ16, `256×32` (CLUT @ `0x00000`) | `運命の時が訪れた貴様が精霊を解放する者か` | **Redraw in English** (D5) |
| 2 | Prologue caption 2 | `SUB000/DAT010.BIN` (`progrp.bin`) @ `0x02B1A` | 4bpp LZ16, `256×32` (CLUT @ `0x00000`) | `クリスタルドールは破壊したこの４色を使い夢塔最上階へ来るが` | **Redraw in English** (D5) |
| 3 | Contest-winner credits (22 pages) | `SUB000/DAT004.BIN` (`title.bin`) @ `0x3B91C`–`0x67463` | 4bpp LZ16, 21×`256×256` + 1×`256×144` (CLUT @ `0x2F2D6`) | `いただき公募企画「覇王の剣」応募総数 872通` + 458 contest winner names & prefectures (`最優秀賞受賞者 樋口幸子（福島県）`, 10 Excellence Award, 447 Honorable Mention) | **Redraw in English** (D3, D5) — update pointer table in `title.bin` if compressed sizes grow |
| 4 | Intro FMV text overlays | `SUB008/DAT264.STR` (`openning.str`, 16.1 MB) | MDEC `320×240` @ 15 fps + XA audio | 4 baked-in Japanese text bursts: (1) `魔書・眠ル繭の世界が、今扉から解き放たれる`, (2) `...か？`, (3) `魔界か？`, (4) `歴史の闇に葬られた書物 眠ル繭の謎とは？` | **Translate** (D5). **Huge bonus:** `SUB008/DAT265.STR` (`prorog.str`) is the **exact same video without any Japanese text**, giving a clean textless background! To stay under `patchaudit.py`'s 16 MB carry limit, either re-encode only the touched macroblocks/frames or render runtime subtitles (revisit in Phase 6) |
| 5 | Title logo (`眠ル繭`) | `SUB000/DAT004.BIN` (`title.bin`) @ `0x21B92` (`256×142` glow) & `0x2CC14` (`256×114` logo) | 8bpp LZ16 | `眠ル繭` overlaid on stylized `M2` emblem | **Kept Japanese per D5** (no official English logo exists for this Japan-only title) |

## Additional visible Japanese from the phase 5 marker disc

These survived replacing the script and do not appear in the standard 12 px draw log for the
shots below. Confirm the source and redraw or patch the relevant renderer in phase 6. Track each
as a separate QA target. The exact storage format and archive offsets are still unknown.

| Target | Proof under `work/qa/marker/tour/` | Scope |
|---|---|---|
| Prologue crawl | `prologue_intro.png` | Scrolling green text beginning 西暦1345年. Capture all lines, distinct from the two prologue cards and opening STR. |
| Dungeon location plaque | `dng_red_1f.png`, `dng_white_1f.png`, `dng_blue_1f.png`, `dng_black_1f.png`, `dng_tower_1f.png`, `dng_mirror.png`, `dng_paradise.png` | Upper right, including spirit names, の迷宮, floor, realm and tower labels. Also appears in battle and camp. Check each floor variant. |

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
