"""Checks on the built files, made from the original disc and the script rather than from what the build did.

  allowed()   what may change at all: original pools, proven pointer slots, hook sites, free space, asset bounds
  writes()    every byte changed belongs to a logged write and to an allowed range; writes don't collide
  relocations() every consumer of a rewritten `lui`, nothing still reading an old slot, nothing jumping into a hook
  readback()  every string read back off the built disc the way the game reads it
  missing()   the ids read back are exactly inventory()'s, taken from the script, table by table
  files()     the files handed to the packer hold the audited bytes
"""
import hashlib
import re
import struct
from collections import defaultdict

import fmv_text
import gfx_insert
import keyboard
import latin
import layout
import lz16
import mdec
import mips
import romdiff
from extract import require, word
from text_ranges import BANKS

EXE_BASE = 0x8000F800
GAME_BASE = 0x80147390
FREE = (0x80063C10, 0x800700F8)  # the level-1 kanji font; kanji now come from the BIOS (asm/hook.asm)
CODE_ROOM = 0xA00
OVERLAYS = {2: GAME_BASE, 3: GAME_BASE, 8: GAME_BASE, 4: 0x80163058, 9: 0x80163058, 15: 0x80163058,
            44: 0x80163058, **{n: 0x801F3728 for n in (*range(97, 115), 123)}}
CODE_FILES = {0: EXE_BASE, **OVERLAYS}

# (file, offset, original bytes, is code) of every place asm/hook.asm patches outside free space
HOOKS = [(0, address - EXE_BASE, bytes.fromhex(original), True) for address, original in (
    (0x8001FDBC, "e0ffbd271000b0af"), (0x8001FE8C, "c07e8224ffff4230"))]
HOOKS += [(3, 0x801523CC - GAME_BASE, bytes.fromhex("0000a29000000000"), True)]
HOOKS += [(3, table + 4 * position - GAME_BASE, bytes(4 * count), False)
          for table in (0x80160730, 0x801607BC) for position, count in ((6, 1), (9, 1), (12, 2))]
# the save summary: the class line's drawer (game.bin), then the name and location draws of its three panels
CLASS_LINE = 0x8015138C
HOOKS += [(3, CLASS_LINE - GAME_BASE, bytes.fromhex("c8ffbd272400b3af"), True)]
_WIDTH_PX = "c21f02002118620043180300401003002110430080100200"  # length / 2 * 12, the location sprite's width
HOOKS += [(number, address - OVERLAYS[number], bytes.fromhex(original), True)
          for number, name, location, size in ((4, 0x801D0F58, 0x801D1138, 0x801D1148),
                                               (15, 0x801CFCC4, 0x801CFEA4, 0x801CFEB4),
                                               (108, 0x801F5598, 0x801F5778, 0x801F5788))
          for address, original in ((name, "d76e010c"), (location, "c7cd000c"), (size, _WIDTH_PX))]
# the doll screen's name: clear width, the join (around the suffix's own lui pair), sprite width
HOOKS += [(15, address - OVERLAYS[15], bytes.fromhex(original), is_code) for address, original, is_code in (
    (0x801D3464, "12000224", True), (0x801D34B4, "c489000c2120000221206002c3cd000c2128400021206002", True),
    (0x801D34D0, "b7cd000c", True), (0x801D34E8, "21386002", True), (0x8019B6D6, "48", False))]
# Dream > GUIDE: sprite widths of its six goals, in the list and alone
HOOKS += [(15, address + 5 * i - OVERLAYS[15], bytes([width]), False) for address in (0x80187E3E, 0x80187E61)
          for i, width in enumerate((0x6C, 0x78, 0x90, 0x60, 0x78, 0x90))]
# and the centres of the first four, in the list and alone
HOOKS += [(15, address - OVERLAYS[15], bytes([x]), False) for address, x in (
    (0x80188D01, 0xDE), (0x80188D0A, 0xE4), (0x80188D13, 0xF0), (0x80188D1C, 0xD8),
    (0x80188D71, 0xDE), (0x80188DAB, 0xE4), (0x80188DF7, 0xF0), (0x80188E0D, 0xD8))]
