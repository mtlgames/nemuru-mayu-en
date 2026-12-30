# Nemuru Mayu English translation

Unofficial English fan translation of **Nemuru Mayu** (眠ル繭, PlayStation, Asmik Ace Entertainment, 2000, `SLPS-02597`):
the source text, graphics, assembly hooks, and tools that build the patch.

**Just want to play?** Download the patch from [Releases](../../releases) and follow its README. This repository holds
no game data you can play; you need your own clean dump of the Japanese game. Always launch the patched disc from a
cold boot or an in-game memory card save (never from a savestate taken on the Japanese disc).

**Found a bug?** [Report it](../../issues/new/choose): untranslated text, typos, overflow, crashes. Attaching a memory
card (`.mcd`) or savestate helps most.

## Translation status

| Part | Status |
|---|---|
| Dialogue and story | Translated |
| Menus, items, spells, bestiary, system messages | Translated |
| Opening movie text, prologue crawl, dungeon plaques, contest credits | Translated |
| Title screen logo (`眠ル繭`) | Kept in Japanese (original title artwork; no official English logo) |
| Name entry | Translated (English uppercase and lowercase on Tab 1; katakana and kanji tabs remain available) |
| Staff credits (`title.bin`, `ending.str`) | English (original main staff credits were already in English; contest-winner credits translated) |
| Voiced battle and dialogue clips | Original Japanese audio (English dialogue preserves the game's voice-cue triggers) |

Tested in **PCSX-Redux** with a Japanese PS1 BIOS (`SCPH-5500`).

### Known issues

- In the console's own memory card manager, all four save slots display as `Ｍａｙｕ` (without a slot number) because
  only 8 bytes precede the hero's name in the save header, preserving compatibility with Japanese saves (`docs/decisions.md` D32).
- Kanji typed on the Name Entry screen are rendered from the PlayStation BIOS font (D29), so dense kanji look slightly
  rougher than the original font.
- On Name Entry, custom English letters are entered in full-width (2-byte slots, D27); when erasing the 1-byte default
  name (`Cursed One`), pressing Cross deletes two letters per press until the field is cleared.
- A player name saved inside an existing Japanese memory card (such as `呪われし者`) is stored in the save file itself.
- Original-game quirk unchanged from the Japanese disc: the arrow of a long spell list runs past its frame on `SET MAGIC`.
- See also [Issues](../../issues).

## Base disc

This patch targets the Redump-verified Japanese release (`Nemuru Mayu (Japan)`, `SLPS-02597`,
[Redump #46672](http://redump.org/disc/46672/)):

- **File:** `Nemuru Mayu (Japan).bin` (single MODE2/2352 track)
- **Size:** `744,523,248` bytes
- **CRC32:** `8B519C5F`
- **MD5:** `5fdb8e3372eb6019ca6a6d094f4b854c`
- **SHA-1:** `b6f8973e3e8cb5e9ce616044ea5f2bd7238ebef6`

## What's here

| Path | What it is |
|---|---|
| `script/` | Every text block: original Japanese and English. Translation fixes go here. |
| `asm/` | MIPS assembly hooks (`asm/hook.asm`) for dictionary expansion, out-of-line text, BIOS kanji fallback, and save-summary layout. |
| `gfx/` | Source tables and assets for redrawn graphics and opening movie text frames. |
| `fonts/` | Open-licence fonts (SIL OFL 1.1) used to render redrawn graphics. |
| `glossary.md` | Binding names, terms and style rules. |
| `tools/` | Python build chain: extract, insert, graphics, lint, emulator QA tour, release. |
| `tests/` | pytest suite (disc-dependent tests skip when the dump is absent). |
| `docs/re/` | Reverse-engineering notes. |
| `docs/decisions.md`, `docs/status.md`, `docs/status.json` | Rulings with their reasons; current progress and open bugs; each phase's check and whether it passed. |
| `docs/fonts.md` | Fonts used and their licences. |
| `AGENTS.md` | Instructions for coding agents (`CLAUDE.md` points to it). |
| `.codex/agents/`, `.opencode/agents/` | Subagent types (translator, reviewer, visual QA, playtester, graphics) for Codex and opencode; Claude Code gets them from the plugin. |

## Build from source

Requires Python 3.12+, Windows x64, and your own dump of the Japanese game. Put `mkpsxiso` v2.30 under
`tools/mkpsxiso/mkpsxiso-2.30-win64/`, `armips` v0.11.0 under `tools/armips/`, and `xdelta3` v3.1.0 under
`tools/xdelta3/` (see `tools/*/SOURCE.txt`).

```sh
git clone https://github.com/mtlgames/nemuru-mayu-en
cd nemuru-mayu-en
git config core.hooksPath tools/hooks
# copy your dump to: rom/Nemuru Mayu (Japan).bin and rom/Nemuru Mayu (Japan).cue
#   (.bin: 744523248 bytes, SHA-1 b6f8973e3e8cb5e9ce616044ea5f2bd7238ebef6; the build refuses any other dump)
python -X utf8 tools/build.py --identity               # verify clean unpack/repack matches original
python -X utf8 tools/build.py                          # -> build/nemuru_en.bin + .cue
python -X utf8 tools/check.py                          # tests, text lint, graphics check, build audit
python -X utf8 tools/release.py --version 1.0          # full release gate + xdelta3 patch + zip
```

## Support

If you enjoy this translation, you can support my work on Ko-fi:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/minhnhattonthat)

## Licence

Tools and English translation: MIT. The original Japanese text in `script/` is Asmik Ace Entertainment's and is included
only so the translation can be checked against it. Nemuru Mayu is (c) 2000 Asmik Ace Entertainment; this project is not
affiliated with them. Do not share pre-patched discs.

The translation was made with extensive AI assistance (Claude by Anthropic, Codex by OpenAI, and Gemini by Google).
Corrections are very welcome.
