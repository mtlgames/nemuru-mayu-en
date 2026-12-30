# Decisions

The user's rulings on scope, style and trade-offs, newest last. Read before asking the user anything; if a later
decision replaces one, mark the old one "replaced by D<n>" instead of deleting it. Binding term spellings live in
`glossary.md`; this file holds the why.

D1 to D8 come from the owner's standing answers in the harness prompt, given before the project started.

| # | Date | Question | Options offered | Decision and reason |
|---|---|---|---|---|
| D1 | 2026-12-29 | Honorifics and name order | keep (-san), drop; JP or Western order | Keep honorifics; Western order (given name first). |
| D2 | 2026-12-29 | Romanization source for names | official art, earlier patch, Hepburn | Official English names where they exist, else an earlier fan patch, else Hepburn without macrons. |
| D3 | 2026-12-29 | Credits | stay Japanese, translate | English. |
| D4 | 2026-12-29 | Abbreviations | engine work first (default), abbreviate | Skill default, not asked: engine work first, abbreviate only as a flagged last resort. |
| D5 | 2026-12-29 | Graphics text left in Japanese | none (default), list | Translate all of it (titles, menus, banners, cards). Leave the original Japanese logo only if it has no official English version. |
| D6 | 2026-12-29 | Specs and plans | need approval, pre-approved | Pre-approved; go through every checkpoint without asking. |
| D7 | 2026-12-29 | Existing saves or savestates | provide, none | None provided; build the debug tool as usual. |
| D8 | 2026-12-29 | Review agent | claude, codex, opencode, antigravity | codex, run through the skill's `review_agent.py`. |
| D9 | 2026-12-29 | Publishing | release and visibility | Never run `gh release create` or change the repo's visibility. The run ends at a built and verified release zip. Replaced by D35 for v1.0. |

Taken by the agent under D6 (pre-approved) during phase 6; the owner can overrule any of them.