# "Effect" beside an item; shapes of the fourth and fifth weapon type, start of the fifth
HOOKS += [(15, address - OVERLAYS[15], bytes([value]), False)
          for address, value in ((0x801AFC34, 0x18), (0x801AF69B, 0x34), (0x801AF6A6, 0x39), (0x801AF6AA, 0x54))]

# graphics tables (docs/re/graphics.md): sprite counts of the five plaque cels, rows of the spirit and floor tables
CELS = {0x801BB6B0: 6, 0x801BB6FA: 6, 0x801BB744: 2, 0x801BB75E: 3, 0x801BB784: 3}
SPIRITS, FLOORS = (0x801BB39C, 4, 6), (0x801BB3B4, 19, 8)

ARGUMENTS = (0, 1, 1, 0, 0, 0, 0, 0, 0, 1, 0, 0, 1, 2, 2, 1,
             1, 2, 1, 0, 0, 5, 7, 5, 1, 1, 0, 2, 1, 1, 2, 2)  # argument bytes of controls 00-1F
BANK_OF = {0x07: 0, 0x0A: 1, 0x0B: 2}


# (file, offset) of 4-byte windows that equal an address inside a moved string's old slot by chance. Each was read
# in context.
COINCIDENCES = {
    # picture data, no pointer table around them
    (0, 0x525B0), (4, 0x32798), (15, 0x2E76C), (15, 0x55D78),
    # odd offsets straddling two MIPS instructions (sw/addiu/lui, sll/jr)
    (44, 0x708B5), (44, 0x70991), (15, 0x6F432), (15, 0x6F726), (44, 0x62556),
    # picture data whose bytes decode as a branch into the title panel's hook
    (4, 0x52100),
}


def original(disc, number):
    disc.get(number)
    return disc.original[number]


def allowed(disc, banks):
    """{file: [(start, end)]}. Call before the first write; only original bytes are read."""
    spans = defaultdict(list)

    def add(number, start, end):
        spans[number].append((start, end))

    for number, (name, base, pools) in BANKS.items():
        data = original(disc, number)
        for group in pools.values():
            for start, end in group:
                aligned = (end + 3) & -4
                add(number, start, end if any(data[end:aligned]) else aligned)
        for row in banks[name]:
            for ref in row["ptr"]:
                if isinstance(ref, list):
                    highs = mips.reaching(data, ref[1], base)
                    require(highs, f"{row['id']}: no lui reaches {ref[1]:#x}")
                    for high in highs:
                        require(mips.pair_value(data, high, ref[1]) == base + row["offset"],
                                f"{row['id']}: the lui at {high:#x} and {ref[1]:#x} build something else")
                        add(number, high, high + 2)
                    add(number, ref[1], ref[1] + 2)
                else:
                    require(word(data, ref) == base + row["offset"], f"{row['id']}: not its pointer {ref:#x}")
                    add(number, ref, ref + 4)

    for number, offset, raw, _ in HOOKS:
        found = original(disc, number)[offset:offset+len(raw)]
        require(found == raw, f"hook site DAT{number:03}+{offset:#x}: original holds {found.hex()}, not {raw.hex()}")
        add(number, offset, offset + len(raw))
    add(0, FREE[0] - EXE_BASE, FREE[1] - EXE_BASE)
    for char in latin.GLYPHS:
        add(0, latin.BASE + 12 * ord(char), latin.BASE + 12 * ord(char) + 12)

    for bank in banks.values():
        for row in bank:
            if "command" in row:
                add(118, row["offset"], row["offset"] + row["size"])
    for row in banks["names"]:
        add(38, row["offset"], row["offset"] + row["max"] + 1)
    records, lore = original(disc, 15), original(disc, 39)
    for row in banks["lore"]:
        if row["box"] == "bestiary":
            start, _ = struct.unpack_from("<II", records, 0x546E8 + 8 * row["enemy"])
            add(39, row["offset"], start + word(lore, start))  # up to the portrait
        else:
            add(39, row["offset"], row["offset"] + 24)
    for row in banks["battle_names"]:
        add(133, row["offset"], row["offset"] + 24)

    for number, start in keyboard.COPIES.items():
        require(original(disc, number)[start] == 2, f"DAT{number:03}: first keyboard tab")
        add(number, start + 1, start + 201)

    def picture(number, header):
        data = original(disc, number)
        halfwords, height = struct.unpack_from("<HH", data, header)
        _, used = lz16.decompress(data, header + 4, halfwords * height * 2)
        add(number, header + 4, header + 4 + used)
        return header + 4 + used

    for header in gfx_insert.CAPTIONS:
        picture(gfx_insert.PROGRP, header)
    at, count = gfx_insert.CREDITS
    for _ in range(count):
        at = picture(gfx_insert.TITLE, at)
    for halves in gfx_insert.CRAWL:
        for start, end in halves:
            add(gfx_insert.PROLOG, start, end)
    picture(gfx_insert.DNGGRP, gfx_insert.PLAQUE)
    for address, sprites in CELS.items():
        at = address - gfx_insert.DUNGEON_BASE
        require(struct.unpack_from("<H", original(disc, gfx_insert.DUNGEON), at)[0] == sprites, f"cel {address:08X}")
        add(gfx_insert.DUNGEON, at + 2, at + 2 + 12 * sprites)
    for address, rows, size in (SPIRITS, FLOORS):
        at = address - gfx_insert.DUNGEON_BASE
        add(gfx_insert.DUNGEON, at, at + rows * size)

    movie = mdec.Movie(original(disc, 264))
    for row in fmv_text.table(fmv_text.FRAMES):
        for at in movie.frames[int(row["frame"])]:
            add(264, at + 20, at + 24)  # stream length
            add(264, at + 28, at + 34)  # frame header
            add(264, at + 40, at + 40 + mdec.PAYLOAD)
    return dict(spans)


