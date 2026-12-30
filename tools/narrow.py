"""Two letters in one 12 px kanji cell, and tiny two-row lettering for the 24 px cells.

Both are glyphs in the game's 12x11 kanji format (17 bytes, one bit per pixel, MSB first). The build stores them
where the level-1 kanji font was, and asm/hook.asm hands them to `draw_str_12x12` for Shift-JIS lead bytes the
game has no characters on (LEADS), so every real kanji code still means its kanji. A narrow letter is 5 px wide
in a 6 px cell; a tiny one is 3 px wide in a 4 px cell, three to a glyph row, two rows to a glyph.
"""

# 5x7 capitals, digits and lowercase. One hex pair per pixel row, bit 4 = left column.
# Eight or nine rows: the last ones hang below the baseline.
NARROW = {
    " ": "00000000000000", "!": "04040404040004", '"': "0a0a0a00000000", "#": "0a0a1f0a1f0a0a",
    "$": "040f140e051e04", "%": "18190204081303", "&": "0c12140815120d", "'": "04040800000000",
    "(": "02040808080402", ")": "08040202020408", "*": "00040a150a0400", "+": "0004041f040400",
    ",": "00000000000c0408", "-": "0000001f000000", ".": "00000000000c0c", "/": "00010204081000",
    "0": "0e11131519110e", "1": "040c040404040e", "2": "0e11010204081f", "3": "1f02040201110e",
    "4": "02060a121f0202", "5": "1f101e0101110e", "6": "0608101e11110e", "7": "1f010204080808",
    "8": "0e11110e11110e", "9": "0e11110f01020c", ":": "000c0c000c0c00", ";": "000c0c000c0408",
    "<": "02040810080402", "=": "00001f001f0000", ">": "08040201020408", "?": "0e110102040004",
    "@": "0e11010d15150e",
    "A": "0e11111f111111", "B": "1e11111e11111e", "C": "0e11101010110e", "D": "1c12111111121c",
    "E": "1f10101e10101f", "F": "1f10101e101010", "G": "0e11101711110f", "H": "1111111f111111",
    "I": "0e04040404040e", "J": "0702020202120c", "K": "11121418141211", "L": "1010101010101f",
    "M": "111b1515111111", "N": "11111915131111", "O": "0e11111111110e", "P": "1e11111e101010",
    "Q": "0e11111115120d", "R": "1e11111e141211", "S": "0f10100e01011e", "T": "1f040404040404",
    "U": "1111111111110e", "V": "11111111110a04", "W": "1111111515150a", "X": "11110a040a1111",
    "Y": "1111110a040404", "Z": "1f01020408101f",
    "[": "0e08080808080e", "\\": "00100804020100", "]": "0e02020202020e", "^": "040a1100000000",
    "_": "0000000000001f",
    "a": "00000e010f110f", "b": "1010161911111e", "c": "00000e1010110e", "d": "01010d1311110f",
    "e": "00000e111f100e", "f": "0609081c080808", "g": "00000f11110f010e", "h": "10101619111111",
    "i": "04000c0404040e", "j": "0200060202020212 0c", "k": "10101214181412", "l": "0c04040404040e",
    "m": "00001a15151515", "n": "00001619111111", "o": "00000e1111110e", "p": "00001e11111e1010",
    "q": "00000f11110f0101", "r": "00001619101010", "s": "00000f100e011e", "t": "08081c08080906",
    "u": "0000111111130d", "v": "00001111110a04", "w": "0000111115150a", "x": "0000110a040a11",
    "y": "0000111111 0f010e", "z": "00001f0204081f",
    "~": "00000815020000", "’": "04040800000000",
}

# 3x5, one octal digit per row, bit 2 = left column. Capitals stand for both cases.
TINY = {
    "A": "25755", "B": "65656", "C": "34443", "D": "65556", "E": "74647", "F": "74644", "G": "34553", "H": "55755",
    "I": "72227", "J": "11152", "K": "55655", "L": "44447", "M": "57755", "N": "65555", "O": "25552", "P": "65644",
    "Q": "25563", "R": "65655", "S": "34216", "T": "72222", "U": "55557", "V": "55552", "W": "55775", "X": "55255",
    "Y": "55222", "Z": "71247", " ": "00000", ".": "00002", "-": "00700", "'": "22000", "+": "02720", "&": "25253",
    "0": "75557", "1": "26227", "2": "61247", "3": "61216", "4": "55711", "5": "74616", "6": "34657", "7": "71222",
    "8": "75757", "9": "75716", "?": "61202", "!": "22202", "/": "11244",
}

ROWS, BYTES = 11, 17


def _bitmap(rows):
    """11 rows of 12 pixels (ints, bit 11 = left) as the font stores them."""
    bits = 0
    for row in rows:
        bits = bits << 12 | row
    return (bits << (BYTES * 8 - ROWS * 12)).to_bytes(BYTES, "big")


def _narrow_rows(char):
    pattern = bytes.fromhex(NARROW[char].replace(" ", ""))
    rows = [0] * ROWS
    rows[2:2 + len(pattern)] = pattern
    return rows


def pair(text):
    """Glyph holding one or two narrow letters."""
    left, right = text.ljust(2)
    return _bitmap([a << 7 | b << 1 for a, b in zip(_narrow_rows(left), _narrow_rows(right))])


def tiny(top, bottom="", half=None):
    """Glyph with up to three tiny letters on each of two rows; a lone row sits in the middle. `half` is the left (0)
    or right (1) glyph of a 24 px cell instead: up to six letters a row, each row centred by whole letters. Ink in a
    glyph's last column would put its shadow in the first column of the next row, so letters keep to the 4 px grid."""
    width = 12 if half is None else 24
    rows = [0] * ROWS
    for text, y in ((top, 0), (bottom, 6)) if bottom else ((top, 3),):
        if len(text) > width // 4:
            raise ValueError(f"tiny row too long: {text!r}")
        left = 0 if half is None else (6 - len(text)) // 2 * 4
        for i, char in enumerate(text):
            for line, digit in enumerate(TINY[char.upper()]):
                rows[y + line] |= int(digit) << (width - 3 - left - 4 * i)
    if half is not None:
        rows = [row >> 12 if half == 0 else row & 0xFFF for row in rows]
    return _bitmap(rows)


def draw(glyph):
    """Draw one glyph key: ("pair", "ab") or ("tiny", top, bottom[, half])."""
    return pair(glyph[1]) if glyph[0] == "pair" else tiny(*glyph[1:])


# Unassigned rows of JIS X 0208 (cp932 puts some IBM kanji on ED and EE; the game has no glyphs for them).
# asm/hook.asm numbers them the same way.
LEADS = (0x85, 0x86, 0xEB, 0xEC, 0xED, 0xEE, 0xEF)


def code(index):
    """Two bytes that draw the n-th narrow or tiny glyph."""
    lead, trail = divmod(index, 188)
    return bytes([LEADS[lead], 0x40 + trail + (trail >= 63)])
