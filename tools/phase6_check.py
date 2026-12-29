"""Phase 6 is done when all of these pass: translation lint, batch reviews answered, story pass, redrawn graphics, tests.

    python -X utf8 tools/phase6_check.py

The review reports and story verdicts live under work/ (gitignored), so this runs on the machine that did the reviews."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STEPS = {
    "chapters": ["tools/batches.py", "chapters"],  # rewrites the chapter files: an edit since the story pass shows as stale
    "translation lint": ["tools/batches.py", "lint"],
    "batch reviews": ["tools/review.py", "open"],
    "graphics": ["tools/gfx.py", "check"],
    "tests": ["-m", "pytest", "-q", "-m", "not slow", "tests"],
}
STORY = {  # after the chapters are rewritten
    "story pass": ["tools/skill.py", "qa_gate.py", "check", "work/qa/story/manifest.tsv", "work/qa/story/verdicts"],
    "story text read": ["tools/review.py", "story"],  # each verdict comes from a report on the text as it now stands
}


def start(step):
    return subprocess.Popen([sys.executable, "-X", "utf8", *step], cwd=ROOT, text=True, encoding="utf-8",
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT)


def main():
    failed, results = [], []
    for steps in (STEPS, STORY):
        running = {name: start(step) for name, step in steps.items()}
        results += [(name, process.communicate()[0], process.returncode) for name, process in running.items()]
    for name, output, code in results:
        print(f"{'ok  ' if code == 0 else 'FAIL'} {name}: {(output.strip().splitlines() or [''])[-1]}")
        if code:
            print(output)
            failed.append(name)
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