| # | Date | Question | Options | Decision and reason |
|---|---|---|---|---|
| D10 | 2026-12-29 | 魔界 / 魂の世界 / 楽園 | one word for all, three words | Three words: the Makai, World of Souls, Eden. Dakuro points out that Laurence never says "the Makai", so the difference is a clue. "Eden" is short enough for floor names and carries the garden of flower people. |
| D11 | 2026-12-29 | 封印王 | Seal King, Sealing King, King of Seals | The Sealing King. "Seal King" reads as the animal. |
| D12 | 2026-12-29 | Text too long for one-row fields | abbreviate, narrow font, move windows | Narrow font: two 6 px letters share one 12 px glyph cell of an unused kanji, so 120 px holds 20 letters. Stat and category cells (24 px) get two tiny rows of 6 letters the same way. No abbreviations, no code change. Built in phase 7. |
| D13 | 2026-12-29 | Mock-Italian monster names (ウメボ, カーレッキ) | romanise, translate plainly, remake the pun | Remake the pun in English (Prunello, Deadwoodo). A romanised "Umebo" says nothing to the reader. |
| D14 | 2026-12-29 | 妖猫シット | Shitto, Envie, Envy | Demon Cat Envy. The name is 嫉妬 "envy" and stands beside the Envy Door. |
| D15 | 2026-12-29 | Numbered monks (イゾレー, デゼルイト) | romanise, stem plus number | Stem plus English number (Isoltwo, Desereight): clues in the text point at the number. |
| D16 | 2026-12-29 | LP, IP, DC, WP | spell out, keep | Keep: the Japanese prints the same letters. Spelled out where the Japanese spells them out. |
| D17 | 2026-12-29 | Romeo's Italian with a bracketed Japanese gloss | keep both, drop the gloss | Italian only. "Grazie!" needs no gloss in English. Exception (2026-12-30): Azul's "Non e' niente..." keeps "(It's nothing...)", since the scene turns on its meaning and a reader can't guess it. |
| D18 | 2026-12-29 | Slips in the original (wrong floor or speaker name) | copy, correct | Correct them where the intent is certain; listed in `docs/notes/`. |
| D19 | 2026-12-29 | 魔人 / 魔物 / 魔精霊 | demon for all, three words | Fiend, monster, Demon Spirit: the four fiends are a separate rank and the summit bargains hang on it. |
| D20 | 2026-12-29 | 細菌 (ailment, rings) | Bacteria, Virus | Virus: "Bacteria" does not fit the six-letter cell, and every place uses one word. |
| D21 | 2026-12-29 | Prologue captions with no code reference | leave, redraw | Redrawn all the same, so no Japanese is left in the file if they do show. |
| D22 | 2026-12-29 | Text burned into the opening movie | subtitles under the Japanese, replace | Replace: the disc holds the same movie without text, so the English is drawn in the colour the Japanese had, frame by frame. The movie has no speech, so no subtitles. |
| D23 | 2026-12-29 | Contest-winner credits: names without readings | leave in Japanese, likeliest reading | Likeliest reading; doubtful ones listed in `docs/notes/credits.md`. |
| D24 | 2026-12-29 | Reviewers' suggestions not taken | silent, ledger | `docs/notes/review-rulings.tsv` gives the reason for each; `tools/review.py open` fails on any without one. |
| D25 | 2026-12-30 | è in Romeo's, Azul's and Laurence's Italian (the font has no accents) | reword, add a glyph, apostrophe | "Non e' niente", "Non c'e' male": the usual Italian way to type it without accents. A real è can replace it if phase 7 adds the glyph. |
| D26 | 2026-12-30 | English longer than the map script's fixed slots and the EXE's free space | shorten lines, grow the map file, engine codes | Engine codes (`docs/re/insertion.md`): a dictionary and an out-of-line jump, so no line is cut to fit. Three menu lines nothing points at were reworded instead. |
| D27 | 2026-12-30 | Name entry for English players | leave hiragana first, add a tab, replace the first tab | The first tab's two pages hold capitals and small letters (full-width, as names are 2-byte). Hiragana is no longer offered; the katakana and kanji tabs stay. |
| D29 | 2026-12-30 | Kanji in the name entry (their glyph table now holds the English data) | remove the tab, move the data, draw from the BIOS font | Agent's call: BIOS font shrunk to 12x11. All 2,965 stay selectable and saved names still show. Dense kanji look muddier than the game's own; the owner can overrule. |
| D30 | 2026-12-30 | Room for `{hero}` when wrapping | default name (80 px), longest accepted name (140 px) | Longest, so no name pushes a line out of the box. |
| D31 | 2026-12-30 | Full titles on the save summary (up to 27 characters in a 128 px row) | abbreviate, smaller font, widen the panel, two lines | Agent's call: narrow letters, and a second line for the ability when the line is still too long. Full glossary names, no panel change. An over-long saved name shows "Cursed One" in narrow letters. |
| D32 | 2026-12-30 | Save title in the console's card manager: the game writes the hero's name at its byte 9, so 8 bytes are free (眠ル繭１) | "Nemuru 1" in one-byte letters, move the name in the save format, four full-width letters | Agent's call, open to the user: "Ｍａｙｕ" on all four saves (the number does not fit). One-byte letters could not be proved to show in the console's own card screen; moving the name would make Japanese saves lose it on the load screen. |
| D33 | 2026-12-30 | Labyrinth notices joining a name and a word in 26 bytes | shorten names, longer buffer, narrow second word | Full names; the second word is "GET" (as in the game's own "LP GET"), or narrow: "Start", "End", "Lost!", "Lost", "Added". |
| D34 | 2026-12-30 | Doll screen name, "闘神のドール" in 72 px and 16 bytes | "War God Doll", widen the sprite | "War God's Doll" whole: narrow letters in a sprite 108 px wide, the frame has room. |
| D28 | 2026-12-30 | Dungeon plaque: the frame is narrow at its waist | abbreviate, redraw the frame, reorder | "LABYRINTH / OF / IZIMU": the long words go in the wide bands, no code or frame change. |
| D35 | 2026-12-31 | Publishing v1.0 | - | The owner asked to publish, then clean up: repo public, GitHub release v1.0. Later releases still need the owner's word. |
