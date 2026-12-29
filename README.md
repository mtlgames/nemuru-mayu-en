# Nemuru Mayu English translation

Unofficial English fan translation of **Nemuru Mayu** (眠ル繭, PlayStation, Asmik Ace Entertainment, 2000): the source
text and tools that build the patch. Work in progress: no patch is out yet.

**Just want to play?** Download the patch from [Releases](../../releases) and follow its README. This repository holds
no game data you can play; you need your own dump of the Japanese game.

**Found a bug?** [Report it](../../issues/new/choose): untranslated text, typos, overflow, crashes. Attaching a savestate
helps most.

## Translation status

| Part | Status |
|---|---|
| <Dialogue / story> | <Translated> |
| <Menus, items, skills, system messages> | <Translated> |
| <Title screen, logos, graphics with text> | <Translated / Left in Japanese> |
| <Name entry> | <Translated / Japanese kana only> |
| <Songs, voiced lines, credits roll> | <Left in Japanese> |

Known issues: <none known / see [Issues](../../issues)>.

## What's here

| Path | What it is |
|---|---|
| `script/` | Every text block: original Japanese and English. Translation fixes go here. |
| `glossary.md` | Binding names, terms and style rules. |
| `tools/` | Python build chain: extract, insert, lint, release. |
| `tests/` | pytest suite (ROM-dependent tests skip when the ROM is absent). |
| `docs/re/` | Reverse-engineering notes. |
| `docs/decisions.md`, `docs/status.md`, `docs/status.json` | Rulings with their reasons; current progress and open bugs; each phase's check and whether it passed. |
| `docs/fonts.md` | Fonts used and their licences. |
| `AGENTS.md` | Instructions for coding agents (`CLAUDE.md` points to it). |
| `.codex/agents/`, `.opencode/agents/` | Subagent types (translator, reviewer, visual QA, playtester, graphics) for Codex and opencode; Claude Code gets them from the plugin. |

## Rebuild the Japanese disc

The current build reproduces the Japanese disc unchanged. It needs Python 3.12+, Windows x64,
and your own dump of the Japanese game. Extract the [mkpsxiso v2.30 Windows tools](https://github.com/Lameguy64/mkpsxiso/releases/download/v2.30/mkpsxiso-2.30-win64.zip)
into `tools/mkpsxiso/` so both executables are under `tools/mkpsxiso/mkpsxiso-2.30-win64/`.

```sh
git clone https://github.com/mtlgames/nemuru-mayu-en
cd nemuru-mayu-en
# install the disc tools as described above
# copy your dump to: rom/Nemuru Mayu (Japan).bin and rom/Nemuru Mayu (Japan).cue
#   (.bin: 744523248 bytes, SHA-1 b6f8973e3e8cb5e9ce616044ea5f2bd7238ebef6; the build refuses any other dump)
python -X utf8 tools/build.py --identity               # compare a temporary rebuild with the original
python -X utf8 tools/build.py                          # -> build/nemuru_en.bin + .cue
python -X utf8 tools/check.py                          # fast tests (requires pytest)
```

## Support

If you enjoy this translation, you can support my work on Ko-fi:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/minhnhattonthat)

## Licence

Tools and English translation: MIT. The original Japanese text in `script/` is Asmik Ace Entertainment's and is included
only so the translation can be checked against it. Nemuru Mayu is (c) Asmik Ace Entertainment; this project is not
affiliated with them. Do not share patched discs.

The translation was made with extensive AI assistance (Claude by Anthropic). Corrections are very welcome.
