"""Have the review agent read every contact sheet of tools/tour.py that has no current verdict.

    python -X utf8 tools/visual_review.py [--passes 2] [--agent codex] [--issues]

Hashes the sheets into work/qa/manifest.tsv (qa_gate.py init), lists the open ones (todo) and gives them to vqa.py. The
list is split over four processes, since vqa.py prepares its image pairs one at a time. Verdicts go to
work/qa/verdicts/; `tools/skill.py qa_gate.py check work/qa/manifest.tsv work/qa/verdicts` says what is still open."""
import argparse
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = [sys.executable, "-X", "utf8", "tools/skill.py"]
MANIFEST, VERDICTS, CHUNKS = "work/qa/manifest.tsv", "work/qa/verdicts", "work/qa/chunks"
PROCESSES = 4


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--passes", type=int, default=2)
    parser.add_argument("--agent", default="codex")
    parser.add_argument("--issues", action="store_true", help="read the sheets marked `issue` again too, once the brief "
                                                              "or the glossary answers what was reported")
    args = parser.parse_args()

    init = subprocess.run([*SKILL, "qa_gate.py", "init", MANIFEST, "work/qa/sheets", "--build", "build/nemuru_en.bin",
                           "--text-src", "script/**", "--export", "build/text.tsv", "--cover", "work/qa/cover",
                           "--strings", "build/strings.tsv"], cwd=ROOT)
    if init.returncode:
        sys.exit("visual_review.py: qa_gate.py init failed")
    todo = subprocess.run([*SKILL, "qa_gate.py", "todo", MANIFEST, VERDICTS, "--size", "32", "--out-dir", CHUNKS],
                          cwd=ROOT, stdout=subprocess.PIPE, text=True, encoding="utf-8")
    chunks = [line.strip() for line in todo.stdout.split("\n") if line.strip().endswith(".txt")]
    if args.issues:
        gate = subprocess.run([*SKILL, "qa_gate.py", "check", MANIFEST, VERDICTS], cwd=ROOT, stdout=subprocess.PIPE,
                              text=True, encoding="utf-8")
        again = re.findall(r"^ISSUE\s+(\S+)", gate.stdout, re.M)
        lines = [line.split("\t") for line in (ROOT / MANIFEST).read_text(encoding="utf-8").splitlines()]
        rows = [f"{cells[0]}\t{cells[1]}\n" for cells in lines if cells[0] in again]
        for n in range(PROCESSES):
            if rows[n::PROCESSES]:
                chunk = ROOT / CHUNKS / f"again_{time.strftime('%d%H%M%S')}_{n}.txt"
                chunk.write_text("".join(rows[n::PROCESSES]), encoding="utf-8", newline="\n")
                chunks.append(chunk.relative_to(ROOT).as_posix())
    if not chunks:
        sys.exit("visual_review.py: qa_gate.py todo failed" if todo.returncode else 0)

    logs = [(chunks[n::PROCESSES], ROOT / f"work/qa/review_{n}.log") for n in range(PROCESSES)]
    running = []
    for part, log in logs:
        if part:
            with log.open("w", encoding="utf-8") as out:
                running.append((log, subprocess.Popen(
                    [*SKILL, "vqa.py", args.agent, *part, "--verdicts", VERDICTS, "--brief", "docs/visual-qa-brief.md",
                     "--glossary", "glossary.md", "--jp", "work/qa/sheets_jp", "--jobs", "3",
                     "--passes", str(args.passes)], cwd=ROOT, stdout=out, stderr=subprocess.STDOUT)))
    failed = [log for log, process in running if process.wait()]
    for log, _ in running:
        print(log.read_text(encoding="utf-8", errors="replace").strip())
    sys.exit(f"visual_review.py: see {', '.join(map(str, failed))}" if failed else 0)


if __name__ == "__main__":
    main()
