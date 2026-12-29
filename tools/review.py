"""Translation reviews by the project's review agent, one report per batch or chapter.

    python -X utf8 tools/review.py batch b011 b012 ...    work/review/bNNN.md from docs/reviewer-brief.md
    python -X utf8 tools/review.py chapter 01-name ...    work/qa/story/reports/NAME.md from docs/story-reviewer-brief.md
    python -X utf8 tools/review.py open                   exit 1 while a batch review's Critical/Important finding is open
    python -X utf8 tools/review.py verdicts               story verdicts, only from a report on the chapter's current text
    python -X utf8 tools/review.py story                  check the same without writing: exit 1 on an unread or open chapter
    options: --agent codex  --jobs 4  --force (redo reports that exist)

Everything the reviewer needs goes in the prompt. A batch report ends with a ```fixes block, id<TAB>English per line;
`python -X utf8 tools/review.py fixes b011 ...` copies those blocks to work/review/fix_bNNN.tsv for `batches.py fix`.

A chapter run keeps the exact text it sent in work/qa/story/read/NAME.txt. An edited chapter differs from that copy, so its
report no longer counts and `chapter NAME` reads it again, without --force: no verdict is ever given to text nobody read.
"""
import argparse
import hashlib
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import batches
from skill import SCRIPTS, SKILL

sys.path.append(SCRIPTS)
import qa_gate  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
REVIEW = ROOT / "work/review"
STORY = ROOT / "work/qa/story"
RULINGS = "docs/notes/review-rulings.tsv"  # id<TAB>why a suggestion was not taken
FIXES = """
### Fixes
After the assessment, repeat every Critical and Important suggestion in one fenced block, so that a script can apply it:
```fixes
id<TAB>complete replacement English
```
One line per entry, a real tab, the whole entry (never only the changed part), the same variables, `{page}` where a page ends.
Leave the block empty when there is nothing to fix. Everything you need is below: do not open other files.
"""


def read(path):
    return (ROOT / path).read_text(encoding="utf-8")


def batch_prompt(name):
    pairs = REVIEW / f"{name}.txt"
    subprocess.run([sys.executable, "-X", "utf8", "tools/batches.py", "pairs", name, "--out", str(pairs)],
                   cwd=ROOT, check=True, stdout=subprocess.DEVNULL)
    return "\n\n".join([
        read("docs/reviewer-brief.md") + FIXES,
        "# docs/style-reference.md\n" + read("docs/style-reference.md"),
        "# glossary.md\n" + read("glossary.md"),
        f"# Pairs file {name}\n" + pairs.read_text(encoding="utf-8")])


def chapter_prompt(name):
    text = (STORY / f"chapters/{name}.txt").read_text(encoding="utf-8")
    ruled = "".join(f"{key}\t{why}\n" for key, why in rulings().items() if re.search(rf"^>> {key} ", text, re.M))
    return "\n\n".join([
        read("docs/story-reviewer-brief.md") + FIXES,
        "# Suggestions already ruled on: do not raise these again (id, reason the current English stays)\n" + ruled,
        "# docs/synopsis.md\n" + read("docs/synopsis.md"),
        "# Misprints in the Japanese, already ruled on: the English is right (id, Japanese term, reason)\n"
        + read("script/source_slips.tsv"),
        "# docs/style-reference.md\n" + read("docs/style-reference.md"),
        "# glossary.md\n" + read("glossary.md"),
        f"# Chapter file {name}.txt\n" + text])


def chapter_run(name, agent):
    """Review one chapter and keep the text that was in the prompt beside the report."""
    sent, copy, out = (STORY / f"chapters/{name}.txt").read_bytes(), STORY / f"read/{name}.txt", STORY / f"reports/{name}.md"
    prompt = chapter_prompt(name)
    copy.unlink(missing_ok=True)
    if not run(name, prompt, out, agent):
        return False
    if sent.decode("utf-8") not in prompt:  # edited while the prompt was being built
        print(f"{name}: the chapter changed during the run, review it again")
        return False
    copy.parent.mkdir(exist_ok=True)
    copy.write_bytes(sent)
    return True


def was_read(name):
    """True when the chapter's report is about its current text."""
    copy, now = STORY / f"read/{name}.txt", STORY / f"chapters/{name}.txt"
    return (STORY / f"reports/{name}.md").exists() and copy.exists() and copy.read_bytes() == now.read_bytes()


def assessment(name):
    """(ok or issue, [ids of the findings nobody ruled on]) from the chapter's report"""
    text = (STORY / f"reports/{name}.md").read_text(encoding="utf-8")
    said = re.search(r"^#+ *Assessment\W+(ok|issue)\b", text, re.M | re.I)
    if not said:
        return "issue", ["no assessment in the report"]
    important = re.findall(r"^#+ *(?:Critical|Important)[^\n]*\n(.*?)(?=^#)", text, re.M | re.S)
    entries = batches.index()
    heads = [line.split(" - ")[0] for part in important for line in part.splitlines()]  # `id - gist - problem - suggestion`
    named = {key for head in heads for key in re.findall(r"\b\w+_[0-9A-F]{4,8}\b", head) if key in entries}
    named |= {key for key, _ in suggestions(name, STORY / "reports")}
    empty = all(re.fullmatch(r"[\s\W]*(none[^\n]*)?\s*", part, re.I) for part in important)
    if not named and (not empty or said[1].lower() == "issue"):
        return "issue", ["a finding without an id: read the report"]
    return said[1].lower(), sorted(named - rulings().keys())


