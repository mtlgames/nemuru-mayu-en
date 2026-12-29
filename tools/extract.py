"""Dump source text once, or verify the committed script against a clean disc."""
import argparse
import json
import re
import struct
import tempfile
from collections import Counter, defaultdict
from pathlib import Path

import build
import check_rom
from tbl import Table
from text_ranges import BANKS

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "script"
KEYBOARDS = ROOT / "tbl" / "keyboard.json"


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def codec():
    # Keep the game-specific controls in git. CP932 supplies the glyph table.
    lines = (ROOT / "tbl/jp.tbl").read_text(encoding="utf8").splitlines()
    codes = [*range(32, 127), *range(0xA1, 0xE0)]
    codes.extend(a * 256 + b for a in (*range(0x81, 0xA0), *range(0xE0, 0xF0))
                 for b in range(0x40, 0xFD))
    for number in codes:
        code = number.to_bytes(1 if number < 256 else 2, "big")
        try:
            glyph = code.decode("cp932")
        except UnicodeDecodeError:
            continue
        lines.append(f"{code.hex()}={glyph}")
    return Table(lines)


def read(tree, number):
    if number == 0:
        return (tree / "SLPS_025.97").read_bytes()
    path, = tree.glob(f"SUB*/DAT{number:03}.BIN")
    return path.read_bytes()


def word(data, offset):
    return struct.unpack_from("<I", data, offset)[0]


def row(table, bank, data, start, end, box, *, capacity=None, **extra):
    """end is exclusive. Include the NUL in the proof, omit it from the translation."""
    key = f"{bank}_{start:06X}"
    raw = data[start:end]
    require(raw and raw[-1] == 0, f"{key}: missing terminator")
    jp, used = table.decode(raw, length=len(raw))
    require(used == len(raw) and jp.endswith("{end}") and jp.count("{end}") == 1,
            f"{key}: malformed message {jp[:80]}")
    require(table.encode(jp) == raw, f"{key}: failed roundtrip")
    jp = jp[:-5]
    if "{branch:" in jp or "{jump:" in jp:
        # Offsets are relative to the opcode itself. Record both ends for relocation.
        edges = []
        for m in re.finditer(r"\{(?:branch|jump):(\w+)\}", jp):
            origin = len(table.encode(jp[:m.start()]))
            target = origin + int.from_bytes(bytes.fromhex(m[1][:4]), "little", signed=True)
            require(0 <= target < len(raw), f"{key}: external message jump")
            edges.append([origin, target])
        extra["jumps"] = edges
    return dict(id=key, offset=start, size=len(raw), max=capacity if capacity is not None else len(raw)-1,
                box=box, jp=jp, **extra)


def pointers(data, base, offsets):
    """Local address literals, including packed tables, and short MIPS address loads."""
    refs = defaultdict(list)
    for match in re.finditer(b"\x80", data):
        p = match.start() - 3
        if p >= 0:
            target = word(data, p) - base
            # A low halfword of LUI accidentally forms several addresses
            # together with the previous instruction's high halfword.
            if p % 4 == 2 and p+6 <= len(data) and word(data, p+2) >> 21 == 15 << 5:
                continue
            if target in offsets:
                refs[target].append(p)
    for p in range(0, len(data)-3, 4):
        hi = word(data, p)
        if hi >> 26 != 15 or not 0x8000 <= hi & 65535 <= 0x8020:
            continue
        reg = hi >> 16 & 31
        for q in range(p+4, min(p+36, len(data)-3), 4):
            lo = word(data, q)
            op = lo >> 26
            if op in (9, 13) and lo >> 21 & 31 == reg:
                value = (hi & 65535) << 16
                value += (lo & 65535) - (65536 if op == 9 and lo & 32768 else 0)
                if value-base in offsets:
                    refs[value-base].append([p, q])
                # Both sides of a branch can consume the same high half.
                if lo >> 16 & 31 == reg:
                    break
            if op == 15 and lo >> 16 & 31 == reg:
                break
    return refs


