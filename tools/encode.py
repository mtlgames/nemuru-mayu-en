"""Turn composed English into the bytes the game draws, and allot kanji slots to the narrow and tiny letters."""
import re

import extract
import layout
import narrow

CODEC = extract.codec()
FULL = {c: chr(c + 0xFEE0) for c in range(33, 127)} | {32: "　"}


class Glyphs:
    """Every distinct narrow pair or tiny glyph gets one kanji slot, in order of first use."""

    def __init__(self):
        self.index = {}

    def code(self, key):
        return narrow.code(self.index.setdefault(key, len(self.index)))

    def bitmaps(self):
        return b"".join(narrow.draw(key) for key in self.index)


def split(text):
    """[(is_control, piece)] of a composed string."""
    out, last = [], 0
    for m in layout.TOKEN.finditer(text):
        if m.start() > last:
            out.append((False, text[last:m.start()]))
        out.append((True, m[0]))
        last = m.end()
    if last < len(text):
        out.append((False, text[last:]))
    return out


def english(row):
    """True when the row is rewritten at all."""
    return not row.get("data") and bool(row["en"] or layout.parts(row)["name"])


def composed(row):
    if row["id"] in layout.FULL_WIDTH:
        return row["jp"]
    text = layout.compose(row)
    text = text.replace("{half}", "").replace("{full}", "")
    if row["id"] in layout.JOINED:
        text = " " + text
    # The memory card's own title field: the BIOS reads two-byte characters only.
    if layout.group(row) == "card":
        text = text.translate(FULL)
    return text


def style(row):
    g = layout.group(row)
    if g in layout.MICRO:
        return "tiny"
    if row["id"] in layout.JOINED:
        return layout.JOINED[row["id"]]
    return "narrow" if layout.is_narrow(row) else "plain"


def _narrow_bytes(text, glyphs):
    """Two letters to a cell. A two-byte symbol (a note, an arrow) keeps its own cell."""
    out, run = bytearray(), ""

    def flush():
        nonlocal run
        for i in range(0, len(run), 2):
            out.extend(glyphs.code(("pair", run[i:i+2].ljust(2))))
        run = ""

    for char in text:
        if char in narrow.NARROW:
            run += char
        else:
            flush()
            out += CODEC.encode(char)
    flush()
    return bytes(out)


def _tiny_cell(top, bottom, glyphs, short=False):
    """The two glyphs of one 24 px cell, or with `short` a single one for words of up to three letters."""
    top, bottom = top.strip(), bottom.strip()
    if len(top) > 6 or len(bottom) > 6:
        raise ValueError(f"tiny cell too long: {top!r} {bottom!r}")
    if short and len(top) <= 3 and len(bottom) <= 3:
        return glyphs.code(("tiny", top, bottom))
    return glyphs.code(("tiny", top, bottom, 0)) + glyphs.code(("tiny", top, bottom, 1))


def tiny_bytes(row, text, glyphs):
    lines = text.split("{br}")
    if layout.group(row) == "stat" and row["max"] >= 6:
        # Three kanji or more: 6 px letters fit, and a cell left out would show stale video memory in its sprite.
        label = " ".join(lines)
        if len(label) > row["max"]:
            raise ValueError(f"{row['id']}: longer than the original's cells: {label!r}")
        if row["jp"] == "累計値":  # right after "ＩＰ"
            label = label.rjust(row["max"])
        return _narrow_bytes(label.ljust(row["max"]), glyphs)
    if row["id"] in layout.PACK:  # one word per cell, cells sliced every four bytes
        cells = [_tiny_cell(word, "", glyphs, short=True) for word in lines]
        if any(len(cell) != 4 for cell in cells[:-1]):  # the last may be short: another label can follow it
            raise ValueError(f"{row['id']}: a word of three letters or fewer shifts the cells after it: {text!r}")
        return b"".join(cells)
    if len(lines) > 2 or any(layout.TOKEN.search(x) for x in lines):
        raise ValueError(f"{row['id']}: not a tiny cell: {text!r}")
    return _tiny_cell(lines[0], lines[1] if len(lines) > 1 else "", glyphs, short=row["max"] < 4)


def encode(row, glyphs, pack=None):
    """The row's message without its NUL. `pack` swaps dictionary words into a plain text piece."""
    text, kind = composed(row), style(row)
    if kind == "tiny":
        return tiny_bytes(row, text, glyphs)
    out = bytearray()
    for control, piece in split(text):
        if control:
            out += CODEC.encode(piece)
        elif kind == "narrow":
            out += _narrow_bytes(piece, glyphs)
        elif pack:
            out += pack(piece)
        else:
            out += CODEC.encode(piece)
    return bytes(out)
