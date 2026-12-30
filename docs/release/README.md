# Nemuru Mayu (PS1) English Translation — v{VERSION}

Unofficial English fan translation of **Nemuru Mayu** (眠ル繭, PlayStation, Asmik Ace Entertainment, 2000, `SLPS-02597`).

This archive contains **only an xdelta3 patch** and this README. It contains no game data or pre-patched disc images;
you must supply your own clean dump of the Japanese disc.

## Disc Verification

Apply the patch to a Redump-verified Japanese disc dump (`Nemuru Mayu (Japan)`):

- **Base image (`Nemuru Mayu (Japan).bin`):**
  {BASE}
  MD5: `5fdb8e3372eb6019ca6a6d094f4b854c`
  Redump: http://redump.org/disc/46672/
- **Patched image (`nemuru_en.bin`):**
  {PATCHED}

## How to Patch

1. Use **Delta Patcher**, **xdelta UI**, or **xdelta3** from the command line:
   ```sh
   xdelta3 -d -s "Nemuru Mayu (Japan).bin" Nemuru_Mayu_EN_v{VERSION}.xdelta nemuru_en.bin
   ```
2. Place a matching `.cue` sheet (`nemuru_en.cue`) beside `nemuru_en.bin` containing:
   ```text
   FILE "nemuru_en.bin" BINARY
     TRACK 01 MODE2/2352
       INDEX 01 00:00:00
   ```
3. **Cold boot note:** Always launch the patched disc from a cold boot (or load an in-game memory card save). Do not
   load emulator savestates captured from the Japanese disc or an earlier patch version, as savestates retain old code
   and VRAM and will show garbled text or crash.

## Tested Emulator

- Tested in **PCSX-Redux** with a Japanese PS1 BIOS (`SCPH-5500`).

## Translation Status

| Part | Status |
|---|---|
| Dialogue and story | Translated |
| Menus, items, spells, bestiary, and system messages | Translated |
| Opening movie text, prologue crawl, dungeon plaques, contest credits | Translated |
| Title screen logo (`眠ル繭`) | Kept in Japanese (original title artwork; no official English logo) |
| Name entry | Translated (English uppercase and lowercase on Tab 1; katakana and kanji tabs remain available) |
| Voiced battle/dialogue clips | Original Japanese audio (word-cue triggers preserved in English dialogue) |
| Staff credits (`title.bin` and `ending.str`) | English (original main staff credits were already in English; contest-winner credits translated) |

## Known Issues and Notes

- **PS1 memory card manager title:** The game writes the hero's name starting at byte 9 of the card title, leaving
  only 8 bytes for the game prefix; all four save slots display as `Ｍａｙｕ` in the console's own memory card manager
  so existing Japanese saves remain compatible.
- **Kanji in name entry:** Because the unused level-1 kanji glyph table stores English engine data, player-typed kanji
  on the Name Entry screen are rendered from the PlayStation BIOS font, where dense kanji look slightly rougher than
  the original font.
- **Name entry cursor and width:** Custom English names are stored in the game's 2-byte character slots (full-width
  spacing); when erasing the 1-byte default name (`Cursed One`), pressing Cross removes two letters per press until the
  field is cleared.
- **Pre-existing Japanese saves:** A player name saved on a Japanese memory card (such as `呪われし者`) is stored in
  the save file itself and will display as saved until a new game is started.
- **Original game quirks (unchanged from the Japanese release):** On the camp `SET MAGIC` screen, the cursor arrow of
  a long spell list can extend past the frame edge.

## Credits and Licence

- Tools and English translation: MIT Licence (source repository: `https://github.com/mtlgames/nemuru-mayu-en`).
- Fonts used for redrawn graphics: Liberation Sans Bold, Liberation Serif Bold, IM Fell English Regular, and Cinzel
  (SIL Open Font License 1.1); pixel fonts for in-game Latin, narrow text, and dungeon plaques are original to this
  project.
- *Nemuru Mayu* is copyright (c) 2000 Asmik Ace Entertainment Inc. This is an unofficial fan translation and is not
  affiliated with the copyright holders. Do not share pre-patched discs.
- This translation was made with extensive AI assistance (Claude by Anthropic, Codex by OpenAI, and Gemini by Google).
  Bug reports and corrections are welcome on the project's GitHub issue tracker.