def overlay(table, number, data):
    bank, base, pools = BANKS[number]
    ranges = sorted((a, b, box) for box, group in pools.items() for a, b in group)
    last = 0
    rows = []
    for a, b, box in ranges:
        require(last <= a < b <= len(data), f"{bank}: invalid pool {a:#x}")
        last = b
        while a < b:
            if data[a] == 0:  # linker alignment
                a += 1
                continue
            _, size = table.decode(data, a, maxlen=b-a)
            require(a+size <= b, f"{bank}: string crosses pool end {b:#x}")
            rows.append(row(table, bank, data, a, a+size, box))
            a += size
    starts = {r["offset"] for r in rows}
    refs = pointers(data, base, starts)
    for r in rows:
        r["ptr"] = refs[r["offset"]]
        if r["id"] == "exe_06C288":
            r["data"] = "ASCII to full-width conversion table"
        if not re.sub(r"\{[^}]+\}", "", r["jp"]):
            r["data"] = "control-only template"
        if not r["jp"].strip("　"):
            r["data"] = "blank field"
    if number == 0:
        # Independent proof for indexed references, including duplicate entries.
        for start, count, stride in [(0x51F68, 110, 4), (0x1B88, 355, 12), (0x608C, 214, 8),
                                     (0x62534, 24, 4), (0x62658, 29, 4), (0x62764, 20, 4)]:
            for p in range(start, start+stride*count, stride):
                target = word(data, p)-base
                # The empty string between the two skill lists.
                require(target in starts or (target == 0x6C4A0 and data[target] == 0),
                        f"uncovered EXE pointer {p:#x} -> {target:#x}")
    return rows


def keyboard(table, number, data):
    if number == 0:
        entries = []
        for a, b, little in [(0x62210, 0x62446, False), (0x699D4, 0x69A16, True)]:
            raw = data[a:b]
            if little:  # SDK table of u16 punctuation codes
                raw = b"".join(pair[::-1] for pair in (raw[k:k+2] for k in range(0, len(raw), 2)))
            jp, used = table.decode(raw, length=len(raw))
            require(used == len(raw) and table.encode(jp) == raw, "EXE glyph map roundtrip")
            entries.append(dict(offset=a, little_endian=little, jp=jp))
        return entries
    start = {9: 0x30E98, 15: 0x58790}[number]
    pos = start
    pages = []
    for _ in range(48):
        size = 100 * data[pos]
        pos += 1
        raw = data[pos:pos+size]
        jp, used = table.decode(raw, length=size)
        require(used == size and len(jp)*2 == size and table.encode(jp) == raw,
                f"keyboard at {pos:#x} failed roundtrip")
        pages.append(dict(offset=pos, jp=jp))
        pos += size
    require(pos == start+0x26DC, "bad keyboard extent")
    return pages