def story(write):
    """0 when every chapter was read as it now stands and nothing in its report is open; write: also file the verdicts."""
    names, bad = sorted(p.stem for p in (STORY / "chapters").glob("*.txt")), 0
    for name in names:
        out, word, left = STORY / f"verdicts/{name}.tsv", "issue", []
        if not was_read(name):
            note = "no report on the current text"
        else:
            word, left = assessment(name)
            sha = hashlib.sha1((STORY / f"read/{name}.txt").read_bytes()).hexdigest()
            note = f"codex read text {sha}: {word}" + (f", open: {' '.join(left)}" if left else "")
            word = "issue" if left else "ok"  # an issue whose every finding was ruled on is settled
        line = f"{name}\t{word}\t{note}\n"
        if write:
            out.write_text(line, encoding="utf-8", newline="\n")
            qa_gate.forget_time(out)  # the note holds the hash of the text read: filing it again after `init` is current
        elif word == "ok" and (not out.exists() or out.read_text(encoding="utf-8") != line):
            word, note = "issue", "the verdict filed is not from this report"
        if word != "ok":
            bad += 1
            print(name, note, sep=": ")
    print(f"{len(names)} chapters, {bad} unread or open")
    return 1 if bad or not names else 0


def run(name, prompt, out, agent):
    out.parent.mkdir(parents=True, exist_ok=True)
    done = subprocess.run([sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts/review_agent.py"), agent, "--out", str(out)],
                          cwd=ROOT, input=prompt, encoding="utf-8", stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    text = out.read_text(encoding="utf-8") if out.exists() else ""
    tail = text.strip().splitlines()[-1:] or done.stdout.strip().splitlines()[-1:]
    print(f"{name}: rc {done.returncode}, {len(text)} characters, {'' if text else tail}", flush=True)
    return done.returncode == 0 and bool(text)


def fixes(names):
    for name in names:
        report = REVIEW / f"{name}.md"
        report = report if report.exists() else STORY / f"reports/{name}.md"
        block = re.search(r"```fixes\n(.*?)```", report.read_text(encoding="utf-8"), re.S)
        rows = [line for line in (block[1] if block else "").splitlines() if "\t" in line]
        (REVIEW / f"fix_{name}.tsv").write_text("".join(f"{r}\n" for r in rows), encoding="utf-8", newline="\n")
        print(f"{name}: {len(rows)} fixes" + ("" if block else " (NO fixes block in the report)"))


def suggestions(name, folder=REVIEW):
    """[(id, English)] of the report's fixes block."""
    block = re.search(r"```fixes\n(.*?)```", (folder / f"{name}.md").read_text(encoding="utf-8"), re.S)
    rows = [line.split("\t", 1) for line in (block[1] if block else "").splitlines() if "\t" in line]
    return [(key.strip(), en.strip()) for key, en in rows]


def rulings():
    rows = (ROOT / RULINGS).read_text(encoding="utf-8").splitlines()
    return dict(r.split("\t", 1) for r in rows if r and not r.startswith("#"))


def unanswered(ruled):
    """(batch, id, English, suggestion) where the script still has the line as reviewed and nobody ruled on it."""
    entries, out = batches.index(), []
    for pairs in sorted(REVIEW.glob("b[0-9][0-9][0-9].txt")):
        reviewed = dict(re.findall(r"^>> (\w+) \|.*\n   (.*)", pairs.read_text(encoding="utf-8"), re.M))
        for key, wanted in suggestions(pairs.stem):
            if key in entries and key not in ruled:
                now = entries[key]["en"]
                if now != wanted and now == reviewed.get(key, now).strip():
                    out.append((pairs.stem, key, now, wanted))
    return out


def open_findings():
    """Exit 1 unless every batch was reviewed and every Critical/Important suggestion was applied, reworded or ruled on."""
    split = sorted(p.stem for p in (ROOT / "work/tl").glob("b[0-9][0-9][0-9].tsv"))
    missing = [b for b in split if not (REVIEW / f"{b}.md").exists()]
    left = unanswered(rulings())
    for row in left:
        print("OPEN", *row, sep=" | ")
    print(f"{len(split)} batches, {len(missing)} not reviewed {missing}, {len(left)} findings open, {len(rulings())} ruled on")
    return 1 if missing or left or not split else 0


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("kind", choices=["batch", "chapter", "fixes", "open", "verdicts", "story"])
    parser.add_argument("names", nargs="*")
    parser.add_argument("--agent", default="codex")
    parser.add_argument("--jobs", type=int, default=4)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    if args.kind == "open":
        sys.exit(open_findings())
    if args.kind in ("verdicts", "story"):
        sys.exit(story(args.kind == "verdicts"))
    if not args.names:
        parser.error("name the batches or chapters")
    if args.kind == "fixes":
        return fixes(args.names)
    if args.kind == "batch":
        names = [n for n in args.names if args.force or not (REVIEW / f"{n}.md").exists()]
        job = lambda n: run(n, batch_prompt(n), REVIEW / f"{n}.md", args.agent)  # noqa: E731
    else:
        names = [n for n in args.names if args.force or not was_read(n)]
        job = lambda n: chapter_run(n, args.agent)  # noqa: E731
    with ThreadPoolExecutor(args.jobs) as pool:
        ok = list(pool.map(job, names))
    sys.exit(0 if all(ok) else 1)


if __name__ == "__main__":
    main()
