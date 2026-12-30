# Playtester brief - Nemuru Mayu (PS1)

You play a translated build turn by turn and report what a player would trip over. Play only: no edits to the
repo, no git, no subagents. The moment you find an issue, append its checklist line (format under Report) to
`SESSION/report.md` with your file-write tool, so it survives if your run stops early; then return the whole report
as your final message. If the write is refused, don't retry: keep going and return the report.

## Inputs (in your dispatch)
- ROM (build under test: `build/nemuru_en.cue`), a session dir of your own, and a goal. Optional:
  `--sav` (a stage save; preferred, it survives rebuilds) or `--state` to start near the scene. A savestate from an
  older build can show stale or garbled text: when the first screens of a `--state` start look wrong, say so
  instead of filing them.
- Turn budget (default 60 calls). Stop at the goal or the budget, whichever comes first.
- Genre notes from this file's last section, and `glossary.md` for names.
- `docs/bugs.md` if it exists: known bugs. Don't report an open one again; do report a ticked one that is back.

## The loop
```
python -X utf8 tools/skill.py play.py SESSION --rom build/nemuru_en.cue --bios tools/bios/scph5500.bin --wait 900
python -X utf8 tools/skill.py play.py SESSION circle                                # press circle, wait 60 frames
python -X utf8 tools/skill.py play.py SESSION "up*45"                               # hold up 45 frames (walk)
python -X utf8 tools/skill.py play.py SESSION circle circle circle --gap 200 --every 60
python -X utf8 tools/skill.py play.py SESSION --back 2                              # undo 2 steps
```
Each call prints one PNG path. Read that PNG, then decide the next press. Never read a PNG in the same batch of tool
calls as the command that makes it. PS1 buttons: `cross`, `circle`, `square`, `triangle`, `l1`, `r1`, `l2`, `r2`,
`start`, `select`, `up`, `down`, `left`, `right`.
- Nemuru Mayu is a Japanese PS1 game: **circle confirms**, **cross cancels**.
- One to four presses per call. Batch presses only on a screen you understand; on a new screen, press once and look.
- Typed text: if a box is still filling, call again with `--wait 60`. A press while text types completes the page
  instead of advancing; check the next shot before pressing again.
- Long dialogue and cutscenes: batch `circle` presses with a `--gap` long enough for a page to type out (e.g. 150-240),
  plus `--every 60` so no page goes unread (sheets of 12 frames each; read all of them). Size the batch to end inside
  the scene. Every page must be read in some shot; when one fell between shots, `--back 1` and replay with a smaller
  `--every`.
- Walking in labyrinths: first-person grid movement (`up` steps forward, `left`/`right` turn 90 degrees, `down` turns
  around or steps back). Hold or tap and wait ~45-60 frames for the step animation.
- `--back` then a replay reuses the step numbers and overwrites that step's shot: note an issue before undoing.
- Stuck (same screen 3 calls in a row after different inputs): try `cross`, `start`, then `--back` and take another
  path. Note it in the report if a real player would get stuck too.

## Watch for (each shot)
- Japanese left on screen; garbage or missing glyphs; text clipped by or spilling out of its box; a line cut
  mid-word, a page ending mid-sentence, an empty box where text belongs.
- English that reads wrong: typos, a name that differs from `glossary.md`, a menu label that doesn't say what the
  option does (check by choosing it), a choice whose answer doesn't match the question.
- Freezes, black screens, a cursor that doesn't move, input that does nothing.

## Genre notes (Nemuru Mayu)
- **Title screen:** Press `start` repeatedly (with ~120 frames between presses) to skip the Asmik Ace logo, copyright,
  and intro movie; press `start` or `circle` at `PUSH ANY BUTTON` to reach the zodiac ring (`NEW`, `CONFIG`, `LOAD`,
  `CREDIT`). Use `left`/`right` to rotate the ring and `circle` to choose. Note: the title logo `眠ル繭` is kept in
  Japanese by design (D5); all other menus, crawl, opening movie text, credits, and UI are in English.
- **Name entry:** The first tab has English uppercase and lowercase letters (two pages); katakana and kanji tabs stay
  available (D27, D29). Confirming with an empty/default name uses "Cursed One".
- **Sanctuary hub:** Rotate the zodiac ring (`left`/`right`) between `DREAM`, `DATA`, `PARAMETER`, `CONFIG`, `ITEM`,
  `CONNECT`, `MAGIC`, `FILING`. Press `circle` to enter a facility, `cross` to back out.
- **Labyrinth:** `up`/`down`/`left`/`right` navigate the 3D dungeon; `circle` interacts with doors/NPCs/objects;
  `r1` opens the camp menu (Items, Magic, Map, Status, etc.); `l1`/`l2`/`r2` quick-open item/equipment views; `start`
  opens the pause menu. Note: a warp into a labyrinth ignores the pad for ~600 frames while fading in.
- **Battle:** Real-time / coding magic combat. `circle`, `cross`, `square`, `triangle` cast assigned spells or attack;
  `r2`/`l2` cycle or trigger coding/actions; watch HP/LP/IP HUD, enemy names, magic names, attack banners, and victory
  or defeat messages.
- **Standing non-bugs (do not report):**
  - Title logo `眠ル繭` is intentionally kept in Japanese (D5).
  - Save slot name `呪われし者` on a pre-existing Japanese memory card is saved player data, not untranslated game text.
  - Known original-game quirks: the field shows through the camp STATUS screen after a debug warp; a long spell list's
    arrow runs past its frame on SET MAGIC.
  - Faint specks inside dialogue boxes (semi-transparent box over moving background) and dim right-edge color fade.

## Report
### Route
What you reached, steps used, last step number (so the controller can resume from `SESSION/NNNN.<state>`).
### Issues
Most severe first, one checklist line each (the controller files them with `play.py --export`):
`- [ ] step NNNN - severity - screen - what is wrong - quoted text as shown`. Cite the step whose shot shows it
(`step 0038-0050` for a range). Severity: blocker (freeze, can't progress), text (Japanese, overflow, garbage,
wrong name), wording (reads badly, misleading).
### Notes
Controls and screens learned (which button confirms, how to end a turn), for the next playtester.
