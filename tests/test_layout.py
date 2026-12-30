"""The string the build encodes: envelope, speaker label, centring."""
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import batches  # noqa: E402
import layout  # noqa: E402
import windows  # noqa: E402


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


def test_speaker_labels_follow_the_glossary():
    """`batches.py check` reads the message body only, so the labels are held to the same rows here."""
    # both titles do not fit beside "Voice of"
    allowed = {("楽園守護騎士・四天王の声", "楽園守護騎士")}
    wrong = [(jp, en, jps[0]) for jp, en in layout.speakers().items() for jps, ens, avoid in batches.glossary()
             if any(batches.has_term(jp, j) for j in jps)
             and (not any(e.lower() in en.lower() for e in ens) or any(re.search(rf"\b{re.escape(a)}\b", en) for a in avoid))
             and (jp, jps[0]) not in allowed]
    assert wrong == []


def test_tower_speaker_labels(script):
    """One Eden Knight waits on each floor, and Solis is a fiend from the quest to the fight."""
    knight, voice = "Eden Knight, Heavenly King", "Voice of the Heavenly King"
    labels = {"map_5B406D": "Sunlight Fiend's Voice", "map_5B426F": "Sunlight Fiend Solis"}
    for key, row in script.items():
        if (name := layout.parts(row)["name"]) and "四天王" in name:
            labels[key] = voice if name.endswith("の声") else knight
    assert sum(label == knight for label in labels.values()) == 6
    for key, label in labels.items():
        first = layout.compose(script[key]).removeprefix("{color:00}").split("{br}")[0]
        assert first == f"{label}:", key
        assert layout.width(first, script[key]) <= layout.limits(script[key])[0], key


def test_no_japanese_is_composed(script):
    """Checked on the string the build encodes, so a row the translation checks skip can't stay Japanese unseen."""
    left = [k for k, r in script.items() if "data" not in r and batches.JAPANESE.search(layout.compose(r))]
    assert left == []


def test_the_longest_name_fits_every_line(script):
    """The hero can be 140 px wide: the 10-byte default plus five full-width characters. Measured in pixels here,
    apart from layout's cell arithmetic, on the string the build encodes."""
    default = layout.compose(script["exe_0624BC"])
    cells = 10  # the name entry counts two-byte cells, ten at most
    longest = 8 * len(default) + 12 * (cells - len(default) // 2)
    assert longest == windows.HERO_PIXELS == 140

    def pixels(line):
        plain = layout.TOKEN.sub("", line)
        others = sum(windows.reserve(t, {"id": ""}) for t in layout.TOKEN.findall(line) if t != "{hero}")
        return (8 * sum(c < "\x80" for c in plain) + 12 * sum(c >= "\x80" for c in plain)
                + 8 * others + longest * line.count("{hero}"))

    wide, seen = [], 0
    for key, row in script.items():
        if not row["en"] or "{hero}" not in layout.compose(row) or layout.group(row) != "dialogue":
            continue
        limit, rows = layout.limits(row)
        for page in re.split(r"\{clear\}", layout.compose(row)):
            lines = re.split(r"\{br\}", page)
            seen += 1
            if len(lines) > max(rows, len(row["jp"].split("{br}"))) or any(pixels(x) > 8 * limit for x in lines):
                wide.append(key)
    assert seen > 300 and wide == []


def test_every_place_name_fits_the_save_panel(script):
    """Its sprite and the rectangle it clears are 120 px wide."""
    places = [r for r in script.values() if r["en"] and layout.group(r) in ("area", "location")]
    wide = [r["id"] for r in places if len(layout.compose(r)) * (6 if layout.is_narrow(r) else 8) > 120]
    assert len(places) == 96 and wide == []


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
