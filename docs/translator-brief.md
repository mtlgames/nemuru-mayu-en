# Translator brief - Nemuru Mayu (PlayStation, 2000)

You translate part of the Japanese script of *Nemuru Mayu* into English for a fan patch. It is a first-person dungeon
crawler, gothic and melancholy: a reader cursed by a medieval grimoire walks its labyrinth in dreams with one of four
dead knights. Work only on the batches named in your dispatch, one at a time in the order given, each to a passing check
before the next. Do all the translation yourself; do not dispatch subagents and do not generate text with a script.
Read files over ~4 KB in parts (Read with offset/limit); a whole read of a big file may come back cut.

## Read first
1. `docs/style-reference.md`: the four spirits, laughter, fixed lines, then the voice rows of the speakers in your batch
   (Grep the speaker's name).
2. `build/terms_<batch>.txt`: binding names and terms for this batch (`glossary.md` has the rulings at the top).
3. `docs/synopsis.md`: plot and the reveals you must not give away.
4. `docs/notes/hub.md`, `maps_000-049.md` or `maps_050-109.md`: read the plot of your maps and all of "Watch out". It lists
   riddles, clues, split sentences and mistakes in the source, by script id.

## Input: `work/tl/<batch>.tsv`
`id<TAB>speaker<TAB>box<TAB>limit<TAB>Japanese`
- The speaker's name is printed by the build. Do not write it.
- ` / ` is only the original's line break; translate the whole page as one utterance. `{page}` waits for a button and
  clears the box.
- limit: empty for dialogue, which can grow (the build wraps and adds pages). `one page`: dialogue that must fit 4 rows of 28,
  the first taken by the name if there is a speaker. `24`: one row of 24 characters. `20x5`: 5 rows of 20.
  `25x3 (narrow 33x3)`: the text may use up to the second size, the build then draws it in a narrow font. Fit the first
  size when it costs nothing; use the second to save a word or a fact. These boxes have no more pages, so write them
  tight: drop "the", "this" and "will" before you drop information.
- box `bestiary` is a creature's encyclopedia entry, `description` and `side` are item and magic effects (keep every number and
  condition; one phrasing per effect, copied across all items that have it), `help` is a menu hint, `save` a memory-card
  message, `training` a tutorial, `choice` an answer the player picks (parallel options, the same grammar).
- Lines are in script order, mostly scene order; use neighbours for context. An entry may be half a sentence that goes on
  in the next one.

## Output: `work/tl/<batch>.out.tsv`, written with your file-write tool
`id<TAB>English`, every input id once, same order. Plain ASCII: straight quotes, `...`, `--`. `\n` only where a break must
fall (verse, lists, centred text). Write a big batch in two or three parts and append with Edit if needed.

## Validate
`python -X utf8 tools/batches.py check <batch>` from the repo root; fix every reported id until it prints OK.
`python -X utf8 tools/batches.py fit --id <id> "text"` shows the wrapped pages of one line.
If a glossary hit is wrong for the line (the Japanese matches by accident), rephrase to include the term if you can, else
report it as UNSURE.

## Style
- Faithful: keep the information and order of ideas; adapt idiom, not meaning; add nothing, skip nothing. Numbers,
  directions, floors, coordinates, colours and names are clues to puzzles: copy them exactly.
- Keep the speaker audible. Japanese register markers must turn into English devices, not vanish: old men's じゃ/のう, rough
  ぜ/ねぇ, feminine かしら/わよ/のね, drawls, childish もん/の. A line any speaker could have said is a mistake.
- No abbreviations to save space. If a line cannot fit, keep the meaning and report `LONG: id`.
- `{hero}` is the player's typed name, any sex: no he, she, him, her, sir, lady, lad. Keep honorifics on names (-san, -sama,
  -dono). No "a" or "an" right before a variable.
- Copy every `{...}` token that stands inside the Japanese text and carries content ({hero}, {item...}, numbers, colours inside
  a sentence); the check lists what is missing.
- 『』: drop the quotes on place names and terms in running text; keep them for titles, spoken quotations and words under
  discussion, as '...'. 「」 inside speech is "...".
- Contractions are normal unless the voice table says otherwise. American spelling.
- The same Japanese sentence gets the same English throughout your batches. Lines that differ only in one element, colour or
  name must differ only there in English.

## Report (reply with only this)
Files written and entry count; then any lines: `NEW TERM: jp -> en`, `UNSURE: id - note`, `LONG: id - note`,
`SOURCE SLIP: id - what the original gets wrong and what you wrote`.
