"""Write the English into an unpacked copy of the disc.

Nothing changes size and nothing moves on the disc. See docs/re/insertion.md.
  * map messages stay in their VM operands, packed with the dictionary; the few that still don't fit are
    reached by a code that points out of line;
  * overlay and EXE strings are repacked in their own pools, with the overflow in the unused kanji font;
  * narrow and tiny letters replace kanji glyphs, so two of them cost two bytes like any kanji.
"""
import json
import struct
import subprocess
from pathlib import Path

import dictionary
import encode
import extract
import latin
import layout
import windows
from extract import require
from text_ranges import BANKS

ROOT = Path(__file__).resolve().parents[1]
ARMIPS = ROOT / "tools/armips/armips.exe"
EXE_BASE = 0x8000F800
GAME_BASE = 0x80147390
FREE = (0x80063C10, 0x800703B4)  # both kanji glyph tables, resident at all times
CODE_ROOM, SCAN_ROOM = 0x300, 0x400
ALIASES = 16  # dictionary slots held back for whole messages whose operand has room for one code only
ENEMY_BANKS = {"names": 38, "lore": 39, "battle_names": 133}


def self_wrapping():
    """Text groups that the box engine wraps itself (docs/boxes.tsv), as opposed to fields drawn directly."""
    lines = windows.BOXES.read_text(encoding="utf8").splitlines()
    return {line.split("\t")[0] for line in lines if not line.startswith("#") and line.split("\t")[1] == "self"}


def script():
    banks = {f.stem: json.loads(f.read_text(encoding="utf-8")) for f in sorted((ROOT / "script").glob("*.json"))}
    for name, rows in banks.items():
        require(all("en" in r for r in rows), f"{name}: rows without en")
    return banks


class Disc:
    """The files of the unpacked tree. Every write is remembered, for the range check."""

    def __init__(self, tree):
        self.tree, self.data, self.original, self.spans = tree, {}, {}, {}

    def path(self, number):
        return self.tree / "SLPS_025.97" if not number else next(self.tree.glob(f"SUB*/DAT{number:03}.*"))  # .BIN, or .STR for a movie

    def get(self, number):
        if number not in self.data:
            self.data[number] = bytearray(self.path(number).read_bytes())
            self.original[number] = bytes(self.data[number])
        return self.data[number]

    def write(self, number, offset, raw):
        data = self.get(number)
        require(0 <= offset and offset + len(raw) <= len(data), f"DAT{number:03}: write past the end at {offset:#x}")
        data[offset:offset+len(raw)] = raw
        self.allow(number, offset, offset + len(raw))

    def allow(self, number, start, end):
        self.spans.setdefault(number, []).append((start, end))

    def save(self):
        for number, data in self.data.items():
            path = self.path(number)
            require(len(data) == path.stat().st_size, f"{path.name}: size changed")
            path.write_bytes(data)


class Arena:
    """Free RAM inside the EXE, handed out from the bottom."""

    def __init__(self, start, end):
        self.next, self.end, self.seen = start, end, {}

    def take(self, size, align=4):
        at = (self.next + align - 1) & -align
        require(at + size <= self.end, f"out of free space in the EXE by {at + size - self.end} bytes")
        self.next = at + size
        return at

    def put(self, disc, raw):
        """Store a string once, return its address."""
        if raw not in self.seen:
            self.seen[raw] = self.take(len(raw), 1)
            disc.write(0, self.seen[raw] - EXE_BASE, raw)
        return self.seen[raw]


def repoint(disc, number, base, row, address):
    data = disc.get(number)
    for ref in row["ptr"]:
        if isinstance(ref, list):
            high, low = ref
            signed = extract.word(data, low) >> 26 == 9  # addiu sign-extends its half, ori does not
            half = (address + (0x8000 if signed else 0)) >> 16
            disc.write(number, high, struct.pack("<H", half))
            disc.write(number, low, struct.pack("<H", address & 0xFFFF))
        else:
            require(extract.word(data, ref) == base + row["offset"], f"{row['id']}: stale pointer at {ref:#x}")
            disc.write(number, ref, struct.pack("<I", address))


def jumps(row, raw):
    """Recompute the relative offsets of the conditional jumps (16) from where they landed."""
    if "jumps" not in row:
        return raw
    origins = [a for a, _ in row["jumps"]]
    at, i = [], 0
    while True:  # controls are found by walking, so an argument byte is never taken for one
        i = raw.find(b"\x16", i)
        if i < 0:
            break
        at.append(i)
        i += 8
    require(len(at) == len(origins), f"{row['id']}: {len(at)} jumps, expected {len(origins)}")
    out = bytearray(raw)
    for k, (_, target) in enumerate(row["jumps"]):
        if target in origins:
            new = at[origins.index(target)]
        else:  # the last jump lands on the closing blank
            require(target >= row["size"] - 4, f"{row['id']}: jump into the text")
            new = len(raw)
        out[at[k]+1:at[k]+3] = struct.pack("<h", new - at[k])
    return bytes(out)


