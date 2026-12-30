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
import sys
from pathlib import Path

import dictionary
import encode
import extract
import latin
import layout
import mips
import verify
import windows
from extract import require
from text_ranges import BANKS
from verify import CODE_ROOM, EXE_BASE, FREE, HOOKS

ROOT = Path(__file__).resolve().parents[1]
ARMIPS = ROOT / "tools/armips/armips.exe"
SCAN_ROOM = 0x400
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
    """The files of the unpacked tree. Writes are refused outside `allowed` (verify.allowed) and logged."""

    def __init__(self, tree, allowed=None):
        self.tree, self.data, self.original, self.log = tree, {}, {}, {}
        self.allowed = allowed or {}

    def path(self, number):
        return self.tree / "SLPS_025.97" if not number else next(self.tree.glob(f"SUB*/DAT{number:03}.*"))  # .BIN, or .STR for a movie

    def get(self, number):
        if number not in self.data:
            self.data[number] = bytearray(self.path(number).read_bytes())
            self.original[number] = bytes(self.data[number])
        return self.data[number]

    def write(self, number, offset, raw, writer=None, *, clear=False):
        """One logical write. `clear` empties a slot that later writes may refill; no other two may differ."""
        data, end, raw = self.get(number), offset + len(raw), bytes(raw)
        writer = writer or sys._getframe(1).f_code.co_name
        where = f"DAT{number:03}+{offset:#x} ({writer})"
        require(0 <= offset and end <= len(data), f"{where}: write past the end")
        self.check(number, offset, end, where)
        for at, have, other, emptied in self.log.get(number, []):
            low, high = max(at, offset), min(at + len(have), end)
            require(emptied or low >= high or have[low-at:high-at] == raw[low-offset:high-offset],
                    f"{where}: overwrites what {other} wrote")
        data[offset:end] = raw
        self.log.setdefault(number, []).append((offset, raw, writer, clear))

    def check(self, number, start, end, where):
        """The range must lie inside one allowed span, or a run of touching ones."""
        reach = start
        for a, b in sorted(self.allowed.get(number, [])):
            if a <= reach < b:
                reach = b
        require(reach >= end, f"{where}: {end - start} bytes outside the allowed ranges")

    def note(self, number, start, end, writer):
        """Log bytes another tool already put into get(number)."""
        self.check(number, start, end, f"DAT{number:03}+{start:#x} ({writer})")
        self.log.setdefault(number, []).append((start, bytes(self.data[number][start:end]), writer, False))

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
            low = ref[1]
            signed = extract.word(data, low) >> 26 == mips.ADDIU  # addiu sign-extends its half, ori does not
            half = (address + (0x8000 if signed else 0)) >> 16
            # every lui that feeds this instruction, found in the original: the recorded one may not be among them
            for high in mips.reaching(disc.original[number], low, base):
                disc.write(number, high, struct.pack("<H", half), row["id"])
            disc.write(number, low, struct.pack("<H", address & 0xFFFF), row["id"])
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
        disc.write(number, start, bytes(end - start), "pool", clear=True)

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
            # no Japanese left behind; verify.relocations checks that nothing still reads the slot
            disc.write(number, row["offset"], bytes(row["size"]), "relocated", clear=True)
            repoint(disc, number, base, row, arena.put(disc, raw))
            spilled += len(raw)
    return spilled


# The save summary's three tables in the EXE: title, class, and the ability that goes with the title.
TITLE_TABLES = (0x80071D4C, 0x80071D7C, 0x80071D64)
HERO = "exe_0624BC"
DOLL = "center_0356D8"


def summary_strings(exe, rows, glyphs):
    """(the narrow strings class_line draws, NAME_PAIRS records), in the glyphs of this build."""
    rows = {r["offset"]: r for r in rows}
    strings = []
    # titles, classes with the separator, the same without it, abilities (the class table has five entries)
    for table, form, count in ((TITLE_TABLES[0], "[{}]", 6), (TITLE_TABLES[1], "{}.", 5), (TITLE_TABLES[1], "{}", 5),
                               (TITLE_TABLES[2], "{}", 6)):
        for i in range(count):
            english = layout.compose(rows[extract.word(exe, table - EXE_BASE + 4 * i) - EXE_BASE])
            strings.append(encode._narrow_bytes(form.format(english) if english else "", glyphs))
    # the default name in two-letter steps from its start, each step also cut short after its first letter
    hero = next(layout.compose(r) for r in rows.values() if r["id"] == HERO)
    pairs = dict.fromkeys(p for i in range(0, len(hero), 2) for p in (hero[i:i+2], hero[i] + " "))
    records = b"".join(p.encode("ascii") + encode._narrow_bytes(p, glyphs) for p in pairs)
    require(len(records) == 40, f"name_fit holds 10 pairs, {hero!r} gives {len(pairs)}")
    return strings, records


