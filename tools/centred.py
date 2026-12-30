"""Are the centred lines (picture frames, warnings) in the middle of their box? Measured on the tour's shots with the
skill's inkbox.py. The box engine pads with whole 8 px cells, so a line of odd length sits half a cell off (8 px between
its margins), plus the empty columns beside a letter or quote mark (4): the margins may differ by TOLERANCE.

    python -X utf8 tools/centred.py        (after tools/tour.py maps)
"""
import re
import sys
from pathlib import Path

import batches
import layout
from skill import SKILL

sys.path.append(str(Path(SKILL) / "scripts"))
import inkbox  # noqa: E402

TOUR = Path(__file__).resolve().parents[1] / "work/qa/tour"
LEFT, TOP, WIDTH, PITCH, HEIGHT = 46, 165, 224, 14, 11  # 28 cells of the main box
TOLERANCE = 12
INK = 100  # difference from black: the scene behind the box is darker


def shot_of(shots, row):
    """The row's own pages, or those of a row with the same text."""
    return shots.get(row["id"]) or shots.get(("same", layout.compose(row)))


def main():
    rows = [r for r in batches.index().values() if r["en"] and "data" not in r and layout.is_centred(r)]
    shots = {}
    for f in sorted(TOUR.glob("map_*/p*.png")):
        name, page = re.fullmatch(r"p\d+_(.+)_(\d+)", f.stem).groups()
        shots.setdefault(name, {})[int(page)] = f
    for r in rows:
        if r["id"] in shots:
            shots.setdefault(("same", layout.compose(r)), shots[r["id"]])
    bad, lines = [], 0
    for r in rows:
        pages = shot_of(shots, r)
        if not pages:
            bad.append(f"{r['id']}: no shot")
            continue
        texts = [p for p in re.split(r"\{press\}|\{clear\}", layout.compose(r)) if layout.TOKEN.sub("", p).strip()]
        for n, text in enumerate(texts, 1):
            _, _, bpp, pixels = inkbox.read_png(str(pages[n]))
            for i, line in enumerate(text.split("{br}")):
                if not layout.TOKEN.sub("", line).startswith(" "):
                    continue
                lines += 1
                m = inkbox.margins(pixels, bpp, (LEFT, TOP + i * PITCH, WIDTH, HEIGHT), INK, (0, 0, 0))
                if m is None or abs(m[0] - m[1]) > TOLERANCE:
                    bad.append(f"{r['id']} page {n} line {i + 1}: left, right margins {m and m[:2]} ({pages[n]})")
    print(*bad, sep="\n")
    print(f"{len(rows)} centred messages, {lines} lines, {len(bad)} off")
    return 1 if bad or not lines else 0


if __name__ == "__main__":
    sys.exit(main())