def _coalesced(log):
    """Logged writes as separate spans: a refill replaces the clear under it, identical rewrites merge."""
    real = []
    for start, raw, writer, clear in sorted((w for w in log if not w[3]), key=lambda w: (w[0], -len(w[1]))):
        if real and start < real[-1][0] + len(real[-1][1]):
            at, have, by = real[-1]
            real[-1] = (at, have + raw[at + len(have) - start:], f"{by} + {writer}")
        else:
            real.append((start, raw, writer))
    out = list(real)
    cleared = -1
    for start, raw, writer, _ in sorted(w for w in log if w[3]):
        at, end = max(start, cleared), start + len(raw)
        cleared = max(cleared, end)
        for s, have, _by in real:  # what a later string covers is that string's write
            if s + len(have) <= at or s >= end:
                continue
            if s > at:
                out.append((at, raw[at-start:s-start], writer))
            at = s + len(have)
        if at < end:
            out.append((at, raw[at-start:end-start], writer))
    return out


def writes(disc, log_path=None):
    """Range and write checks of the skill's romdiff, file by file. Returns error lines."""
    errors, lines = [], []
    for number, data in sorted(disc.data.items()):
        before, after = disc.original[number], bytes(data)
        if len(before) != len(after):
            errors.append(f"DAT{number:03}: size changed")
            continue
        logged = _coalesced(disc.log.get(number, []))
        ranges = [range(a, b) for a, b in disc.allowed.get(number, [])]
        found, _ = romdiff.check(before, after, set(), [(s, before[s:s+len(raw)], raw, by) for s, raw, by in logged])
        found += romdiff.check(before, after, ranges, [])[0]
        errors += [f"DAT{number:03} {e}" for e in found]
        lines += [f"DAT{number:03} {s:06X} {before[s:s+len(raw)].hex()} {after[s:s+len(raw)].hex()} {by}"
                  for s, raw, by in sorted(logged)]
    if log_path:
        log_path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    return errors


def digests(tree):
    out = {}
    for path in tree.rglob("*"):
        if path.is_file():
            with path.open("rb") as f:
                out[path] = hashlib.file_digest(f, "sha1").digest()
    return out


def files(tree, disc, before):
    """The packer reads the files, so they must be what was audited: the same set as `before` (digests of the fresh
    unpack), each patched file holding its audited buffer and every other one untouched."""
    after = digests(tree)
    errors = [f"{p.name}: added or removed" for p in sorted(before.keys() ^ after.keys())]
    patched = {disc.path(number): data for number, data in disc.data.items() if disc.path(number) in after}
    for path in sorted(before.keys() & after.keys()):
        if path in patched:
            if path.read_bytes() != patched[path]:
                errors.append(f"{path.name}: the file on disk differs from the audited bytes")
        elif before[path] != after[path]:
            errors.append(f"{path.name}: changed without a logged write")
    return errors


