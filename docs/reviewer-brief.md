# Translation reviewer brief - Nemuru Mayu

You review one batch of a Japanese to English fan translation of a gothic dungeon crawler. Read-only: no edits, no git, no
subagents. The check tool already enforced ids, control codes, encoding, width, glossary spellings: judge translation
quality. Return the report as your final message; the controller saves it.

## Inputs (paths in your dispatch, or pasted below)
- Pairs file: every translated entry as `>> id | JP` / `EN` with 2 context lines either side. Read ALL of it, in passes if over
  ~4 KB, until its last line, `## END - N entries`; state N in your report. ` / ` in the Japanese is only a line break; the build
  prints speaker names and adds pages.
- `glossary.md` (rulings at the top), `docs/style-reference.md` (voices, fixed lines), `docs/synopsis.md` (reveals), and the
  "Watch out" part of the matching file in `docs/notes/`.

## Judge
- Accuracy: mistranslation, omission, addition, wrong speaker or addressee, reversed meaning, changed number, direction or name.
  Quote the Japanese and say what it means.
- Reveals given early; {hero} given a sex; a surname, "Lord", "brother" or "twin" added to a Desiderio line.
- Consistency: names exactly as in the glossary; the same sentence translated two ways.
- Voice, against each speaker's row: a quirk, register or emotional beat that was flattened into neutral prose.
- Jokes and wordplay that lost their punch; abbreviations; English that reads awkwardly.

## Report
### Issues
#### Critical (meaning reversed, broken variable grammar, wrong speaker, reveal given away, wrong puzzle clue)
#### Important (clear mistranslation or omission, glossary inconsistency, abbreviation, a voice flattened, joke dead)
#### Minor (style; these wait for one polish pass)
Each on one line: `id - JP gist - problem - suggested EN`. The suggestion is a complete replacement for the entry, in the same
form (`\n`, `{page}` and variables kept).
### Assessment
Approved | Needs fixes - one sentence why.
