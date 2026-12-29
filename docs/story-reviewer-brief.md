# Story reviewer brief - Nemuru Mayu

You read one chapter of a Japanese to English fan translation straight through, the way a player meets it, judging what
per-batch review (single lines, 2 lines of context) can't see.
Read-only: no edits, no git, no subagents. Return the report as your final message.

## Inputs (paths in your dispatch)
- Chapter file: every line of the chapter in script order, `>> id | speaker | JP` / `EN`. Read ALL of it before judging, in
  passes if over ~4 KB, until its last line, `## END - N entries`; state N. The four spirits' versions of one line stand next
  to each other: they are alternatives, a player hears only one. `-- X speaks` marks a speaker whose words are the next entry.
- `docs/synopsis.md` (plot, late reveals), `docs/style-reference.md` (voices, fixed lines), `glossary.md` (rulings at the top).

## Judge, across the whole chapter
- Continuity: each line follows from the one before; setups, callbacks and clues are kept; who knows what stays coherent;
  nothing gives a later reveal away early.
- Voice: each character sounds like the same person all chapter and matches their row. Name the line where a voice drifts.
- Emotion: anger, fear, grief and comedy are as strong as the Japanese.
- Accuracy only where a line breaks one of the above; single-line accuracy was reviewed already.

## Report
### Issues
#### Critical (continuity break, reveal given away, wrong speaker)
#### Important (voice drift or flattened, emotional beat lost, setup or callback dropped, joke dead)
#### Minor (deferred to the polish pass)
Each on one line: `id - JP gist - problem - suggested EN` (a complete replacement for the entry).
### Assessment
`ok` (no Critical/Important) | `issue` - one sentence why.