def pool(disc, arena, number, base, rows, encoded):
    """Refill one overlay's or the EXE's string pools."""
    data = disc.get(number)
    movable, fixed = [], []
    for i, row in enumerate(rows):
        if row["id"] not in encoded:
            continue
        follower = rows[i+1] if i + 1 < len(rows) else None
        # A referenced string right before unreferenced ones heads a table indexed by stride.
        heads = follower and not follower["ptr"] and follower["offset"] - row["offset"] - row["size"] < 4
        plain = row["ptr"] and all(isinstance(p, int) for p in row["ptr"])
        (movable if plain and not heads else fixed).append(row)

    taken = sorted(r["offset"] for r in rows)
    spans = []
    for row in movable:
        start, end = row["offset"], row["offset"] + row["size"]
        aligned = (end + 3) & -4
        later = [t for t in taken if t >= end]
        if aligned <= len(data) and not any(data[end:aligned]) and (not later or later[0] >= aligned):
            end = aligned
        if spans and spans[-1][1] == start:
            spans[-1][1] = end
        else:
            spans.append([start, end])
    for start, end in spans:
        disc.write(number, start, bytes(end - start))

    spilled = 0
    for row in sorted(movable, key=lambda r: (-len(encoded[r["id"]]), r["offset"])):
        raw = encoded[row["id"]]
        for span in spans:
            at = (span[0] + 3) & -4
            if at + len(raw) <= span[1]:
                disc.write(number, at, raw)
                span[0] = at + len(raw)
                repoint(disc, number, base, row, base + at)
                break
        else:
            repoint(disc, number, base, row, arena.put(disc, raw))
            spilled += len(raw)

    for row in fixed:
        raw = encoded[row["id"]]
        if len(raw) <= row["size"]:
            disc.write(number, row["offset"], raw.ljust(row["size"], b"\0"))
        else:
            require(row["ptr"], f"{row['id']}: {len(raw)} bytes in a fixed {row['size']}-byte slot, no pointer")
            repoint(disc, number, base, row, arena.put(disc, raw))
            spilled += len(raw)
    return spilled


