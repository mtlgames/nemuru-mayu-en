"""The translation tools: page layout, the per-line rules, and the word table that cues on dialogue."""
import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import batches  # noqa: E402
import layout  # noqa: E402

BOX = {"id": "map_000000", "box": "dialogue"}


@pytest.fixture(scope="module")
def script():
    return batches.index()


def pages(text, limit=20, first=3, rows=3):
    return layout.paginate(text, limit, first, rows, BOX)


def words(text):
    """The words of an English line without the codes that end a page or a row."""
    return re.sub(r"\{(page|br|press|clear|wait:\w+)\}|\\n", " ", text).split()


def test_pages_hold_every_word():
    text = "He said 'Go away now.' Then he left. \"Why?\" she asked. (Nobody knew.) And so it ended, as such things do."
    got = pages(text)
    assert len(got) > 1
    assert " ".join(line for page in got for line in page) == text
    assert all(len(line) <= 20 and len(page) <= 3 for page in got for line in page)


def test_pages_break_after_sentences():
    got = pages("One two three four five six. Seven eight nine ten eleven twelve thirteen.")
    assert got[0][-1].endswith("six.")


def test_layout_loses_no_text(script):
    """What the build will print is the English, word for word, for every translated line."""
    for row in script.values():
        if row["en"] and row["box"] not in batches.SKIP and not batches.is_keyword(row) and row["id"] not in batches.RAW_JP:
            laid, _, _ = layout.layout(row)
            printed = " ".join(line for page in laid for line in page)
            assert words(printed) == words(row["en"]), row["id"]


def test_keywords_fire(script):
    """game.bin's word table cues on exact text in messages: every word must occur where its Japanese does."""
    table = [r for r in script.values() if batches.is_keyword(r)]
    spoken = [r for r in script.values() if r["en"] and r["box"] == "dialogue"]
    assert len(table) == 70
    dead = []
    for word in table:
        said = [r for r in spoken if word["jp"] in r["jp"]]
        if said and not any(word["en"] in r["en"] for r in spoken):
            dead.append((word["id"], word["jp"], word["en"]))
    assert not dead


def test_keywords_stay_in_their_table(script):
    """The table holds parts of words ("hite" for White and white); none may reach a line the player sees."""
    parts = {r["en"] for r in script.values() if batches.is_keyword(r)} - {"none"}
    seen = [r["id"] for r in script.values() if r["en"] in parts and r["en"][0].islower() and not batches.is_keyword(r)]
    assert seen == []


def test_source_slips_are_current(script):
    terms = batches.glossary()
    for key, words in batches.slips().items():
        for word in words:
            assert word in script[key]["jp"], key
        assert not batches.problems(script[key], script[key]["en"], terms), key


def test_names_table_matches_the_script(script):
    """docs/names.tsv binds the names used in sentences to the names in the game's own lists."""
    names = dict(line.split("\t") for line in (ROOT / "docs/names.tsv").read_text(encoding="utf-8").splitlines()
                 if line and not line.startswith("#"))
    listed = {r["jp"]: r["en"] for r in script.values() if r["id"].startswith("names_")}
    wrong = {jp: (en, names[jp]) for jp, en in listed.items() if jp in names and en not in names[jp].split(" / ")}
    assert not wrong


def test_script_files_are_whole():
    for path in (ROOT / "script").glob("*.json"):
        rows = json.loads(path.read_text(encoding="utf-8"))
        assert rows and all({"id", "jp", "en", "box"} <= set(r) for r in rows), path.name
