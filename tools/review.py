"""Translation reviews by the project's review agent, one report per batch or chapter.

    python -X utf8 tools/review.py batch b011 b012 ...    work/review/bNNN.md from docs/reviewer-brief.md
    python -X utf8 tools/review.py chapter 01-name ...    work/qa/story/reports/NAME.md from docs/story-reviewer-brief.md
    python -X utf8 tools/review.py open                   exit 1 while a batch review's Critical/Important finding is open
    options: --agent codex  --jobs 4  --force (redo reports that exist)

Everything the reviewer needs goes in the prompt. A batch report ends with a ```fixes block, id<TAB>English per line;
`python -X utf8 tools/review.py fixes b011 ...` copies those blocks to work/review/fix_bNNN.tsv for `batches.py fix`.
"""
import argparse
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import batches
from skill import SKILL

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
    return "\n\n".join([
        read("docs/story-reviewer-brief.md") + FIXES,
        "# docs/synopsis.md\n" + read("docs/synopsis.md"),
        "# Misprints in the Japanese, already ruled on: the English is right (id, Japanese term, reason)\n"
        + read("script/source_slips.tsv"),
        "# docs/style-reference.md\n" + read("docs/style-reference.md"),
        "# glossary.md\n" + read("glossary.md"),
        f"# Chapter file {name}.txt\n" + (STORY / f"chapters/{name}.txt").read_text(encoding="utf-8")])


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


def suggestions(name):
    """[(id, English)] of the report's fixes block."""
    block = re.search(r"```fixes\n(.*?)```", (REVIEW / f"{name}.md").read_text(encoding="utf-8"), re.S)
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
    parser.add_argument("kind", choices=["batch", "chapter", "fixes", "open"])
    parser.add_argument("names", nargs="*")
    parser.add_argument("--agent", default="codex")
    parser.add_argument("--jobs", type=int, default=4)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    if args.kind == "open":
        sys.exit(open_findings())
    if not args.names:
        parser.error("name the batches or chapters")
    if args.kind == "fixes":
        return fixes(args.names)
    prompt = batch_prompt if args.kind == "batch" else chapter_prompt
    out = {n: REVIEW / f"{n}.md" if args.kind == "batch" else STORY / f"reports/{n}.md" for n in args.names}
    names = [n for n in args.names if args.force or not out[n].exists()]
    with ThreadPoolExecutor(args.jobs) as pool:
        ok = list(pool.map(lambda n: run(n, prompt(n), out[n], args.agent), names))
    sys.exit(0 if all(ok) else 1)


if __name__ == "__main__":
    main()