def enemies(table, tree, center):
    names = read(tree, 38)
    require(len(names) == 700*24, "bad name table")
    for pos in range(0, len(names), 24):
        stop = names.index(0, pos, pos+23)
        require(not any(names[stop:pos+23]), "bad name padding")
        yield row(table, "names", names, pos, stop+1, "enemy", capacity=22, enemy=pos//24)

    lore = read(tree, 39)
    pos = 0
    for i in range(630):
        offset, size = struct.unpack_from("<II", center, 0x546E8+i*8)
        require(offset-pos in (0, 2) and not any(lore[pos:offset]), f"record padding {i}")
        pos = offset
        portrait = pos + word(lore, pos)
        require(pos+55 < portrait < pos+size and
                lore[portrait:portrait+4] == b"\x00\x01\x01\x00", f"portrait {i}")
        require(lore[pos+4:pos+28] == names[i*24:i*24+23]+b"\0", f"name mismatch {i}")
        yield row(table, "lore", lore, pos+4, lore.index(0, pos+4, pos+28)+1,
                  "enemy", capacity=23, enemy=i)
        stop = lore.index(0, pos+55, portrait)
        require(portrait-stop in (3, 4) and not any(lore[stop:portrait]), f"lore padding {i}")
        yield row(table, "lore", lore, pos+55, stop+1, "bestiary", enemy=i)
        pos += size
    require(pos == len(lore), "incomplete bestiary")

    index, battle = read(tree, 124), read(tree, 133)
    require(len(index) == 504*20 and index[-20:] == b"\xff\xff"+bytes(18), "missing enemy sentinel")
    seen = set()
    for k in range(0, len(index)-20, 20):
        i, _, pos, size, next_pos, _ = struct.unpack_from("<HHIIII", index, k)
        start = pos+0x44
        require(pos not in seen and start+24 <= pos+size == next_pos <= len(battle),
                f"battle record {k//20}")
        seen.add(pos)
        stop = battle.index(0, start, start+24)
        require(start < stop and not any(battle[stop:start+24]), f"battle name {i}")
        require(battle[start:start+24] == names[i*24:i*24+23]+b"\0", f"battle name mismatch {i}")
        yield row(table, "battle_names", battle, start, stop+1, "enemy", capacity=23, enemy=i)
    # The index omits two complete records. Independently sweep for the header
    # (size, part count, stat, -1) to catch all physical copies.
    headers = {m.start()-4 for m in re.finditer(rb"[\x02-\x08]\x00..\xff{4}", battle, re.S)
               if m.start() >= 4 and 0x1000 < word(battle, m.start()-4) < 0x40000}
    unindexed = {0xCFE98: 0, 0x17F1E20: 54}
    require(headers == seen | unindexed.keys() and not seen.intersection(unindexed),
            "battle record coverage mismatch")
    for pos, i in unindexed.items():
        start = pos+0x44
        require(battle[start:start+24] == names[i*24:i*24+23]+b"\0", f"unindexed enemy {i}")
        yield row(table, "battle_names", battle, start, battle.index(0, start, start+24)+1,
                  "enemy", capacity=23, enemy=i, indexed=False)


def map_blocks(dungeon, data):
    for i in range(110):
        words = struct.unpack_from("<10I", dungeon, 0x8F328 + i*40)
        start = words[2] & 0x7FFFFFF
        end = start + (words[8] & 0x1FFFF)
        boundary = (words[3] & 0x7FFFFFF) or (
            word(dungeon, 0x8F328 + (i+1)*40) & 0x7FFFFFF if i < 109 else len(data))
        require(0 <= start < end == boundary <= len(data), f"map {i}: bad event range")
        yield i, start, end


def event_fields(data, p, end):
    """One possible VM instruction. Return (start, NUL-inclusive end, length width)."""
    op = data[p]
    if p+3 > end:
        return []
    if op == 0x3A:
        count = data[p+1]
        if not 1 <= count <= 16 or count != data[p+2]:
            return []
        pos = p+3
        fields = []
        for _ in range(count):
            pos += 5  # four layout/selection bytes and a length
            if pos >= end:
                return []
            stop = pos + data[pos-1]
            if stop >= end or stop == pos or data[stop]:
                return []
            fields.append((pos, stop+1, 1))
            pos = stop+1
        return fields
    width = 2 if op == 0x42 else 1
    pos = p+1+width
    stop = pos + int.from_bytes(data[p+1:pos], "little")
    if stop >= end or stop == pos or data[stop]:
        return []
    return [(pos, stop+1, width)]


# Require actual text in a VM operand. A 42 03 00 sequence also occurs at
# the end of a sentence (。{press}{end}), followed by unrelated instructions.
GLYPH = rb"[\x81-\x84\x88-\x98][\x40-\x7e\x80-\xfc]"
RUN = re.compile(rb"(?:" + GLYPH + rb"){3,}")
ENDING = re.compile(RUN.pattern + rb"[\x03\x06]{0,2}\x00")


def check_runs(number, data, rows):
    """Independent full-bank sweep, including the overlays with no text pools."""
    # Non-text hits in image/CLUT data, a partial duplicate of the LP description
    # at center+45669, and two MIPS instruction sequences in center.
    excluded = {4: {0x156BF, 0x21B10, 0x2D0E3},
                15: {0x1F66A, 0x2E2E6, 0x781D7, 0x7C25F}, 44: {0x55CDE}}
    found = set()
    covered = bytearray(len(data))
    for r in rows:
        a, n = r["offset"], r["size"]
        covered[a:a+n] = b"\x01"*n
    for match in ENDING.finditer(data):
        try:
            match[0].decode("cp932")
        except UnicodeDecodeError:
            continue
        if not covered[match.start()]:
            found.add(match.start())
    require(found == excluded.get(number, set()), f"DAT{number}: unexplained runs {sorted(found)}")


def maps(table, dungeon, data):
    result = {}
    counts = Counter()
    for i, start, end in map_blocks(dungeon, data):
        rows = []
        cursor = start
        for match in re.compile(rb"[\x10\x3a\x3b\x42]").finditer(data, start, end):
            p = match.start()
            if p < cursor:
                continue  # never reinterpret dialogue operands as VM instructions
            fields = event_fields(data, p, end)
            if not fields:
                continue
            candidates = []
            for a, b, width in fields:
                jp, used = table.decode(data[a:b], length=b-a)
                if (used != b-a or not jp.endswith("{end}") or jp.count("{end}") != 1
                        or "[" in jp or not re.search(r"[\u3000-\u9fff\uff01-\uff60]", jp)):
                    break
                candidates.append((a, b, width))
            else:
                for a, b, width in candidates:
                    box = "choice" if data[p] == 0x3A else "dialogue"
                    rows.append(row(table, "map", data, a, b, box, command=p, length_width=width))
                    counts[data[p]] += 1
                    cursor = b
        if rows:
            result[f"map_{i:03}"] = rows
    require(counts == {16: 5543, 58: 226, 59: 41, 66: 212}, f"VM counts {counts}")
    # Scan the whole archive, including bytes outside the event blocks.
    cursor = 0
    for r in [r for block in result.values() for r in block] + [dict(offset=len(data), size=0)]:
        for match in RUN.finditer(data, cursor, r["offset"]):
            # A run of little-endian offsets 4C82, 4C84, ... masquerades as SJIS.
            require(match.start() == 0x531718 and match[0] == bytes.fromhex("824c844c8c4c8e4c904c"),
                    f"uncovered map text at {match.start():#x}")
        cursor = r["offset"] + r["size"]
    return result


def extract(tree):
    table = codec()
    banks, keyboards = {}, {}
    for number, (name, _, _) in BANKS.items():
        data = read(tree, number)
        banks[name] = overlay(table, number, data)
        check_runs(number, data, banks[name])
        if number in (0, 9, 15):
            keyboards[name] = keyboard(table, number, data)
    for number in (2, 8, 97, 98, 99, 102, 110, 111):
        check_runs(number, read(tree, number), [])
    require(len(banks) == 19 and sum(map(len, banks.values())) == 2381 and
            sum(r["size"] for bank in banks.values() for r in bank) == 161758,
            "overlay coverage mismatch")
    require([r["jp"] for r in keyboards["prolog"]] == [r["jp"] for r in keyboards["center"]],
            "keyboard copies differ")
    for entry in enemies(table, tree, read(tree, 15)):
        name = entry["id"].rsplit("_", 1)[0]
        banks.setdefault(name, []).append(entry)
    banks.update(maps(table, read(tree, 44), read(tree, 118)))
    rows = [r for bank in banks.values() for r in bank]
    require(len(rows) == len({r["id"] for r in rows}) == 10868, "duplicate or missing IDs")
    require(sum(r["size"] for r in rows) == 814770, "source byte coverage mismatch")
    return banks, keyboards


def script_files(banks, keyboards, lang, check, folder=SCRIPT, keyboard_file=KEYBOARDS):
    """Check immutable fields only, so translation and review never invalidate this gate."""
    require(re.fullmatch("[a-z]{2,3}", lang) and lang not in ("id", "jp", "max", "box", "ptr"),
            f"invalid target language {lang!r}")
    files = {folder / f"{name}.json": rows for name, rows in banks.items()}
    if check:
        require(set(folder.glob("*.json")) == set(files), "missing or unexpected script bank")
        for path, rows in files.items():
            saved = json.loads(path.read_text(encoding="utf8"))
            require(len(rows) == len(saved), f"{path.name}: wrong row count")
            for original, current in zip(rows, saved):
                for key, value in original.items():
                    require(current.get(key) == value, f"{original['id']}: {key} differs from disc")
                require(isinstance(current.get(lang), str), f"{original['id']}: missing {lang} field")
        require(json.loads(keyboard_file.read_text(encoding="utf8")) == keyboards,
                "keyboard data differs from disc")
        return

    require(not keyboard_file.exists() and not any(folder.glob("*.json")),
            "existing script or keyboard dump, refusing to overwrite. Use --check to verify")
    folder.mkdir(parents=True, exist_ok=True)
    for path, rows in files.items():
        files[path] = [{**r, lang: "", "status": "data" if "data" in r else "todo", "notes": ""}
                       for r in rows]
    files[keyboard_file] = keyboards
    for path, contents in files.items():
        with path.open("x", encoding="utf8", newline="\n") as stream:
            json.dump(contents, stream, ensure_ascii=False, indent=1)
            stream.write("\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="verify source fields without writing")
    parser.add_argument("--lang", default="en", help="target field (default en)")
    args = parser.parse_args()
    check_rom.check()
    with tempfile.TemporaryDirectory() as temp:
        build.unpack(Path(temp))
        banks, keyboards = extract(Path(temp) / "tree")
    script_files(banks, keyboards, args.lang, args.check)
    action = "verified" if args.check else "extracted"
    rows = [r for bank in banks.values() for r in bank]
    print(f"{action} {len(banks)} banks, {len(rows):,} strings ({sum(r['size'] for r in rows):,} "
          f"bytes), {sum('data' in r for r in rows)} data rows, 2 keyboards and EXE glyph maps")
    print("roundtrip and coverage OK")


if __name__ == "__main__":
    main()