def inventory(banks):
    """{table: ids} that must come back translated: every row but the data ones that has English, or a speaker label
    the build translates. From the script rows alone, not from what the encoder chose to write."""
    label = re.compile("(?:%s)：" % "|".join(map(re.escape, layout.speakers())))
    return {name: {r["id"] for r in rows if not r.get("data") and (r["en"] or label.search(r["jp"]))}
            for name, rows in banks.items()}


def missing(required, read):
    """Errors where the ids read back off the disc are not the inventory."""
    errors = []
    for name in sorted(required.keys() | read.keys()):
        want, got = required.get(name, set()), read.get(name, set())
        errors += [f"{key}: in {name} but not read back" for key in sorted(want - got)]
        errors += [f"{key}: read back from {name} but not in its inventory" for key in sorted(got - want)]
    return errors


def _luis(data, spans):
    """Offsets of the lui instructions whose high half can reach into one of the address spans."""
    highs = {(a >> 16) + d for a, b in spans for d in (0, 1)} | {b >> 16 for _, b in spans}
    return [at for at in range(0, len(data) - 3, 4)
            if mips.is_lui(word(data, at)) and word(data, at) & 0xFFFF in highs]


def relocations(tree, disc, banks):
    """Errors in the pointer surgery: see the module docstring."""
    def final(number):
        return bytes(disc.data[number]) if number in disc.data else disc.path(number).read_bytes()

    code = {number: final(number) for number in CODE_FILES}
    errors = []
    for number, (name, base, _) in BANKS.items():
        before, after = original(disc, number), code[number]
        slots, rewritten, highs, lows = [], set(), set(), set()
        for row in banks[name]:
            moved = False
            for ref in row["ptr"]:
                if isinstance(ref, list):
                    if mips.pair_value(after, *ref) != base + row["offset"]:
                        moved = True
                        highs.update(mips.reaching(before, ref[1], base))
                        lows.add(ref[1])
                elif word(after, ref) != base + row["offset"]:
                    moved = True
                    rewritten.add(ref)
            if moved or row["ptr"] and row["en"] and all(isinstance(p, int) for p in row["ptr"]):
                slots.append((base + row["offset"], base + row["offset"] + row["size"], row["id"]))
                rewritten.update(p for p in row["ptr"] if isinstance(p, int))
                lows.update(p[1] for p in row["ptr"] if isinstance(p, list))

        # everything else that shares a rewritten high half must build the address it built before
        for lui in sorted(highs):
            now = dict(mips.consumers(after, lui, base))
            for at, address in mips.consumers(before, lui, base):
                if at not in lows and now.get(at) != address:
                    errors.append(f"DAT{number:03}+{at:#x}: shares the lui at {lui:#x}, was {address:#x}, "
                                  f"now {now.get(at, 0):#x}")

        if not slots:
            continue
        spans = [(a, b) for a, b, _ in slots]

        def old(address):
            return next((key for a, b, key in slots if a <= address < b), None)

        # an EXE string can be read from any overlay; an overlay's strings only from itself
        for reader in (CODE_FILES if number == 0 else (number,)):
            data, where = code[reader], CODE_FILES[reader]
            for high in {a >> 16 for a, _ in spans}:
                needle = struct.pack("<H", high)
                at = data.find(needle, 2)
                while at >= 0:
                    ref = at - 2
                    key = old(word(data, ref))
                    # A stored pointer names a string's first byte, at any offset (packed records); a word-aligned
                    # one into the middle is suspect too. Other 4-byte windows that land in a slot are chance.
                    suspect = key and (ref % 4 == 0 or any(word(data, ref) == a for a, _ in spans))
                    # a stale reference is one the build left alone; words it wrote are read back string by string
                    kept = key and data[ref:ref+4] == original(disc, reader)[ref:ref+4]
                    if suspect and kept and (reader, ref) not in COINCIDENCES and not (reader == number and ref in rewritten):
                        errors.append(f"DAT{reader:03}+{ref:#x}: still points into the old slot of {key}")
                    at = data.find(needle, at + 1)
            for lui in _luis(data, spans):
                for at, address in mips.consumers(data, lui, where):
                    if old(address) and not (reader == number and at in lows):
                        errors.append(f"DAT{reader:03}+{at:#x}: (lui {lui:#x}) still reads the old slot of "
                                      f"{old(address)} at {address:#x}")

    for number, offset, raw, is_code in HOOKS:
        if not is_code:
            continue
        start = CODE_FILES[number] + offset
        for reader in (CODE_FILES if number == 0 else (number, 0)):
            errors += [f"DAT{reader:03}+{at:#x}: jumps into the hook at {start:#x}"
                       for at in mips.jumps_into(original(disc, reader) if reader in disc.original else code[reader],
                                                 CODE_FILES[reader], start, start + len(raw))
                       if (reader, at) not in COINCIDENCES]
    return errors


