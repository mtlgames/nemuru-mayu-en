"""Check every final translated string against docs/boxes.tsv with the skill's boxes.py.

    python -X utf8 tools/boxes_check.py

Writes build/boxes_text.tsv (rendered lines, control codes removed, variables at their widest value, and narrow 6 px
letters scaled to 8 px cells so boxes.py measures the true rendered width) and passes it to boxes.py.
"""
import math
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import batches  # noqa: E402
import layout  # noqa: E402
import windows  # noqa: E402
from skill import SKILL  # noqa: E402

OUT = ROOT / "build/boxes_text.tsv"


def rendered(text: str, row: dict, narrow: bool = False) -> str:
    lines = []
    for line in re.split(r"\{(?:br|clear)\}", text):
        expanded = windows.VARIABLE.sub(lambda m: "W" * math.ceil(windows.reserve(m[0], row)), line)
        plain = layout.TOKEN.sub("", expanded)
        if narrow:
            px = sum(12 if c in layout.WIDE else 6 for c in plain)
            lines.append("a" * math.ceil(px / 8))
        else:
            lines.append(plain)
    return "\\n".join(lines)


def main() -> int:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    rows = batches.index()
    lines = ["id\tgroup\tjp\ten"]
    for key in sorted(rows):
        row = rows[key]
        if row.get("data"):
            continue
        group = layout.group(row)
        jp = rendered(row["jp"], row, narrow=False)
        en = rendered(layout.compose(row), row, narrow=layout.is_narrow(row))
        lines.append("\t".join((key, group, jp, en)))
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    r = subprocess.run([sys.executable, "-X", "utf8", Path(SKILL) / "scripts/boxes.py", OUT, windows.BOXES],
                       cwd=ROOT)
    return r.returncode


if __name__ == "__main__":
    sys.exit(main())
