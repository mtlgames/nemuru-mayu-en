# Nemuru Mayu (PS1) English translation

Skill: translate-retro-game (Claude Code: plugin, enabled in .claude/settings.json; other agents: `<SKILL_DIR>/SKILL.md`); `python tools/skill.py` prints its folder. Read its SKILL.md before ROM, text or QA work; never paste a `plugins/cache/<hash>` path. One-time after cloning: `git config core.hooksPath tools/hooks`.

## Commands (run from repo root)
`python -X utf8 tools/skill.py NAME.py ...` runs any skill script from any shell. Lines marked (planned) name the file a later phase writes.
- Setup:    `python -X utf8 tools/doctor_check.py` (phase-0 check: doctor, guard, smoke of the original disc)
- Build:    `python -X utf8 tools/build.py` -> `build/nemuru_en.bin` + `.cue` (checks the dump first). Add `--identity` to verify a clean rebuild without replacing outputs.
- Check:    `python -X utf8 tools/check.py`  (tests + lint; the pre-commit hook runs this)
- Markers:  `python -X utf8 tools/marker.py --check` (diagnostic disc, cold tour, glyph and width tests under `work/qa/marker/`, see `docs/re/markers.md`)
- Smoke:    `python -X utf8 tools/skill.py emu.py build/nemuru_en.cue --out work/qa/smoke --route tools/routes/boot.txt --smoke` (ends on the main menu; original disc: `"rom/Nemuru Mayu (Japan).cue"`)
- Warp:     `python -X utf8 tools/skill.py emu.py "rom/Nemuru Mayu (Japan).cue" --out work/qa/warp --debugger --script tools/debug/warp.lua --var "SCENE='NAME'" --frames 1800 --sheet` (scenes: `tools/debug/scenes.tsv`; never ask the user to play to a scene)
- States:   `python -X utf8 tools/skill.py scene_states.py regen tools/debug/scenes.tsv --rom "rom/Nemuru Mayu (Japan).cue" --warp tools/debug/warp.lua --out work/states --jobs 3 --debugger` (save editor: `tools/debug/save.py`, `tools/debug/make_saves.py`; string viewer: `tools/debug/viewer.lua`)
- Tour:     `python -X utf8 tools/tour.py scenes|maps|texts [NAME ...]`, `scenes --jp`, then `sheets` (every scene, map message and string of the build, `work/qa/sheets/`; re-runs only what a change touched)
- Review:   `python -X utf8 tools/visual_review.py` (codex reads the sheets without a current verdict, brief `docs/visual-qa-brief.md`), then `python -X utf8 tools/phase8_check.py` (smoke, verdicts, text coverage, centring, story pass)
- Release:  `python -X utf8 tools/release.py --version X.Y` (build, full gate, xdelta3 patch + verify + audit + zip; never publish without the user)
- Clean:    `python -X utf8 tools/skill.py clean.py` (published projects: lists rebuildable/downloadable files; `--yes` deletes)

## Paths
- Original disc: `rom/Nemuru Mayu (Japan).bin` + `.cue` (gitignored; SHA-1 in `rom.sha1`, checked by `tools/check_rom.py`). One MODE2/2352 track, boot file `SLPS_025.97`.
- Emulator: this repo's own PCSX-Redux in `tools/pcsx/` (release `qa-3`, https://github.com/mtlgames/pcsx-redux/releases/download/qa-3/pcsx-redux-qa-f22bab49-win64.zip; gitignored; default settings), BIOS `tools/bios/scph5500.bin`. Also `tools/mkpsxiso/` (v2.30), `tools/armips/` (v0.11.0), `tools/xdelta3/` (v3.1.0). Refetch with `tools/skill.py fetch_emu.py pcsx|psx-bios|mkpsxiso|armips|xdelta3`; versions in `tools/*/SOURCE.txt`.
- Savestates: `work/states/`. Proof shots: `work/qa/shots/`; `docs/screenshots/` holds only the 4 project-page images.
- Text: `script/`. Tables: `tbl/`. Glossary: `glossary.md`. RE notes index: `docs/re/README.md`. Fonts and their licences: `docs/fonts.md`.

## Rulings
- Edit source files (.py .lua .asm .tbl .json) only with the file-edit tool; scripts here read and analyse, never `.replace()` and write back.
- Subagents: dispatch the agent types (translator, reviewer, visual-qa, playtester, graphics) shipped by the plugin as `translate-retro-game:<type>` (Claude Code), `.codex/agents/` (Codex) or `.opencode/agents/` (opencode), never general-purpose: their short tool list cuts each agent's start-up context from ~43k to ~9k tokens.
- The user's decisions, with the options and reasons: `docs/decisions.md`. Read it before asking the user anything; add each new ruling there the same session.
- Player bug reports: GitHub issues (`gh issue list --label bug`). Copy the attached save into `work/states/`, reproduce in the emulator, fix, commit with `Fixes #N`, and update `docs/status.md`.

## Status
`docs/status.md`: done, next, open bugs. `docs/status.json`: each phase's check and whether it passed (rules inside); flip `passes` only after its check exits 0. Update both at the end of every session.