class Reader:
    """Spell a message out as the patched engine does: dictionary words, then the out-of-line continuation."""

    def __init__(self, word_of, external):
        self.word_of, self.external = word_of, external

    def __call__(self, data, at):
        out = bytearray()
        while data[at]:
            code = data[at]
            if code in BANK_OF:
                out += self(*self.word_of(BANK_OF[code] * 255 + data[at+1] - 1))
                at += 2
            elif code == 4:
                return bytes(out + self(*self.external(data[at+1] - 1 + (data[at+2] - 1) * 255)))
            else:
                size = 1 + ARGUMENTS[code] if code < 0x20 else 2 if 0x81 <= code <= 0x9F or 0xE0 <= code <= 0xFC else 1
                out += data[at:at+size]
                at += size
        return bytes(out)


def readback(disc, banks, encoded, *, entries, font, offsets, stored, table):
    """({table: ids read back}, errors). `encoded` is what the build meant to write, before any code swapping."""
    def final(number):
        return disc.data[number] if number in disc.data else disc.path(number).read_bytes()

    exe = final(0)

    def built_word(i):
        return exe, stored - EXE_BASE + struct.unpack_from("<H", exe, offsets - EXE_BASE + 2 * i)[0]

    def built_external(i):
        return exe, word(exe, table - EXE_BASE + 4 * i) - EXE_BASE

    built = Reader(built_word, built_external)
    meant = Reader(lambda i: (entries[i] + b"\0", 0), None)
    numbers = {name: number for number, (name, _, _) in BANKS.items()}
    numbers |= {"names": 38, "lore": 39, "battle_names": 133}
    read, errors = defaultdict(set), []
    if bytes(exe[FREE[0]-EXE_BASE:FREE[0]-EXE_BASE+len(font)]) != font:
        errors.append("the narrow and tiny glyphs in the EXE differ from the ones the text was encoded with")
    for name, rows in banks.items():
        number = numbers.get(name, 118)
        data, base = final(number), OVERLAYS.get(number, EXE_BASE)
        for row in rows:
            key, at = row["id"], row["offset"]
            if key not in encoded:
                if data[at:at+row["size"]] != original(disc, number)[at:at+row["size"]]:
                    errors.append(f"{key}: not translated, but its bytes changed")
                continue
            want = meant(encoded[key] + b"\0", 0)
            places = []
            refs = []
            for ref in row.get("ptr", []):
                if isinstance(ref, list):
                    highs = mips.reaching(original(disc, number), ref[1], base)
                    refs += [(ref, mips.pair_value(data, high, ref[1])) for high in highs]
                else:
                    refs.append((ref, word(data, ref)))
            for ref, address in refs:
                if address is not None and FREE[0] <= address < FREE[1]:
                    places.append((exe, address - EXE_BASE, f"pointer {ref}"))
                elif address is not None and 0 <= address - base < len(data):
                    places.append((data, address - base, f"pointer {ref}"))
                else:
                    errors.append(f"{key}: pointer {ref} leads nowhere")
            for source, start, how in places or [(data, at, "its slot")]:
                got = built(source, start)
                if got != want:
                    errors.append(f"{key}: {how} reads {got[:40].hex()}, expected {want[:40].hex()}")
                    break
            else:
                read[name].add(key)
    return dict(read), errors
