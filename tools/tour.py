"""QA tour of a built disc: every text through the game's own drawing code, shot, logged and laid out for review.

    python -X utf8 tools/tour.py maps [NAME ...]     every message, choice and yes/no prompt of the 110 maps, run by
                                                     the event interpreter from the map's own loaded events
    python -X utf8 tools/tour.py texts [NAME ...]    every other string, through the string viewer in its own window
    python -X utf8 tools/tour.py scenes [NAME ...]   menus, battles and flow screens (tools/debug/tour_scenes.tsv)
    python -X utf8 tools/tour.py sheets              contact sheets and coverage logs of what the tours shot

Runs go to work/qa/tour (--jp: the original disc, scenes only, to work/qa/tour_jp), sheets to work/qa/sheets and
work/qa/sheets_jp, coverage logs to work/qa/cover. A block whose own text and drawing code have not changed since its
last good run is skipped; --force reruns it.
"""
import argparse
import csv
import hashlib
import json
import re
import shutil
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from skill import SKILL  # noqa: E402

sys.path.append(str(Path(SKILL) / "scripts"))
import pool  # noqa: E402

BUILD = ROOT / "build/nemuru_en.cue"
ORIGINAL = ROOT / "rom/Nemuru Mayu (Japan).cue"
QA = ROOT / "work/qa"
DISC = ROOT / "work/disc"
SCENES = ROOT / "tools/debug/tour_scenes.tsv"
RECORDS = 0x8F328  # dungeon.bin: 110 map records of ten words
WARPS = 0x801EDFA0 - 0x80163058  # dungeon.bin: 256 warps of four words


def rows(bank):
    return json.loads((ROOT / f"script/{bank}.json").read_text(encoding="utf-8"))


def digest(*parts):
    h = hashlib.sha1()
    for part in parts:
        h.update(part if isinstance(part, bytes) else str(part).encode("utf-8"))
        h.update(b"\0")
    return h.hexdigest()


def engine_code(*more):
    """Everything besides a block's own text that decides how its text is drawn."""
    files = ["asm/hook.asm", "docs/boxes.tsv", "tools/debug/warp.lua", *more,
             *(f"tools/{x}.py" for x in ("encode", "insert", "latin", "layout", "narrow", "windows"))]
    return digest(*((ROOT / f).read_bytes() for f in files))


def emulator(rom, folder, log, *args, timeout=900):
    """One run of emu.py into an emptied folder. Returns (exit code, the run's log)."""
    code = pool.run_cmd([sys.executable, "-X", "utf8", Path(SKILL) / "scripts/emu.py", rom, "--out", folder,
                         "--debugger", "--stall", "60",*map(str, args)], log, timeout)
    path = folder / "log.txt"
    return code, path.read_text(encoding="utf-8", errors="replace") if path.exists() else ""


def fresh(folder):
    shutil.rmtree(folder, ignore_errors=True)
    folder.mkdir(parents=True)
    return folder


def run(names, job, key, out, force, cost=None):
    if force:
        for name in names:
            (out / name / "done").unlink(missing_ok=True)
    results = pool.run_pool(names, job, key=key, marker=lambda name: out / name / "done", cost=cost)
    bad = [f"{name} ({results[name]})" for name in names if results[name].startswith("FAIL")]
    print(f"{len(names) - len(bad)}/{len(names)} blocks ok" + (f"; {', '.join(bad)}" if bad else ""))
    return not bad


# ---- maps --------------------------------------------------------------------------------------------------------

def map_items(bank, original, start):
    """The commands of one map in order: (kind, offset from the grid, opcode, close the box first, ids)."""
    out, last_end, last, question = [], None, None, None
    groups = []
    for row in rows(bank):
        if groups and groups[-1][0] == row["command"]:
            groups[-1][1].append(row)
        else:
            groups.append((row["command"], [row]))
    for at, members in groups:
        op, first = original[at], members[0]
        gap = original[last_end:at] if last_end is not None else b"\x11"
        # A box stays open for the next command when a speaker label or a menu's question comes right before it.
        labelled = first["jp"].startswith("{color") and "：" in first["jp"][:30]
        waits = "{press}" in last["jp"][-20:] if last else True
        opens = gap[:1] in (b"\x11", b"\x37") or op != 0x3A and (waits or labelled)
        own_box = re.search(rb"(?s)\x10\x02\x10.\x00\x38\x37.$", gap) if op == 0x3A else None
        if op != 0x3A:
            question = ("text", at - start, op, True, [first["id"]])
        elif own_box:  # a message without letters opens the box
            out.append(("open", last_end + own_box.start() - start, 0x10, True, [first["id"]]))
            opens = False
        elif opens:  # reached by a jump, with the last question still on screen
            out.append(question)
            opens = False
        out.append(("choice" if op == 0x3A else "text", at - start, op, opens, [r["id"] for r in members]))
        last, last_end = members[-1], members[-1]["offset"] + members[-1]["size"]
        if op == 0x3A:
            last_end += 5 * original[at + 2]  # the cursor table behind the options
        elif original[last_end] == 0x37:  # yes / no, asked in the open box
            out.append(("yesno", last_end - start, 0x37, False, [last["id"] + "+yesno"]))
    return out


