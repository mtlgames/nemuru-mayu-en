"""Lines copied between routes: only the names the Japanese changes may change."""
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import batches  # noqa: E402
import route_twins as twins  # noqa: E402

WORDS = {"シリコ": ["Cirico"], "ダクロ": ["Dakuro"], "黒き巨兵": ["Black Colossi", "Black Colossus"],
         "赤き巨兵": ["Red Colossi", "Red Colossus"], "氷寺院": ["Ice Temple"], "炎寺院": ["Fire Temple"]}
PATTERN = re.compile("|".join([twins.COLOR.pattern, *WORDS, twins.NUMBER.pattern]))


def swap(jp_a, en, jp_b):
    (one, old), (two, new) = twins.parse(jp_a, PATTERN), twins.parse(jp_b, PATTERN)
    assert one == two
    return twins.swap({"en": en}, old, new, WORDS)


def test_swaps_names_and_numbers():
    assert swap("『黒き巨兵』を２体", "Beat 2 Black Colossi.", "『赤き巨兵』を３体") == ("Beat 3 Red Colossi.", "")


def test_refuses_what_a_script_cannot_know():
    assert swap("シリコの魂", "his soul: Cirico", "ダクロの魂")[0] is None  # a pronoun may not fit the other spirit
    assert swap("シリコの魂", "the soul", "ダクロの魂")[0] is None  # the name is not in the English


def test_articles():
    assert twins.articles("a Fire Temple", "a Ice Temple") == "an Ice Temple"


@pytest.mark.parametrize("jp, en", [("イズィム", "Izimu"), ("シリコ", "Cirico"), ("ダクロ", "Dakuro"), ("カソア", "Kasoa")])
def test_no_spirit_named_out_of_the_blue(jp, en):
    """A line names a spirit only where its Japanese does, in the text or as the speaker."""
    slips = batches.slips()
    named = [r for r in batches.index().values() if re.search(rf"\b{en}\b", r["en"]) and r["id"] not in slips]
    assert [r["id"] for r in named if jp not in r["jp"].replace("{br}", "")] == []
