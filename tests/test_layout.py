"""The string the build encodes: envelope, speaker label, centring."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import batches  # noqa: E402
import layout  # noqa: E402


@pytest.fixture(scope="module")
def script():
    return batches.index()


def test_pads_only_where_the_japanese_does(script):
    frame = script["map_5413B7"]
    lines = layout.compose(frame).split("{press}")[0].split("{br}")
    assert lines[0].endswith("Picture Frame:")
    left = [len(x) - len(x.lstrip()) for x in lines[1:]]
    assert all(abs(2 * n + len(x.strip()) - 28) <= 1 for n, x in zip(left, lines[1:]))
    centred = [r for r in script.values() if r["en"] and layout.is_centred(r)]
    assert {r["en"].split("\\n")[0].split("!")[0] for r in centred} >= {"Warning", "Sword King Realm"}
    assert not layout.is_centred(script["map_1D6DCD"])


def test_speaker_corrections(script):
    assert layout.compose(script["map_1D6DCD"]).startswith("{color:02}Tayalfour:")
    for key in layout.speaker_fixes():
        name = layout.parts(script[key])["name"]
        assert layout.speaker(script[key], name) != layout.speakers()[name], key


def test_no_japanese_is_composed(script):
    """Checked on the string the build encodes, so a row the translation checks skip can't stay Japanese unseen."""
    left = [k for k, r in script.items() if "data" not in r and batches.JAPANESE.search(layout.compose(r))]
    assert left == []


def test_save_slot_labels(script):
    """The default hero and the last floor name lie apart from the other names in the EXE."""
    for key, group, english in (("exe_0624BC", "hero", "Cursed One"), ("exe_06C3E8", "area", "Hall of Mirrors")):
        assert (layout.group(script[key]), layout.compose(script[key])) == (group, english)
        assert layout.width(english, script[key]) <= layout.limits(script[key])[0]


def test_envelope_is_kept(script):
    """Colours, waits and page ends around the text come from the Japanese."""
    for row in script.values():
        if row["en"] and layout.group(row) == "dialogue":
            text, p = layout.compose(row), layout.parts(row)
            assert text.startswith(p["lead"].replace("　", "").replace(" ", "")), row["id"]
            assert text.endswith(p["tail"].replace("　", "").replace(" ", "")), row["id"]
