"""The redrawn graphics: sizes the game expects, and the plaque's sprites stay inside its frame."""
import json
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import fmv_text  # noqa: E402
import gfx  # noqa: E402

SIZES = {"crawl_1": (320, 256), "crawl_2": (320, 256), "caption_1": (256, 32), "caption_2": (256, 32),
         "credits": (256, 5520), "plaque": (256, 16), "fmv_1": (320, 240)}


def test_outputs_are_what_the_tables_draw():
    for name, item in gfx.results():
        assert gfx.same(item, gfx.OUT / name), name


def test_sizes():
    for name, size in SIZES.items():
        with Image.open(gfx.OUT / f"{name}.png") as image:
            assert image.size == size, name


def test_crawl_lines_are_centred_on_the_screen():
    """Each line's ink, glow included, in the middle of the 320 px and clear of both edges."""
    for name in ("crawl_1.png", "crawl_2.png"):
        with Image.open(gfx.OUT / name) as page:
            for row in range(18):
                box = page.crop((0, row * 14 + 5, 320, row * 14 + 13)).getbbox()  # below the last line's descenders
                if box:
                    assert box[0] >= 4 and box[2] <= 316 and abs(box[0] + box[2] - 320) <= 4, (name, row, box)


def test_plaque_cels():
    data = json.loads((gfx.OUT / "plaque_cels.json").read_text(encoding="utf-8"))
    assert [len(s) for s in data["cels"].values()] == [6, 6, 2, 3, 3]  # sprite counts the code relies on
    assert len(data["spirits"]["rows"]) == 4 and len(data["floors"]["rows"]) == 19
    assert [(r["u"], r["v"]) for r in data["floors"]["rows"][:10]] == [
        (160 + n % 5 * 8, 56 + n // 5 * 8) for n in range(10)]


def test_every_movie_frame_has_a_colour():
    rows = {(r["id"], int(r["frame"])) for r in fmv_text.table(fmv_text.FRAMES)}
    assert rows == {(k, n) for k, (a, b) in fmv_text.ranges().items() for n in range(a, b + 1)}