# The game dies in its texture unpacker when these load after a debug warp, on the original disc too. Their events run
# on map 0 instead.
CRASHES = {45, 51, 52, 53, 56}


def disc_file(cue, name):
    """A file's bytes from a MODE2/2352 image, found by its (unique) name in the ISO directories."""
    with cue.with_suffix(".bin").open("rb") as f:
        def read(lba, size):
            f.seek(lba * 2352)
            raw = f.read(-(-size // 2048) * 2352)
            return b"".join(raw[i+24:i+2072] for i in range(0, len(raw), 2352))[:size]

        folders = [struct.unpack_from("<I4xI", read(16, 2048), 158)]
        while folders:
            entries, at = read(*folders.pop()), 0
            while at < len(entries):
                length = entries[at]
                if not length:  # a record never crosses a sector
                    at = (at // 2048 + 1) * 2048
                    continue
                where, label = struct.unpack_from("<I4xI", entries, at + 2), entries[at+33:at+33+entries[at+32]]
                if entries[at + 25] & 2:
                    folders += [where] if len(label) > 1 else []  # not "." and ".."
                elif label == name.encode() + b";1":
                    return read(*where)
                at += length
    raise FileNotFoundError(f"{name} in {cue.name}")


def tour_maps(names, rom, out, force):
    names = names or sorted(p.stem for p in (ROOT / "script").glob("map_*.json"))
    dungeon = (DISC / "SUB001/DAT044.BIN").read_bytes()
    original = (DISC / "SUB003/DAT118.BIN").read_bytes()
    warps = {}
    for i in range(1, 256):
        warps.setdefault(struct.unpack_from("<I", dungeon, WARPS + 16 * i)[0] & 0x7F, i)
    engine = engine_code("tools/debug/maptext.lua")
    script = {name: (ROOT / f"script/{name}.json").read_bytes() for name in names}

    def job(name):
        number = int(name[4:])
        record = struct.unpack_from("<10I", dungeon, RECORDS + 40 * number)
        # in RAM the events follow the grid on the next multiple of four
        start = (record[2] & 0x7FFFFFF) - ((record[7] & 0xFFFFF) + 3 & -4)
        items = map_items(name, original, start)
        folder = fresh(out / name)
        listing = folder / "items.tsv"
        listing.write_text("".join(f"{k}\t{at:X}\t{op:X}\t{int(close)}\t{','.join(ids)}\n"
                                   for k, at, op, close, ids in items), encoding="utf-8", newline="\n")
        extra = [] if number in warps else ["--var", f"MAP_ID={number}"]
        warp = warps.get(number, 1)
        if number in CRASHES:
            chunk = disc_file(rom, "DAT118.BIN")[start:record[3] & 0x7FFFFFF]
            (folder / "chunk.bin").write_bytes(chunk)
            host = struct.unpack_from("<10I", dungeon, RECORDS)
            room = (host[3] - host[2] & 0x7FFFFFF) + (host[7] & 0xFFFFF) - len(chunk) & -0x100
            warp, extra = 1, ["--var", f"CHUNK_FILE='{(folder / 'chunk.bin').relative_to(ROOT).as_posix()}'",
                              "--var", f"CHUNK_AT={room}"]
        code, log = emulator(
            rom, folder, out / f"{name}.log", "--script", "tools/debug/maptext.lua",
            "--var", f"SCENE='warp_{warp}'", "--var", f"ITEMS='{listing.relative_to(ROOT).as_posix()}'",
            *extra, "--frames", 3000 + 1500 * len(items))
        return code or (0 if f"TOUR_DONE count={len(items)} " in log else 1)

    return run(names, job, lambda name: digest(engine, script[name]), out, force, lambda name: len(script[name]))


# ---- texts -------------------------------------------------------------------------------------------------------

# Window descriptors (game.bin) of the groups the box engine draws outside the main dialogue box, and whether the
# viewer has to centre them clear of the dungeon's own panels.
WINDOWS = {"ending": ("4ED0", False), "description": ("51F0", False), "side": ("4F98", True), "bestiary": ("5830", False)}
BLOCK = 120  # pages of text a block shows


def text_table():
    with (ROOT / "build/text.tsv").open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE))


def text_blocks():
    """{block: (window, [(name, bytes, ids)])}. A field too small for a page of its own shares one with three others."""
    from insert import self_wrapping
    boxed, series = self_wrapping(), {}
    for row in text_table():
        if row["id"].startswith("map_") or not row["bytes"]:
            continue
        kind = row["group"] if row["group"] in WINDOWS else "box" if row["group"] in boxed else "field"
        bank = row["id"].rsplit("_", 1)[0]
        name = f"field_{row['group']}" if kind == "field" else bank if kind == "box" else f"{bank}_{kind}"
        same = series.setdefault(name, {})
        same.setdefault(row["bytes"], []).append(row["id"])  # one showing for strings with the same bytes
    blocks = {}
    for name, strings in series.items():
        window = next((w for kind, w in WINDOWS.items() if name.endswith("_" + kind)), None)
        items = [(ids[0], raw, ids) for raw, ids in strings.items()]
        if name.startswith("field_"):
            items = [(four[0][0], "05".join(raw for _, raw, _ in four), [i for _, _, ids in four for i in ids])
                     for four in (items[i:i+4] for i in range(0, len(items), 4))]
        for i in range(0, len(items), BLOCK):
            blocks[f"{name}_{i // BLOCK + 1}"] = (window, items[i:i+BLOCK])
    return blocks


def tour_texts(names, rom, out, force):
    blocks = text_blocks()
    engine = engine_code("tools/debug/viewer.lua")

    def job(name):
        window, items = blocks[name]
        folder = fresh(out / name)
        listing = folder / "items.tsv"
        listing.write_text("".join(f"{key}\t{raw}\t{','.join(ids)}\n" for key, raw, ids in items), encoding="utf-8",
                           newline="\n")
        extra = ["--var", f"VIEW_BOX=0x{window[0]}", "--var", "VIEW_LAYER=1"] if window else []
        if window and window[1]:
            extra += ["--var", "VIEW_CENTER=1"]
        code, log = emulator(rom, folder, out / f"{name}.log", "--script", "tools/debug/viewer.lua",
                             "--var", f"VIEW_FILE='{listing.relative_to(ROOT).as_posix()}'", *extra,
                             "--frames", 3000 + 1500 * len(items))
        return code or (0 if f"VIEWER_DONE count={len(items)} " in log else 1)

    return run(names or list(blocks), job, lambda name: digest(engine, blocks[name]), out, force,
               lambda name: len(blocks[name][1]))


# ---- scenes ------------------------------------------------------------------------------------------------------

def scene_list():
    """name -> dict(scene, keys, vars, shots): tools/debug/tour_scenes.tsv."""
    lines = [x.split("\t") for x in SCENES.read_text(encoding="utf-8").splitlines() if x and not x.startswith("#")]
    for cells in lines:
        if len(cells) != 5:
            raise ValueError(f"{SCENES.name}: {cells[0]}: {len(cells)} columns, expected 5")
    return {name: dict(scene=scene, frames=int(frames), keys=keys, vars=[v for v in extra.split(";") if v != "-"])
            for name, scene, frames, keys, extra in lines}


def tour_scenes(names, rom, out, force):
    scenes = scene_list()
    engine = engine_code("tools/debug/scene.lua", "script/exe.json", "script/center.json", "script/title.json",
                         "script/game.json", "script/dungeon.json")

    def job(name):
        s = scenes[name]
        folder = fresh(out / name)
        args = []
        for v in s["vars"]:
            args += ["--sav", ROOT / v[4:]] if v.startswith("SAV=") else ["--var", v]
        code, log = emulator(rom, folder, out / f"{name}.log", "--script", "tools/debug/scene.lua",
                             "--var", f"SCENE='{s['scene']}'", "--var", f"SKEYS='{s['keys']}'",
                             "--frames", s["frames"], *args)
        return code or (0 if "SCENE_DONE" in log else 1)

    return run(names or list(scenes), job, lambda name: digest(engine, scenes[name]), out, force,
               lambda name: scenes[name]["frames"])


# ---- sheets ------------------------------------------------------------------------------------------------------

DIALOGUE = (38, 156, 244, 72)  # the main box
CROPS = {"4ED0": (38, 136, 244, 88), "51F0": (60, 156, 212, 58), "4F98": (100, 26, 120, 74), "5830": (56, 156, 216, 58)}
LABEL = 11


def sheet(path, tiles, columns, zoom):
    """tiles: [(label, image)] of one size, onto one PNG."""
    from PIL import Image, ImageDraw
    w, h = max(t.width for _, t in tiles) * zoom, max(t.height for _, t in tiles) * zoom
    lines = -(-len(tiles) // columns)
    page = Image.new("RGB", (columns * (w + 4), lines * (h + LABEL + 4)), (60, 60, 60))
    draw = ImageDraw.Draw(page)
    for i, (label, tile) in enumerate(tiles):
        x, y = i % columns * (w + 4), i // columns * (h + LABEL + 4)
        draw.text((x + 2, y), label, fill=(255, 255, 0))
        page.paste(tile.resize((tile.width * zoom, tile.height * zoom), Image.NEAREST), (x, y + LABEL))
    path.parent.mkdir(parents=True, exist_ok=True)
    page.save(path)


def shown_pages(folder, seen, texts):
    """Shots of one block in order, without the items whose very bytes an earlier block already showed."""
    shots = {}
    for f in sorted(folder.glob("*.png")):
        m = re.fullmatch(r"[pv](\d{4})_(.+)_p?(\d+)\.png", f.name)
        if m:
            shots.setdefault(int(m[1]), []).append((int(m[3]), f))
    for n, line in enumerate((folder / "items.tsv").read_text(encoding="utf-8").splitlines(), 1):
        cells = line.split("\t")
        if cells[0] in ("yesno", "open"):
            continue
        ids = (cells[4] if folder.name.startswith("map_") else cells[2]).split(",")
        key = (cells[0] == "choice", *(texts.get(i, i) for i in ids))
        if key in seen:
            continue
        seen.add(key)
        for page, f in sorted(shots.get(n, [])):
            yield f"{ids[0]} p{page}", f


def make_sheets():
    from PIL import Image
    tour, sheets, cover = QA / "tour", QA / "sheets", QA / "cover"
    texts = {r["id"]: r["bytes"] for r in text_table()}
    numbers = dict(line.split("\t") for line in (ROOT / "build/strings.tsv").read_text(encoding="utf-8").splitlines())
    windows = {name: window[0] for name, (window, _) in text_blocks().items() if window}
    shutil.rmtree(cover, ignore_errors=True)
    seen, made = set(), set()
    for folder in sorted(p for p in tour.iterdir() if (p / "done").exists()):
        log = (folder / "log.txt").read_text(encoding="utf-8", errors="replace")
        ids = [i for i in re.findall(r"^TEXT (\S+)", log, re.M) if i in numbers]
        target = cover / folder.name / "log.txt"
        target.parent.mkdir(parents=True)
        target.write_text("".join(f"TEXT {numbers[i]}\n" for i in dict.fromkeys(ids)), encoding="ascii")
        if not (folder / "items.tsv").exists():
            continue
        x, y, w, h = CROPS.get(windows.get(folder.name), DIALOGUE)
        pages = [(label, Image.open(f).convert("RGB").crop((x, y, x + w, y + h)))
                 for label, f in shown_pages(folder, seen, texts)]
        for i in range(0, len(pages), 30):
            path = sheets / f"{folder.name}_{i // 30 + 1:02}_sheet.png"
            sheet(path, pages[i:i+30], 3, 2)
            made.add(path)
    for lang in ("tour", "tour_jp"):
        made |= scene_sheets(QA / lang, QA / lang.replace("tour", "sheets"))
    stale = [f for d in ("sheets", "sheets_jp") for f in (QA / d).glob("*_sheet.png") if f not in made]
    for f in stale:
        f.unlink()
    print(f"{len(made)} sheets, {len(stale)} old ones removed")
    return True


def scene_sheets(tour, sheets):
    """Whole screens at 2x, six to a sheet: the shots a scene's keys asked for."""
    from PIL import Image
    made = set()
    for name in scene_list():
        shots = sorted((tour / name).glob("s[0-9]*.png")) if (tour / name / "done").exists() else []
        for i in range(0, len(shots), 6):
            path = sheets / f"scene_{name}_{i // 6 + 1:02}_sheet.png"
            sheet(path, [(f"{name} {f.stem}", Image.open(f).convert("RGB")) for f in shots[i:i+6]], 2, 2)
            made.add(path)
    return made


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("what", choices=["maps", "texts", "scenes", "sheets"])
    parser.add_argument("names", nargs="*")
    parser.add_argument("--jp", action="store_true", help="scenes: the original disc, as the reviewers' reference")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    if args.jp and args.what != "scenes":
        parser.error("--jp is for scenes: other blocks show the build's own text")
    rom, out = (ORIGINAL, QA / "tour_jp") if args.jp else (BUILD, QA / "tour")
    out.mkdir(parents=True, exist_ok=True)
    if args.what == "sheets":
        ok = make_sheets()
    else:
        print(f"disc: {rom}")
        ok = {"maps": tour_maps, "texts": tour_texts, "scenes": tour_scenes}[args.what](args.names, rom, out, args.force)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
