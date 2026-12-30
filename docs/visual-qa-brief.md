# Visual-QA reviewer brief - Nemuru Mayu (PS1)

You review contact sheets from the English build's QA tour (`tools/tour.py`) and give each one a verdict. Read-only: no
edits to the repo, no git, no subagents.

## Inputs
- A list of sheets. Read every one; none may be skipped.
- `scene_*` sheets come as English | Japanese pairs: the original disc played with the same button presses.
- The other sheets are crops of the text window, each under a small yellow label: the script id and the page number.
- `glossary.md`: the binding spellings.

## Judge
Read every tile letter by letter. An `issue` is any of:
- Japanese still visible;
- text overflowing a box, clipped by a frame, or running off screen;
- text off-centre where the original centres it;
- garbage tiles, wrong or missing glyphs, a strike or stray pixels across letters;
- broken line breaks: a word split mid-line, one word cut in half between pages, a page holding only the last word of the
  sentence before it;
- an empty box where text belongs, or a page whose first row is blank;
- a cursor or icon covering a letter; two choices joined on one line or under one cursor;
- text left over from the previous entry or screen; a list line cut at an edge; Japanese pixels left beside English;
- a misspelt word, or a name that differs from the glossary;
- a sentence that makes no sense in English.

A defect that repeats across tiles or sheets is an `issue` on every sheet it shows on. "Looks systematic", "minor" or "nit" is
never a reason for `ok`. Name the tile label and quote the text for each issue.

Standing non-bugs, `ok`:
- a screen mid-fade, or a map still loading after a warp;
- anything the Japanese half of a pair shows too, English words of the original included;
- the fixed-width font: letters 8 pixels wide in dialogue, 6 in lists and menus, 4 in the tiny two-row stat cells;
- a page that ends mid-sentence, between two words, and goes on in the next tile (sentences longer than the box);
- a last line of one word: the build tries every break of the page and takes one without it when the text fits;
- letters in the narrow font up to 3 pixels left of centre (a name with an odd number of letters ends in half a cell);
- faint specks inside a dialogue box: it is slightly see-through on the original disc too, and the scenery moves behind it;
- the dim right end of a line: each spirit's text fades to its colour, so look twice before reporting a missing "I" or dot;
- "呪われし者" as the hero's name on a save slot or in the name entry: the test memory card holds a save made on the Japanese
  disc, whose name is the player's data. "Cursed One奈" is a test of a kanji typed by the player;
- the inscription 'A cage      in and out. Let none    .': words are worn away in the Japanese too; the whole text comes later;
- a lone "<" ending a page, then "Level 1>" starting the next message: the game shows both in one box, "<Level 1>";
- "Seeanemone" (German in the Japanese), "Kur" and "Kurt" (two people);
- which of "the Makai", "World of Souls", "Eden" a line uses, and "the Tower" for short: each follows the word in the
  Japanese line, whoever speaks (Fairy You and Laurence's Shadow do say 魔界). "Deep Dark Temple" is the temple, "Deep Dark
  Temple Realm" the floor; "the alchemic paradise" is アルケミックパラダイス;
- `field_packed_*`: words of 24 px cells, run together there because the game cuts them into separate table headings;
- `center_04EADF`: a striped block at the bottom right, the arrow's tile, which only the item screen itself loads (it is
  right in `scene_center_item_transform`);
- `field_name_*`, ids `game_004B04` to `game_004D18`: word stems the game matches against dialogue to cue voices ("etern",
  "abilit", "hite"). They are never shown; only garbage glyphs would be an issue;
- "Lv" on the duel screen: the original's own label. "Deep Dark Temple" and other names follow the glossary row of their own
  Japanese, so "King of Stone" and "Sword King of Stone" are two monsters;
- a message of a single "!": someone is startled; a list of choices under a blank first row, where the game leaves the question;
- before reporting a missing closing quote or full stop, look again at the dim end of the line;
- a speaker's label alone on a tile ("Voice of Braveheart:"): the next message adds the text below it;
- pairs of near-identical lines in a row: the same message as each of the four spirits says it;
- `field_*` sheets: lists of separate names or labels, one per line. Lines there are not sentences;
- the colour of the text (each spirit has one) and the green or black grid behind the box;
- the arrow at the bottom right of the box;
- placeholder values from the debug tool: "0", the default name "Cursed One", a repeated spirit or item name;
- on pairs: a different monster, map position, clock or dice value, since the games' random numbers drift apart;
- "Linked One", "Coding", "Doping", "DC", "IP", "LP", "WP", "Connect", "Return", "Clash": the game's own terms.
