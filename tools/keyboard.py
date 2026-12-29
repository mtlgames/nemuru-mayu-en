"""The name entry opens on English: the first tab's two pages (hiragana) become capitals and small letters.

Names stay 2-byte characters, so the letters are the full-width ones the game's font already has. Each page is
5 rows of 10 cells; the last two cells of the bottom row are under the END button. Katakana and kanji tabs stay.
"""
from extract import require

COPIES = {9: 0x30E98, 15: 0x58790}  # prolog and center: DAT number -> the first tab's page count
SHARED = ("１２３４５６７８９０", "－・！？’．，＆　　")
PAGES = (("ＡＢＣＤＥＦＧＨＩＪ", "ＫＬＭＮＯＰＱＲＳＴ", "ＵＶＷＸＹＺ　　　　", *SHARED),
         ("ａｂｃｄｅｆｇｈｉｊ", "ｋｌｍｎｏｐｑｒｓｔ", "ｕｖｗｘｙｚ　　　　", *SHARED))


def page(rows):
    raw = "".join(rows).encode("cp932")
    require(len(raw) == 100 and all(len(r) == 10 for r in rows), "a keyboard page is 5 rows of 10 full-width cells")
    return raw


def patch(disc):
    for number, start in COPIES.items():
        require(disc.get(number)[start] == len(PAGES), f"DAT{number:03}: first keyboard tab")
        for i, rows in enumerate(PAGES):
            disc.write(number, start + 1 + 100 * i, page(rows))
    disc.save()
