"""Phase 8 is done when the built disc boots, every screen of its tour was passed by a reviewer, and no text went unseen.

    python -X utf8 tools/phase8_check.py

- the built disc boots to the main menu (emu.py --smoke).
- every contact sheet of tools/tour.py has a current ok/fixed verdict, on this very build (qa_gate.py check).
- every string of the build was shown by the tour, or is listed with a reason in docs/text_unshown.tsv (textcover.py).
- centred messages sit in the middle of their box (tools/centred.py, inkbox.py on the tour's shots).
- tools/phase6_check.py: lint, tests, graphics, and a story pass on the text as it now stands.
- docs/polish.md has no open item.

The tour's shots and verdicts live under work/ (gitignored), so this runs on the machine that did the tour."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STEPS = {
    "smoke": ["tools/skill.py", "emu.py", "build/nemuru_en.cue", "--out", "work/qa/smoke", "--route",
              "tools/routes/boot.txt", "--smoke"],
    "screens reviewed": ["tools/skill.py", "qa_gate.py", "check", "work/qa/manifest.tsv", "work/qa/verdicts"],
    "text shown": ["tools/skill.py", "textcover.py", "work/qa/cover", "build/strings.tsv", "--waive",
                   "docs/text_unshown.tsv"],
    "centred text": ["tools/centred.py"],
    "script and tests": ["tools/phase6_check.py"],
}


def main():
    running = {name: subprocess.Popen([sys.executable, "-X", "utf8", *step], cwd=ROOT, text=True, encoding="utf-8",
                                      stdout=subprocess.PIPE, stderr=subprocess.STDOUT) for name, step in STEPS.items()}
    failed = []
    for name, process in running.items():
        output = process.communicate()[0].strip()
        print(f"{'FAIL' if process.returncode else 'ok  '} {name}: {(output.splitlines() or [''])[-1]}")
        if process.returncode:
            print(output)
            failed.append(name)
    open_items = [line for line in (ROOT / "docs/polish.md").read_text(encoding="utf-8").splitlines()
                  if line.startswith("- [ ]")]
    if open_items:
        failed.append(f"{len(open_items)} open lines in docs/polish.md")
    print("phase 8: " + (f"FAIL: {', '.join(failed)}" if failed else "ok"))
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
