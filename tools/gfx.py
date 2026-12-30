"""English versions of the text the game draws as pictures.

    python -X utf8 tools/gfx.py draw          write gfx/out/ from the tables in gfx/ and the fonts in fonts/
    python -X utf8 tools/gfx.py check         redraw and compare with gfx/out/; every survey row drawn or kept (exit 1 if not)
    python -X utf8 tools/gfx.py preview DIR   the same pictures enlarged, for a person to look at

Outputs are pictures of palette indices (a grey level is index * 255 / top index), the size of the image they replace:
crawl_1/2 320x256 8bpp, caption_1/2 256x32 4bpp, credits 256x5520 4bpp, plaque 256x16 4bpp with plaque_cels.json,
fmv_N 320x240 coverage masks for the frames in gfx/fmv.tsv. Sources, addresses and proof: docs/re/graphics.md.
"""
import csv
import io
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[1]
GFX, OUT, FONTS = ROOT / "gfx", ROOT / "gfx/out", ROOT / "fonts"
# survey row in docs/re/graphics.md -> the files that replace it, or the decision that keeps it
SURVEY = {
    "prologue caption 1": ["caption_1.png"],
    "prologue caption 2": ["caption_2.png"],
    "contest credits": ["credits.png"],
    "opening movie text": ["fmv_1.png", "fmv_2.png", "fmv_3.png", "fmv_4.png"],
    "title logo": "kept Japanese (D5)",
    "prologue crawl": ["crawl_1.png", "crawl_2.png"],
    "dungeon plaque": ["plaque.png", "plaque_cels.json"],
}
BLANK_TEXEL = (150, 15)  # an unused transparent pixel of the plaque sheet
KEEP = [(160, 0, 200, 16), (64, 8, 96, 16)]  # the plaque sheet's own digits and animated dots
DIGITS = {str(n % 10): (160 + (n - 1) % 5 * 8, (n - 1) // 5) for n in range(1, 11)}


def table(name):
    with open(GFX / name, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE))


def font(name, size, weight=None):
    face = ImageFont.truetype(str(FONTS / name), size, layout_engine=ImageFont.Layout.BASIC)
    if weight:
        face.set_variation_by_axes([weight])
    return face


def put(draw, x, y, text, face, align="left", limit=None, tracking=0):
    """One line with its baseline at y; x is the left, centre or right edge."""
    width = sum(face.getlength(c) + tracking for c in text) - tracking if tracking else face.getlength(text)
    if limit and width > limit:
        raise ValueError(f"{text!r} is {width:.0f} px wide, limit {limit}")
    x -= {"left": 0, "center": width / 2, "right": width}[align]
    if not tracking:
        draw.text((int(x + 0.5), y), text, font=face, fill=255, anchor="ls")
        return
    for c in text:
        draw.text((round(x), y), c, font=face, fill=255, anchor="ls")
        x += face.getlength(c) + tracking


def pen(page):
    """A drawing context for small lettering: one-bit, as the game's own, with no grey smoothing."""
    draw = ImageDraw.Draw(page)
    draw.fontmode = "1"
    return draw


def quantise(image, top):
    """Grey levels rounded to the palette's indices, still viewable as grey."""
    return image.point([round(round(v * top / 255) * 255 / top) for v in range(256)])


def crawl():
    face = font("LiberationSans-Bold.ttf", 11)
    pages = {}
    for r in table("crawl.tsv"):
        page = pages.setdefault(r["page"], Image.new("L", (320, 256)))
        # Centred on its ink, measured on a trial line: one-bit letters advance by whole pixels, unlike getlength().
        trial = Image.new("L", (640, 32))
        pen(trial).text((0, 20), r["en"], font=face, fill=255, anchor="ls")
        left, _, right, _ = trial.getbbox()
        if right - left > 308:
            raise ValueError(f"{r['en']!r} is {right - left} px wide")
        put(pen(page), 160 - (left + right) // 2, int(r["row"]) * 14 + 13, r["en"], face)
    for n, page in pages.items():
        # three steps of glow: a smooth one does not compress into the room of the original
        glow = page.filter(ImageFilter.GaussianBlur(1.2)).point([min(90, v // 30 * 30) for v in range(256)])
        yield f"crawl_{n}.png", Image.composite(page, glow, page.point([255 if v > 90 else 0 for v in range(256)]))


def captions():
    face = font("LiberationSerif-Bold.ttf", 12)
    pages = {}
    for r in table("captions.tsv"):
        page = pages.setdefault(r["caption"], Image.new("L", (256, 32)))
        put(pen(page), 0, int(r["row"]) * 16 + 12, r["en"], face, "left", 256)
    for n, page in pages.items():
        yield f"caption_{n}.png", quantise(page, 15)


def credits():
    """495 lines on the rows of the original strip (gfx/credits_rows.tsv): place right-aligned, name to its right."""
    page = Image.new("L", (256, 5520))
    draw = pen(page)
    small, large = font("LiberationSans-Bold.ttf", 9), font("LiberationSans-Bold.ttf", 11)
    rows = {r["n"]: (int(r["y0"]), int(r["y1"])) for r in table("credits_rows.tsv")}
    lines = table("credits_a.tsv") + table("credits_b.tsv")
    if [r["n"] for r in lines] != list(rows):
        raise ValueError("credits_a/b.tsv and credits_rows.tsv list different lines")
    for r in lines:
        y0, y1 = rows[r["n"]]
        head = y1 - y0 > 10 and int(r["n"]) < 18  # the title block and headings are taller than the name rows
        face = large if head else small
        base = (y0 + y1) // 2 + (4 if head else 3)
        if r["place"]:
            put(draw, 122, base, r["place"], face, "right", 122)
            put(draw, 132, base, r["name"], face, "left", 122)
        else:
            text, _, note = r["name"].partition(" (")
            if note:  # the note after a heading is printed smaller
                note = f"({note}"
                width = large.getlength(text) + 6 + small.getlength(note)
                put(draw, 128 - width / 2, base, text, large, "left", 252)
                put(draw, 128 - width / 2 + large.getlength(text) + 6, base, note, small, "left", 252)
            else:
                put(draw, 128, base, text, face, "center", 252)
    yield "credits.png", quantise(page, 15)


def letters():
    shapes, name = {}, None
    for line in (GFX / "plaque_font.txt").read_text(encoding="utf-8").splitlines()[1:]:
        if line.startswith("="):
            name = line[1]
            shapes[name] = []
        elif line:
            shapes[name].append(line)
    return shapes


def plaque():
    """The words for the glyph sheet and the cels that place them. The build copies the KEEP boxes from the disc."""
    spec, shapes = json.loads((GFX / "plaque.json").read_text(encoding="utf-8")), letters()
    sheet = Image.new("L", (256, 16))
    used, width = [(x0, x1, y // 8) for x0, y0, x1, y1 in KEEP for y in range(y0, y1, 8)], {}
    for word, (u, row) in spec["words"].items():
        x = u
        for c in word:
            for y, line in enumerate(shapes[c]):
                for i, ink in enumerate(line):
                    if ink == "#":
                        sheet.putpixel((x + i, row * 8 + y), 7 * 17)
            x += len(shapes[c][0]) + 1
        width[word] = x - 1 - u
        clash = [a for a in used if a[2] == row and u < a[1] and x - 1 > a[0]]
        if clash or x - 1 > 256:
            raise ValueError(f"plaque word {word} at {u}-{x - 1} row {row} overlaps {clash}")
        used.append((u, x - 1, row))
    width["DREAM"] = width["DREAMS"] - len(shapes["S"][0]) - 1
    if sheet.getpixel(BLANK_TEXEL):
        raise ValueError("the blank texel has ink")

    def sprite(name, x, y):
        if name == "blank":
            u, v, w, h = *BLANK_TEXEL, 1, 1
        elif name in DIGITS:
            (u, row), w, h = DIGITS[name], 8, 8
            v = row * 8
        else:
            u, row = spec["words"]["DREAMS" if name == "DREAM" else name]
            v, w, h = row * 8, width[name], 7
        return {"u": u, "v": 56 + v, "w": w, "h": h, "x": -(w // 2) if x is None else x, "y": y}

    cels = {a: [sprite(*s) for s in c["sprites"]] for a, c in spec["cels"].items()}
    for a, sprites in cels.items():
        for s in sprites:
            if s["x"] < -24 or s["x"] + s["w"] > 24:
                raise ValueError(f"plaque cel {a}: {s} leaves the 48 px interior")
    spirits = [{k: sprite(w, None, 0)[k] for k in "xuw"} for w in spec["spirits"]["words"]]
    floors = []
    for n in range(1, spec["floors"]["count"] + 1):
        kind, digit = "units" if n < 10 else "teens", sprite(str(n % 10), 0, 0)
        floors.append({"labyrinth": spec["floors"]["labyrinth"][kind], "tower": spec["floors"]["tower"][kind],
                       "u": digit["u"], "v": digit["v"]})
    yield "plaque.png", sheet
    yield "plaque_cels.json", json.dumps({
        "cels": cels, "spirits": {"address": spec["spirits"]["address"], "rows": spirits},
        "floors": {"address": spec["floors"]["address"], "rows": floors}}, indent=1) + "\n"


def fmv():
    pages = {}
    for r in table("fmv.tsv"):
        page = pages.setdefault(r["id"], Image.new("L", (320, 240)))
        large = "Cinzel" in r["font"]
        for x in (160,) if large else (160, 161):  # the book face is thin: a second strike makes it bold
            put(ImageDraw.Draw(page), x, int(r["y"]), r["en"], font(r["font"], int(r["size"]), 800 if large else None), "center", 300)
    for n, page in pages.items():
        yield f"fmv_{n}.png", page


def results():
    for make in (crawl, captions, credits, plaque, fmv):
        yield from make()


def encoded(item):
    if isinstance(item, str):
        return item.encode()
    data = io.BytesIO()
    item.save(data, "PNG")
    return data.getvalue()


def same(item, path):
    if not path.exists():
        return False
    if isinstance(item, str):
        return path.read_text(encoding="utf-8") == item
    with Image.open(path) as old:
        return old.mode == item.mode and old.size == item.size and old.tobytes() == item.tobytes()


def main():
    command = sys.argv[1] if len(sys.argv) > 1 else ""
    made = dict(results()) if command in ("draw", "check", "preview") else sys.exit(__doc__)
    if command == "draw":
        OUT.mkdir(exist_ok=True)
        for name, item in made.items():
            (OUT / name).write_bytes(encoded(item))
        print(f"{len(made)} files in gfx/out/")
    elif command == "preview":
        folder = Path(sys.argv[2])
        folder.mkdir(parents=True, exist_ok=True)
        for name, item in made.items():
            if not isinstance(item, str):
                zoom = {256: 4 if item.height < 100 else 3}.get(item.width, 3)
                part = item.crop((0, 0, item.width, min(item.height, 520)))
                part.resize((part.width * zoom, part.height * zoom), Image.Resampling.NEAREST).save(folder / name)
    else:
        bad = [f"{name}: gfx/out/ is not what gfx.py draws (run draw)" for name, item in made.items() if not same(item, OUT / name)]
        bad += [f"survey row {row}: {name} missing" for row, names in SURVEY.items() if isinstance(names, list)
                for name in names if not (OUT / name).exists()]
        print("\n".join(bad) or f"graphics: {len(SURVEY)} survey rows, {len(made)} files current")
        sys.exit(bool(bad))


if __name__ == "__main__":
    main()