def texts(tree):
    """Write every translated string, the fonts and the engine hook. Returns the Disc."""
    banks = script()
    disc = Disc(tree)
    rows = [r for bank in banks.values() for r in bank if encode.english(r)]
    maps = [r for r in rows if "command" in r]
    lore = [r for r in rows if r["id"].startswith("lore_") and r["box"] == "bestiary"]

    wrapping = self_wrapping()
    # Everything drawn by the box engine, which knows the dictionary codes.
    boxed = maps + lore + [r for r in rows if "command" not in r and layout.group(r) in wrapping]
    pieces = [piece for r in boxed if encode.style(r) == "plain"
              for control, piece in encode.split(encode.composed(r)) if not control]
    words = dictionary.build(pieces, reserve=ALIASES)
    pack = dictionary.Packer(words)

    glyphs = encode.Glyphs()
    boxed_ids = {r["id"] for r in boxed}
    encoded = {r["id"]: jumps(r, encode.encode(r, glyphs, pack if r["id"] in boxed_ids else None)) for r in rows}

    entries = [w.encode("cp932") for w in words]
    rooms = description_rooms(disc, lore)
    external, alias = [r for r in lore if len(encoded[r["id"]]) > rooms[r["id"]]], {}
    for r in maps:
        raw = encoded[r["id"]]
        if len(raw) >= r["size"]:
            if r["size"] >= 4:
                external.append(r)
            else:
                require(r["size"] == 3, f"{r['id']}: no room for a code")
                if raw not in alias:
                    alias[raw] = len(entries)
                    entries.append(raw)
    require(len(entries) <= dictionary.SIZE, f"{len(entries)} dictionary entries")
    require(all(0 not in e for e in entries), "NUL inside a dictionary entry")

    font = glyphs.bitmaps()
    arena = Arena(*FREE)
    arena.take(len(font), 1)
    disc.write(0, FREE[0] - EXE_BASE, font)
    code = arena.take(CODE_ROOM)
    offsets = arena.take(dictionary.SIZE * 2)
    stored = arena.take(sum(len(e) + 1 for e in entries), 1)
    table = arena.take(len(external) * 4)
    scan = arena.take(SCAN_ROOM)
    at = 0
    for i, entry in enumerate(entries):
        disc.write(0, offsets - EXE_BASE + 2 * i, struct.pack("<H", at))
        disc.write(0, stored - EXE_BASE + at, entry + b"\0")
        at += len(entry) + 1

    index = {}
    for i, r in enumerate(external):
        index[r["id"]] = bytes([4, i % 255 + 1, i // 255 + 1])
        address = arena.put(disc, encoded[r["id"]] + b"\0")
        disc.write(0, table - EXE_BASE + 4 * i, struct.pack("<I", address))

    mapfile = disc.get(118)
    for r in maps:
        raw, size = encoded[r["id"]], r["size"]
        require(mapfile[r["offset"]-r["length_width"]:r["offset"]] ==
                (size - 1).to_bytes(r["length_width"], "little"), f"{r['id']}: operand length")
        if r["id"] in index:
            raw = index[r["id"]]
        elif len(raw) >= size:
            i = alias[raw]
            raw = bytes([dictionary.CODES[i // 255], i % 255 + 1])
        disc.write(118, r["offset"], raw.ljust(size, b"\0"))

    latin.install(disc.get(0))
    disc.allow(0, latin.BASE, latin.BASE + 128 * 12)

    spilled = 0
    for number, (name, base, _) in BANKS.items():
        bank = {r["id"]: encoded[r["id"]] + b"\0" for r in banks[name] if r["id"] in encoded}
        spilled += pool(disc, arena, number, base, banks[name], bank)

    enemy_banks(disc, banks, encoded | {r["id"]: index[r["id"]] for r in lore if r["id"] in index})
    hook(disc, code=code, offsets=offsets, stored=stored, table=table, scan=scan)
    print(f"{len(encoded)} strings; {len(words)} words and {len(alias)} aliases in the dictionary, "
          f"{len(external)} map messages out of line; {len(glyphs.index)} narrow glyphs; "
          f"{spilled} bytes of menu text moved to the EXE; {FREE[1] - arena.next} bytes free")
    return disc


def description_rooms(disc, rows):
    """A description may use the zeros up to its portrait, keeping three, as the original does."""
    records, lore, rooms = disc.get(15), disc.get(39), {}
    for row in rows:
        start, _ = struct.unpack_from("<II", records, 0x546E8 + 8 * row["enemy"])
        rooms[row["id"]] = start + extract.word(lore, start) - row["offset"] - 3
    return rooms


def enemy_banks(disc, banks, encoded):
    """Enemy names sit in fixed fields."""
    rooms = description_rooms(disc, [r for r in banks["lore"] if r["box"] == "bestiary"])
    for name, number in ENEMY_BANKS.items():
        for row in banks[name]:
            if row["id"] not in encoded:
                continue
            raw = encoded[row["id"]]
            if row["box"] == "bestiary":
                field = rooms[row["id"]] + 3
            else:
                require(len(raw) <= row["max"], f"{row['id']}: {len(raw)} bytes, field holds {row['max']}")
                field = row["max"] + 1
            disc.write(number, row["offset"], raw.ljust(field, b"\0"))


def hook(disc, *, code, offsets, stored, table, scan):
    """Assemble asm/hook.asm over the EXE and game.bin."""
    disc.save()
    exe, game = disc.path(0), disc.path(3)
    subprocess.run(
        [ARMIPS, ROOT / "asm/hook.asm", "-strequ", "EXE", exe.as_posix(), "-strequ", "GAME", game.as_posix(),
         "-equ", "CODE", hex(code), "-equ", "DICT_OFFS", hex(offsets), "-equ", "DICT_WORDS", hex(stored),
         "-equ", "EXT_TABLE", hex(table), "-equ", "SCAN", hex(scan)], check=True)
    dialogue, instant = 0x80160730 - GAME_BASE, 0x801607BC - GAME_BASE
    for start in (dialogue, instant):
        for position, count in ((6, 1), (9, 1), (12, 2)):
            disc.allow(3, start + 4 * position, start + 4 * (position + count))
    disc.allow(3, 0x801523CC - GAME_BASE, 0x801523D4 - GAME_BASE)
    disc.allow(0, code - EXE_BASE, code - EXE_BASE + CODE_ROOM)
    for number in (0, 3):
        disc.data[number] = bytearray(disc.path(number).read_bytes())


def outside(disc):
    """(file, offset) of bytes that changed but were never declared. Empty when the build is clean."""
    bad = []
    for number, data in disc.data.items():
        before = disc.original[number]
        require(len(before) == len(data), f"DAT{number:03}: size changed")
        allowed = bytearray(len(data))
        for start, end in disc.spans.get(number, []):
            allowed[start:end] = b"\x01" * (end - start)
        if before != data:
            bad += [(number, i) for i, (a, b) in enumerate(zip(before, data)) if a != b and not allowed[i]]
    return bad
