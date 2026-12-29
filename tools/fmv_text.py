"""English text over the opening movie. prorog.str is the same movie as openning.str without its Japanese text.

    python -X utf8 tools/fmv_text.py measure JP_DIR CLEAN_DIR          write gfx/fmv_frames.tsv: the colour the Japanese
                                                                      text has in each frame, and the opacity to use
    python -X utf8 tools/fmv_text.py compose CLEAN_DIR OUT_DIR [N ..]  English frames (all, or only the frames named)

The folders hold NNNN.png frames, 320x240, numbered from 1, both movies in step. compose() is what the disc build calls.
"""
import csv
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
FRAMES = ROOT / "gfx/fmv_frames.tsv"
FIELDS = ["frame", "id", "alpha", "r", "g", "b"]
FADE_IN, FADE_OUT = 10, 8  # frames, as the Japanese text


def table(path):
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE))


def ranges():
    return {r["id"]: (int(r["first"]), int(r["last"])) for r in table(ROOT / "gfx/fmv.tsv")}


def load(folder, n):
    with Image.open(Path(folder) / f"{n:04d}.png") as image:
        return np.asarray(image.convert("RGB"), np.float32)


def spread(mask, radius):
    image = Image.fromarray((mask * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(radius))
    return np.asarray(image, np.float32) / 255


def measure(jp_dir, clean_dir):
    rows = []
    for key, (first, last) in ranges().items():
        shots = [(load(jp_dir, n), load(clean_dir, n)) for n in range(first, last + 1)]
        diff = np.array([np.abs(a - b).max(2) for a, b in shots])
        seen = (diff > 60).mean(0)
        glyph = seen > 0.5 * seen.max()  # pixels that are text in most of the frames that show text
        colours = []
        for (jp, _), d in zip(shots, diff):
            ink = glyph & (d > 24)
            strong = ink & (d >= np.percentile(d[ink], 60)) if ink.sum() > 20 else None
            colours.append(np.median(jp[strong], 0) if strong is not None else np.full(3, 255.0))
        for i, n in enumerate(range(first, last + 1)):
            colour = np.median(colours[max(0, i - 2):i + 3], 0)  # steady against single odd frames
            alpha = min(1, (i + 1) / FADE_IN, (last - n + 1) / FADE_OUT)
            rows.append([n, key, round(alpha, 2), *(int(v) for v in colour)])
    text = "\t".join(FIELDS) + "\n" + "".join("\t".join(map(str, r)) + "\n" for r in rows)
    FRAMES.write_text(text, encoding="utf-8", newline="\n")
    print(f"{len(rows)} frames in {FRAMES.relative_to(ROOT)}")


def compose(clean, mask, row):
    """One frame: a dark edge so the letters hold on bright frames, a glow in the measured colour, then the letters.
    The two short questions are white with a strong glow, as in the Japanese; the sentences are a light tint."""
    alpha, hue = float(row["alpha"]), np.array([float(row[c]) for c in "rgb"])
    hue = hue * 255 / max(1.0, hue.max())
    question = row["id"] in ("2", "3")
    white, glow = (0.85, 0.9) if question else (0.55, 0.15)
    edge = np.clip(spread(mask, 1.6) * 2.4, 0, 1) * 0.75 * alpha
    out = clean * (1 - edge[..., None])
    if question:
        out = out + (np.clip(spread(mask, 4) * 1.6, 0, 1) * glow * alpha)[..., None] * hue
    ink = (mask * alpha)[..., None]
    return np.clip(np.clip(out, 0, 255) * (1 - ink) + (hue * (1 - white) + 255 * white) * ink, 0, 255)


def masks():
    return {k: np.asarray(Image.open(ROOT / f"gfx/out/fmv_{k}.png"), np.float32) / 255 for k in ranges()}


def main():
    if sys.argv[1:2] == ["measure"] and len(sys.argv) == 4:
        return measure(*sys.argv[2:])
    if sys.argv[1:2] != ["compose"] or len(sys.argv) < 4:
        sys.exit(__doc__)
    clean, out, only = sys.argv[2], Path(sys.argv[3]), set(map(int, sys.argv[4:]))
    out.mkdir(parents=True, exist_ok=True)
    layers = masks()
    for row in table(FRAMES):
        if not only or int(row["frame"]) in only:
            frame = compose(load(clean, int(row["frame"])), layers[row["id"]], row)
            Image.fromarray(frame.astype(np.uint8)).save(out / f"{int(row['frame']):04d}.png")


if __name__ == "__main__":
    main()
