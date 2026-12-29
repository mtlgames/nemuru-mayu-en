"""Fast invariants for the diagnostic overlay and VM patches."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import latin  # noqa: E402
import marker  # noqa: E402
import windows  # noqa: E402


def test_font_bounds():
    exe = bytearray([0xAA]) * (latin.BASE + 256*12)
    latin.install(exe)
    assert set("abcdefghijklmnopqrstuvwxyz") <= latin.GLYPHS.keys()
    for c in range(256):
        slot = exe[latin.BASE+c*12:latin.BASE+(c+1)*12]
        if chr(c) in latin.GLYPHS:
            assert any(slot) and not slot[-1] and all(b % 2 == 0 for b in slot)
        else:
            assert slot == b"\xaa"*12


def test_vm_padding_and_names():
    r = dict(id="test", jp="{color:00}{hero}です。{br}こんにちは！{press}{clear}", command=20)
    raw, lines = marker.marker(r, "A1", 12)
    assert raw.startswith(b"\x10\x00\x08A1" + b"\x1a"*4 + b"\x05")
    assert raw.endswith(b"\x03\x06")
    assert lines[0] == "W"*10 + "A1"
    assert len(lines[1]) == 12


def test_save_composition_and_packed_fields():
    raw, _ = marker.marker(dict(id="game_000024", jp="{half}［{full}"), "[", 1)
    assert raw == b"["
    r = dict(id="center_054692", jp="理解記憶認識応用想像集中器用速さ適応")
    raw, fields = marker.marker(r, "01", 3)
    assert len(fields) == 9 and raw == b"010011012013014015016017018"


def test_jump_targets_remain_at_original_offsets():
    rows = json.loads((ROOT/"script/center.json").read_text(encoding="utf8"))
    r, = [row for row in rows if "jumps" in row]
    raw, _ = marker.marker(r, "ABC", 28)
    assert len(raw) == r["size"]-1
    for start, end in r["jumps"]:
        assert raw[start] == 0x16
        assert start + int.from_bytes(raw[start+1:start+3], "little", signed=True) == end
        assert raw[end] in (0x16, 0x1A)


def test_choice_columns_fit_full_and_half_cells():
    budgets = windows.budgets()
    for split in (4, 7, 9):
        left, right = [budgets[f"choice{split}{side}"][0] for side in "LR"]
        assert 0 <= split*12 - left*8 < 8
        assert 0 <= (19-split)*12 - right*8 < 8
