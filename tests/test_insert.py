"""The pieces text insertion rests on: dictionary words expand back to the text, narrow glyphs get distinct codes."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import dictionary  # noqa: E402
import keyboard  # noqa: E402
import narrow  # noqa: E402

PIECES = ["The Sealing King waits.", "The Sealing King sleeps...", "Sealing magic, sealing spell."] * 9


def expand(raw, words):
    out, i = bytearray(), 0
    while i < len(raw):
        if raw[i] in dictionary.CODES:
            out += words[dictionary.CODES.index(raw[i]) * 255 + raw[i + 1] - 1].encode("cp932")
            i += 2
        else:
            out.append(raw[i])
            i += 1
    return out.decode("cp932")


def test_dictionary_roundtrip():
    words = dictionary.build(PIECES)
    pack = dictionary.Packer(words)
    assert words and len(words) <= dictionary.SIZE
    for piece in [*PIECES, "Ｆｕｌｌ width stays", "a"]:
        raw = pack(piece)
        assert 0 not in raw and len(raw) <= len(piece.encode("cp932")) and expand(raw, words) == piece


def test_narrow_codes_keep_clear_of_the_games_characters():
    """Two-byte codes to the game (lead 81-9F or E0-FC) that no kana, symbol or kanji of its fonts uses."""
    codes = [narrow.code(n) for n in range(188 * len(narrow.LEADS))]
    assert len(set(codes)) == len(codes) and codes[0] == bytes.fromhex("8540")
    assert all(lead in (0x85, 0x86) or 0xEB <= lead <= 0xEF for lead, _ in codes)
    assert all(0x40 <= trail <= 0xFC and trail != 0x7F for _, trail in codes)


def test_narrow_glyphs_fit_the_font_slot():
    assert len(narrow.pair("Ab")) == len(narrow.tiny("ABC", "DE")) == 17
    with pytest.raises(ValueError):
        narrow.tiny("ABCD")


def test_keyboard_pages():
    assert all(len(keyboard.page(rows)) == 100 for rows in keyboard.PAGES)
    assert all(rows[4].endswith("　　") for rows in keyboard.PAGES)  # under the END button
