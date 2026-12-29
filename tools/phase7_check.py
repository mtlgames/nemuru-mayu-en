"""Phase 7 is done when the disc builds with all the English in it and the text being reviewed is final.

    python -X utf8 tools/phase7_check.py

- tools/build.py: text, name entry, graphics and movie go in; it stops on any write outside the declared ranges.
- the built disc boots to the main menu (emu.py --smoke).
- tools/phase6_check.py: lint (control codes included), tests, graphics, and a story pass on the text as it now stands.
- docs/polish.md has no open item.
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STEPS = (
    ["tools/build.py"],
    ["tools/skill.py", "emu.py", "build/nemuru_en.cue", "--out", "work/qa/smoke", "--route", "tools/routes/boot.txt",
     "--smoke"],
    ["tools/phase6_check.py"],
)


def main():
    failed = [step[0] for step in STEPS if subprocess.run([sys.executable, "-X", "utf8", *step], cwd=ROOT).returncode]
    open_items = [line for line in (ROOT / "docs/polish.md").read_text(encoding="utf-8").splitlines()
                  if line.startswith("- [ ]")]
    if open_items:
        failed.append(f"{len(open_items)} open lines in docs/polish.md")
    print("phase 7: " + (f"FAIL: {', '.join(failed)}" if failed else "ok"))
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
