"""A story verdict may only come from a report on the chapter's current text."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import review  # noqa: E402

CLEAN = "### Issues\n#### Critical\nNone.\n#### Important\nNone.\n#### Minor\nNone.\n### Assessment\nok - fine\n### Fixes\n```fixes\n```\n"
FOUND = CLEAN.replace("Important\nNone.", "Important\nprolog_03733A - gist - unlike prolog_034A1C - Better.").replace("ok - fine", "issue - one")


@pytest.fixture
def chapter(tmp_path, monkeypatch):
    monkeypatch.setattr(review, "STORY", tmp_path)
    monkeypatch.setattr(review, "rulings", dict)
    for folder in ("chapters", "read", "reports", "verdicts"):
        (tmp_path / folder).mkdir()

    def write(report, read="text", now="text"):
        (tmp_path / "chapters/one.txt").write_text(now, encoding="utf-8")
        (tmp_path / "read/one.txt").write_text(read, encoding="utf-8")
        (tmp_path / "reports/one.md").write_text(report, encoding="utf-8")
        review.story(write=True)
        return (tmp_path / "verdicts/one.tsv").read_text(encoding="utf-8").split("\t")[1]
    return write


def test_clean_report_on_the_current_text_passes(chapter):
    assert chapter(CLEAN) == "ok"
    assert review.story(write=False) == 0


def test_an_edit_after_the_read_needs_a_new_read(chapter):
    assert chapter(CLEAN, now="edited") == "issue"
    chapter(CLEAN)
    (review.STORY / "chapters/one.txt").write_text("edited", encoding="utf-8")
    assert review.story(write=False) == 1


def test_a_verdict_filed_before_init_can_be_filed_again(chapter):
    """qa_gate.py dates a verdict by its content, so the same line filed after `init` looked older than the manifest."""
    chapter(CLEAN)
    out, seen = review.STORY / "verdicts/one.tsv", review.STORY / "verdicts/.mtimes"
    seen.write_text(f"one.tsv\t{review.qa_gate.sha1(out)}\t1.0\n", encoding="utf-8")
    review.story(write=True)
    assert review.qa_gate.read_verdicts(str(out.parent))["one"][3] > 1.0


def test_a_finding_stays_open_until_ruled_on(chapter, monkeypatch):
    assert chapter(FOUND) == "issue"
    assert review.assessment("one") == ("issue", ["prolog_03733A"])  # the id it is compared with is no finding
    monkeypatch.setattr(review, "rulings", lambda: {"prolog_03733A": "reason"})
    assert chapter(FOUND) == "ok"


def test_unreadable_reports_never_pass(chapter):
    assert chapter("The chapter reads well.") == "issue"
    assert chapter(CLEAN.replace("ok - fine", "issue - the tone drifts")) == "issue"
    assert chapter(CLEAN.replace("Critical\nNone.", "Critical\nThe reveal is given away early.")) == "issue"
