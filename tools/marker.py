"""Build the diagnostic disc without touching the translation or normal build."""
import argparse
import filecmp
import json
import re
import struct
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import build
import check_rom
import extract
import latin
import windows
from extract import require
from text_ranges import BANKS


def reserve(token, row):
    """windows.reserve, but with the default name's 10 cells: this disc predates the longest-name budget, which
    tests/test_layout.py checks."""
    return 10 if token.startswith("{hero") else windows.reserve(token, row)

OUT = build.ROOT / "work/qa/marker"
NUMBERS = {name: n for n, (name, _, _) in BANKS.items()}
NUMBERS.update(names=38, lore=39, battle_names=133, map=118)
CTRL = re.compile(r"(\{[^}]+\})")
DIGITS = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
FOX = " The quick brown fox jumps over the lazy dog."


def code(i):
    require(0 <= i < 36**3, "marker overflow")
    return "".join(DIGITS[i // n % 36] for n in ([36, 1] if i < 1296 else [1296, 36, 1]))


def marker(r, key, width):
    """Keep all branch origins, targets and VM record lengths stable."""
    if r["id"] in windows.PACKED:
        fields = [key + str(i) for i in range(len(r["jp"]) // 2)]
        return "".join(fields).encode(), fields
    parts = CTRL.split(r["jp"])
    lengths = [len(p.encode("cp932")) if not i % 2 else 0 for i, p in enumerate(parts)]
    limits = []
    for line in re.split(r"\{(?:br|clear)\}", r["jp"]):
        limits.append(width - sum(reserve(m[0], r) for m in windows.VARIABLE.finditer(line)))
    result = bytearray()
    lines = [""]
    used = 0
    for i, part in enumerate(parts):
        if i % 2:
            raw = bytes.fromhex(part[1:-1].split(":")[1]) if ":" in part else b""
            if part in ("{half}", "{full}"):
                # FE converts a two-byte kana to an index. Feeding it ASCII
                # instead prints the heart fallback on the slot summary.
                continue
            result.append(CODES[part[1:-1].split(":")[0]])
            result.extend(raw)
            if part in ("{br}", "{clear}"):
                lines.append("")
                used = 0
            else:
                lines[-1] += "W"*reserve(part, r)
            continue
        n = min(lengths[i], limits[len(lines)-1]-used)
        token = "[" + key + "]" if n >= len(key)+2 else key
        text = (token + FOX)[:n] if part.strip() and n >= len(key) else ""
        used += len(text)
        result.extend(text.encode())
        lines[-1] += text
        if "jumps" in r or "command" in r:
            result.extend(b"\x1a" * (lengths[i]-len(text)))
    require(any(key in line for line in lines), r["id"])
    return bytes(result), lines


CODES = {m[2]: int(m[1], 16) for m in re.finditer(
    r"^([0-9A-F]{2})=\{(\w+)", (build.ROOT/"tbl/jp.tbl").read_text(encoding="utf8"), re.M)}


def patch(tree):
    banks, keyboards = extract.extract(tree)
    extract.script_files(banks, keyboards, "en", True)
    rows = [r for bank in banks.values() for r in bank if not r.get("data")]
    rows.sort(key=lambda r: (r["id"] not in windows.PACKED, r["size"], r["id"]))
    files = {n: bytearray(extract.read(tree, n)) for n in NUMBERS.values()}
    latin.install(files[0])
    (OUT/"ascii.bin").write_bytes(files[0][latin.BASE+32*12:latin.BASE+127*12])
    layouts_by_offset = {}
    for p in struct.unpack_from("<26I", files[3], 0x4dc8):
        off = p - BANKS[3][1]
        w, h = files[3][off+30:off+32]
        x, y = struct.unpack_from("<hh", files[3], off+4)
        dx, dy = struct.unpack_from("<hh", files[3], off+24)
        shift = abs(x) >= 50
        layouts_by_offset[f"{off:04X}"] = [w*3//2, h, 160+dx+(0 if shift else x), 120+dy+y, shift]
    (OUT/"windows.json").write_text(json.dumps(layouts_by_offset), encoding="ascii")
    limits = windows.budgets()
    columns = windows.choice_columns(rows, files[118])
    index = {}
    table = extract.codec()
    tsv = []
    for i, r in enumerate(rows):
        key = {"game_000024": "[", "game_00002C": "]", "game_000034": ".",
               "center_04A90E": "-"}.get(r["id"], code(i))
        group = windows.group(r, columns, files[118])
        width, height = limits[group]
        raw, lines = marker(r, key, width)
        start, size = r["offset"], r["size"]
        require(len(raw) < size, r["id"])
        require(all(len(line) <= width for line in lines), r["id"])
        if "command" in r:
            require(len(raw) == size-1, "VM length changed")
        file = files[NUMBERS[r["id"].rsplit("_", 1)[0]]]
        for a, b in r.get("jumps", []):
            require(raw[a] == 22 and raw[a:a+8] == file[start+a:start+a+8]
                    and raw[b] in (22, 26), "bad branch")
        file[start:start+size] = raw.ljust(size, b"\0")
        decoded, used = table.decode(raw+b"\0", length=len(raw)+1)
        require(used == len(raw)+1 and decoded.endswith("{end}"), r["id"])
        source = [c for c in CTRL.findall(r["jp"]) if c not in ("{half}", "{full}")]
        require([c for c in CTRL.findall(decoded) if c not in ("{nop}", "{end}")] == source, r["id"])
        if group != "packed":
            require(all(page.count("{br}") < height for page in decoded.split("{clear}")), r["id"])
        index[key] = dict(id=r["id"], group=group, hex=raw.hex(), lines=lines)
        jp = re.sub(r"\{(?:br|clear)\}", r"\\n", r["jp"])
        jp = windows.VARIABLE.sub(lambda m: "W"*reserve(m[0], r), jp)
        tsv.append("\t".join([r["id"], group, CTRL.sub("", jp), "\\n".join(lines)]))
    require(len(index) == 10855, "incomplete markers")
    require(set(limits) == {entry["group"] for entry in index.values()}, "unused window group")
    (OUT/"text.tsv").write_text("\n".join(tsv)+"\n", encoding="utf8")
    for n, data in files.items():
        path = next(tree.glob(f"SUB*/DAT{n:03}.BIN")) if n else tree/"SLPS_025.97"
        require(len(data) == path.stat().st_size, str(path))
        path.write_bytes(data)
    (OUT/"index.json").write_text(json.dumps(index, indent=1), encoding="utf8")
    print(f"{len(index)} unique markers across {len(files)} files")


def skill(script, *args):
    subprocess.run([sys.executable, "-X", "utf8", "tools/skill.py", script, *args],
                   cwd=build.ROOT, check=True)


def viewer():
    tests = {
        "ascii": b"\x05".join(bytes(range(n, min(127, n+25))) for n in range(32, 127, 25)),
        "spaces": b"The  quick  brown  fox jumps\x05gyp jq _ # * @ % M W w m",
        "edges": b"\x03\x06".join(b"\x05".join(
            (f"[{p}{i}] " + "1234567890"*2 + "Mwy").encode() for i in range(4)) for p in range(6)),
        "names": b"\x08  hero\x05\x09\x01 spirit\x05\x11\x01\x00 item\x05\x12\x01 magic",
    }
    batch = OUT/"viewer.tsv"
    batch.write_text("".join(f"{name}\t{raw.hex()}\n" for name, raw in tests.items()), encoding="ascii")
    skill("emu.py", OUT/build.CUE, "--out", OUT/"viewer", "--debugger",
          "--script", "tools/debug/viewer.lua", "--var", f"VIEW_FILE='{batch.as_posix()}'",
          "--frames", "3500")
    log = (OUT/"viewer/log.txt").read_text(encoding="utf8")
    require("VIEWER_DONE count=4" in log, "viewer did not finish")
    for i, (name, raw) in enumerate(tests.items(), 1):
        for page, payload in enumerate(raw.split(b"\x03\x06"), 1):
            path = OUT/f"viewer/v{i:04}_{name}_p{page}.png"
            require(path.is_file(), str(path))
            if name != "names":
                verify_ink(path, payload.split(b"\x05"), 46, 165)


def verify_ink(path, lines, x, y, corner=False):
    """Check actual post-upload pixels including blank cells, line pitch and descenders."""
    from PIL import Image
    font = (OUT/"ascii.bin").read_bytes()
    with Image.open(path) as image:
        pixels = image.convert("RGB").load()
    for j, line in enumerate(lines):
        for i, codepoint in enumerate(line):
            base = (codepoint-32)*12
            for row in range(11):
                actual = sum((min(pixels[x+8*i+k, y+14*j+row][:2]) >= 100) << (7-k) for k in range(8))
                # On 8x4 boxes a frame highlight may touch either top corner.
                expected = font[base+row]
                if corner and not (j or row):
                    actual &= {0: 0x7F, 11: 0xFE}.get(i, 0xFF) | expected
                require(actual == expected, f"{path}: ink mismatch at {i},{j} row {row}")


# Additional field-specific ruler lines in the game's own windows. The
# primary tour supplies native list, slot and equipment shots separately.
PROBES = {
    "4E34": ["keyboard_help", "training"], "4ED0": ["ending"],
    "51F0": ["description"], "4F98": ["side"], "5128": ["effect"],
    "53C4": ["label"], "5460": ["hud", "ability"], "55AC": ["name", "spell"],
    "5328": ["weapon"], "508C": ["card"], "51C4": ["area", "slot"],
    "528C": ["spirit"], "5830": ["bestiary"],
}


def layout(item, tags):
    off, (width, height, x, y, centered) = item
    folder = OUT/"layout"/off
    folder.mkdir(exist_ok=True, parents=True)
    batch = folder/"probe.tsv"
    tag = (off + FOX)[:width].encode()
    raw = b"\x05".join(tag[:-1]+b"M" if width > 4 else tag for _ in range(height))
    probes = {"window": raw}
    for group in PROBES.get(off, []):
        w, h = windows.budgets()[group]
        require(w <= width and h <= height, f"{group} does not fit {off}")
        tag = tags[group]
        line = (f"[{tag}]" if w >= len(tag)+2 else tag) + FOX
        probes[group] = b"\x05".join(line[:w].encode() for _ in range(h))
    batch.write_text("".join(f"{k}\t{v.hex()}011e\n" for k, v in probes.items()), encoding="ascii")
    shift = ["--var", "VIEW_CENTER=1"] if centered else []
    skill("emu.py", OUT/build.CUE, "--out", folder, "--debugger",
          "--script", "tools/debug/viewer.lua", "--var", f"VIEW_FILE='{batch.as_posix()}'",
          "--var", f"VIEW_BOX=0x{off}", "--var", "VIEW_LAYER=1", *shift, "--frames", "2200")
    log = (folder/"log.txt").read_text(encoding="utf8")
    require("VIEW_BOX " + off in log and f"VIEWER_DONE count={len(probes)} " in log, off)
    for k, payload in probes.items():
        verify_ink(folder/f"{k}_ink.png", payload.split(b"\x05"), x, y, width == 12)


def layouts():
    tags = {}
    for tag, entry in json.loads((OUT/"index.json").read_text()).items():
        tags.setdefault(entry["group"], tag)
    with ThreadPoolExecutor(max_workers=3) as pool:
        list(pool.map(lambda item: layout(item, tags), json.loads((OUT/"windows.json").read_text()).items()))


def disc():
    check_rom.check()
    OUT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=OUT) as temp:
        folder = Path(temp)
        build.unpack(folder)
        patch(folder/"tree")
        build.pack(folder)
        # Verify the packed payload, including fixed slots with no known callers.
        subprocess.run([build.MKPSXISO/"dumpsxiso.exe", "-q", "-x", "verify", build.CUE],
                       cwd=folder, check=True)
        for n in NUMBERS.values():
            path = "SLPS_025.97" if not n else f"SUB*/DAT{n:03}.BIN"
            src, = (folder/"tree").glob(path)
            dst = folder/"verify"/src.relative_to(folder/"tree")
            require(filecmp.cmp(src, dst, shallow=False), f"disc mismatch for {src}")
        for name in (build.IMAGE, build.CUE):
            (folder/name).replace(OUT/name)


def scene(name, target, *args):
    skill("emu.py", OUT/build.CUE, "--out", OUT/name, "--debugger", "--smoke",
          "--script", "tools/debug/measure.lua", "--var", f"SCENE='{target}'", *args)


def choices(name, columns):
    values = []
    for y, split in enumerate(columns):
        for x, length in ([(0, 28)] if not split else [(0, split*3//2), (split, (19-split)*3//2)]):
            label = f"[{x}{y}]"
            text = (label + FOX)[:length-1] + "M"
            values.append(f"{{{x},{y},'{text}'}}")
    scene(name, "dng_tower_1f", "--var", "CHOICES={" + ",".join(values) + "}", "--frames", "1750")
    log = (OUT/name/"log.txt").read_text(encoding="utf8")
    require(log.count("BOX 801574CC") == len(values), name)


def check():
    skill("emu.py", OUT/build.CUE, "--out", OUT/"smoke", "--route", "tools/routes/boot.txt", "--smoke")
    skill("scene_states.py", "regen", "tools/debug/scenes.tsv", "--rom", OUT/build.CUE,
          "--warp", "tools/debug/measure.lua", "--out", OUT/"tour", "--jobs", "3", "--debugger")
    for name in ("center_parameter", "center_data"):
        scene(name, name, "--var", "MKEYS='cccccccccccccc'", "--frames", "3030")
    # A successful warp alone doesn't prove the marker reached the renderer.
    index = json.loads((OUT/"index.json").read_text(encoding="utf8"))
    for scene_dir, group in [
        ("center_parameter", "packed"), ("center_data", "hero"),
        ("tour/_run/title_config", "config"), ("tour/_run/center_item_equip", "item"),
        ("tour/_run/center_bestiary_list", "rank"), ("tour/_run/battle_normal", "battle"),
    ]:
        log = (OUT/scene_dir/"log.txt").read_text(encoding="utf8")
        require(any(row["group"] == group and row["lines"][0].rstrip() in log
                    for row in index.values() if row["lines"][0].strip()), f"{scene_dir}: no {group} marker")
    lore = (OUT/"tour/_run/center_bestiary_lore/log.txt").read_text(encoding="utf8")
    require(" 1 17x3 " in lore, "bestiary detail not reached")
    choices("choice", [0]*4)
    choices("columns", [4, 7, 9])
    viewer()
    layouts()
    skill("boxes.py", OUT/"text.tsv", windows.BOXES)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    disc()
    if args.check:
        check()
