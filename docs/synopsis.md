# Synopsis - Nemuru Mayu

For translators and reviewers: who is who, what is hidden, and when it comes out. Longer notes with script ids:
`docs/notes/hub.md` (opening, Sanctuary, menus), `docs/notes/maps_000-049.md`, `docs/notes/maps_050-109.md`.
The `scripts:` lines map every script row to a chapter for the story pass (`tools/batches.py chapters`).

# The story

**The past.** Tuscany, 1345, the Black Death. The old alchemist **Laurence Dragone** runs the Dragone Alchemy Workshop. His
daughter **Mashiuru** falls ill. His adopted son, the alchemist **Desiderio Dragone**, makes a grimoire out of his own body:
a world inside a book where she can live for ever. It runs on human souls. Its makers call it Eden, its victims the Makai.
Desiderio Dragone rules it as the **Sealing King**. This is the Grimoire Incident.

The lord of the land, **Desiderio Tigre**, called **Braveheart**, sends four knights to investigate. All four are killed and
sealed inside as Great Spirits: **Izimu** (fire), **Cirico** (light), **Dakuro** (ice), **Kasoa** (dark). Each was brought
there through someone close, who is now an Eden Knight, one of the Four Heavenly Kings: **Rubrum**, Izimu's lover;
**Weiss**, Cirico's father, the White Knight; **Azul**, Dakuro's friend; **Melan**, who thinks Kasoa killed her parents.
Two sorcerers from the East, **You** and **In**, were the first victims; they are the fairies of the Sanctuary.

The two Desiderios are twins. Twins were held to be unlucky, so one baby was to die; Weiss gave him to Laurence instead.
Braveheart loved Mashiuru. He let his own body become the Second Grimoire and lived in it alone for six hundred years; that
book is *Nemuru Mayu*. His soul is the **Mysterious Voice** in a demon mirror.

**The present.** The player, **{hero}**, opens the book and is cursed. {hero} is of the same blood as the twins, the **Linked
One**, and is meant to become the Third Grimoire. Until the curse takes effect {hero} walks the labyrinth in dreams, with a
doll and one of the four spirits, collecting that spirit's soul fragments.

**The labyrinth** (B1 to B19) is the same nineteen floors for each spirit, retold with other names. **The Tower of Dreams**
(1F to 13F) is shared by all routes. At the top Laurence fights for his child, the Sealing King offers a deal, and Mashiuru
begs to be killed with the Overlord Sword. Killing her ends the world and frees the souls.

# Reveals: never earlier than the Japanese

- The Phantom Woman is Mashiuru (B8). Laurence's Shadow belongs to the villain (B8 to B10, plainest on Cirico's route).
- The unnamed message senders (B5) are Rubrum, Weiss, Azul, Melan (named B10 to B15).
- "Desiderio" on B2 seems to be Braveheart alone. That two men have the name comes out on B14 (Cirico's route), in Cirico's
  memories and on Tower 5F. Never add a surname, "Lord", "brother" or "twin". Kasoa wrongly ends by believing that her lord
  is the Sealing King.
- The scorpion of B11 makes {hero} look like the scorpion. Those who attack do not see {hero}. Let the reader work it out.
- The Mysterious Voice is Braveheart (Tower 11F, 12F). The book is his body.
- You and In are freed on Tower 8F and 6F; the "ancient spirit" and the "strange soul" are theirs.
- "Linked One" must stay odd: the characters ask "linked to whom?".
- {hero}'s sex is never stated.

# Chapters

## Opening
scripts: prolog.json

## Sanctuary menus and lessons
scripts: center.json@000000-038E8F

## Memories of Izimu and Cirico
scripts: center.json@038E90-03C3C1

## Memories of Dakuro and Kasoa
scripts: center.json@03C3C2-03F538

## Fairies and endings
scripts: center.json@03F539-042547

## Item, magic and lesson texts
scripts: center.json@042548-0FFFFF exe.json game.json names.json title.json

## Labyrinth services
scripts: dungeon.json evmenu*.json

## Izimu B1
scripts: map_000.json

## Izimu B2 to B7
scripts: map_00[1-6].json

## Izimu B8 to B12
scripts: map_00[7-9].json map_010.json map_011.json

## Izimu B13 to B19
scripts: map_01[2-9].json

## Cirico B1
scripts: map_020.json

## Cirico B2 to B7
scripts: map_02[1-6].json

## Cirico B8 to B12
scripts: map_02[7-9].json map_030.json map_031.json

## Cirico B13 to B19
scripts: map_03[2-9].json

## Dakuro B1
scripts: map_040.json

## Dakuro B2 to B7
scripts: map_04[1-6].json

## Dakuro B8 to B12
scripts: map_04[7-9].json map_050.json map_051.json

## Dakuro B13 to B19
scripts: map_05[2-9].json

## Kasoa B1
scripts: map_060.json

## Kasoa B2 to B7
scripts: map_06[1-6].json

## Kasoa B8 to B12
scripts: map_06[7-9].json map_070.json map_071.json

## Kasoa B13 to B19
scripts: map_07[2-9].json

## Tower 1F to 4F
scripts: map_080.json map_081.json map_09[4-6].json map_082.json map_083.json

## Tower 5F to 9F
scripts: map_08[4-8].json

## Tower 10F to 13F
scripts: map_089.json map_09[0-3].json

## Labyrinth Gate, Tower Passage and Cut-Up Dungeons
scripts: map_097.json map_099.json map_10*.json

## Bestiary and battle names
scripts: lore.json battle.json battle_names.json