def doll_names(exe, rows, suffix, glyphs):
    """The doll screen's five names, class and suffix joined, in narrow letters."""
    rows = {r["offset"]: r for r in rows}
    classes = [layout.compose(rows[extract.word(exe, TITLE_TABLES[1] - EXE_BASE + 4 * i) - EXE_BASE]) for i in range(5)]
    return [encode._narrow_bytes(name + layout.compose(suffix), glyphs) for name in classes]


def texts(tree):
    """Write every translated string, the fonts and the engine hook. Returns the Disc and what to read back."""
    banks = script()
    disc = Disc(tree)
    disc.allowed = verify.allowed(disc, banks)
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

    exe = disc.original[0] if 0 in disc.original else bytes(disc.get(0))
    titles, pairs = summary_strings(exe, banks["exe"], glyphs)
    dolls = doll_names(exe, banks["exe"], next(r for r in banks["center"] if r["id"] == DOLL), glyphs)
    font = glyphs.bitmaps()
    arena = Arena(*FREE)
    arena.take(len(font), 1)
    disc.write(0, FREE[0] - EXE_BASE, font)
    code = arena.take(CODE_ROOM)
    offsets = arena.take(dictionary.SIZE * 2)
    stored = arena.take(sum(len(e) + 1 for e in entries), 1)
    table = arena.take(len(external) * 4)
    scan = arena.take(SCAN_ROOM)
    title_table = arena.take(4 * len(titles + dolls))
    for i, raw in enumerate(titles + dolls):
        disc.write(0, title_table - EXE_BASE + 4 * i, struct.pack("<I", arena.put(disc, raw + b"\0")))
    name_pairs = arena.take(len(pairs))
    disc.write(0, name_pairs - EXE_BASE, pairs)
    name_buffer = arena.take(32)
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

    lettered = bytearray(disc.get(0))
    latin.install(lettered)
    for char in latin.GLYPHS:
        at = latin.BASE + 12 * ord(char)
        disc.write(0, at, lettered[at:at+12], "latin")

    spilled = 0
    for number, (name, base, _) in BANKS.items():
        bank = {r["id"]: encoded[r["id"]] + b"\0" for r in banks[name] if r["id"] in encoded}
        spilled += pool(disc, arena, number, base, banks[name], bank)

    enemy_banks(disc, banks, encoded | {r["id"]: index[r["id"]] for r in lore if r["id"] in index})
    hook(disc, narrow=FREE[0], code=code, offsets=offsets, stored=stored, table=table, scan=scan,
         titles=title_table, doll_names=title_table + 4 * len(titles), name_pairs=name_pairs, name_buffer=name_buffer)
    print(f"{len(encoded)} strings; {len(words)} words and {len(alias)} aliases in the dictionary, "
          f"{len(external)} map messages out of line; {len(glyphs.index)} narrow glyphs; "
          f"{spilled} bytes of menu text moved to the EXE; {FREE[1] - arena.next} bytes free")
    meant = dict(banks=banks, encoded=encoded, entries=entries, font=font,
                 offsets=offsets, stored=stored, table=table)
    return disc, meant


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


# asm/hook.asm's name for each file it patches
HOOKED = {0: "EXE", 3: "GAME", 4: "TITLE", 15: "CENTER", 108: "EVMENU"}


def assemble(paths, **values):
    """asm/hook.asm over copies of the files it patches. `paths` is {file number: path}."""
    subprocess.run(
        [ARMIPS, ROOT / "asm/hook.asm",
         *(x for number, path in paths.items() for x in ("-strequ", HOOKED[number], path.as_posix())),
         *(x for name, value in values.items() for x in ("-equ", name.upper(), hex(value)))], check=True)


def hook(disc, **addresses):
    """Assemble asm/hook.asm over the files it patches, and log what it changed."""
    for number in HOOKED:
        disc.get(number)
    disc.save()
    paths = {number: disc.path(number) for number in HOOKED}
    code = addresses["code"]  # the free-space area the routines are assembled into
    assemble(paths, code_room=CODE_ROOM, dict_offs=addresses.pop("offsets"), dict_words=addresses.pop("stored"),
             ext_table=addresses.pop("table"), **addresses)
    patched = [(number, offset, offset + len(raw)) for number, offset, raw, _ in HOOKS]
    patched.append((0, code - EXE_BASE, code - EXE_BASE + CODE_ROOM))
    for number, path in paths.items():
        before, after = disc.data[number], bytearray(path.read_bytes())
        inside = bytearray(before)
        for n, start, end in patched:
            if n == number:
                inside[start:end] = after[start:end]
        require(inside == after, f"DAT{number:03}: asm/hook.asm wrote outside its sites")
        disc.data[number] = after
    for number, start, end in patched:
        disc.note(number, start, end, "asm/hook.asm")
