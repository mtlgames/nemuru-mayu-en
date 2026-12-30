"""Japanese still on the built disc, found with the skill's jp_left.py (kana and kanji unchanged from the original).

Text regions (string pools, map operands, enemy name and description fields): any run that starts on a character,
down to one character, fails.

Whole program files: a run of two or more fails when the game could draw it. That takes a string the game can reach:
not inside MIPS code, ending at a NUL or control byte, with a stored pointer or a `lui` pair naming a byte between
the string's start and the run. Anything else is picture, table or code bytes that happen to read as Shift-JIS.
docs/notes/japanese-kept.tsv lists the reachable runs kept on purpose, with reasons. The same test runs on the
original strings first: every one the game reaches by pointer must be caught, so the test can't be hiding text.
"""
import re
import struct
import subprocess
import sys
import tempfile
from bisect import bisect_left, bisect_right
from pathlib import Path

import mips
import verify
from extract import require
from skill import SKILL
from text_ranges import BANKS

ROOT = Path(__file__).resolve().parents[1]
KEPT = ROOT / "docs/notes/japanese-kept.tsv"
JP_LEFT = Path(SKILL) / "scripts/jp_left.py"
PROGRAMS = (0, *sorted(verify.OVERLAYS))
HIT = re.compile(r"^0x([0-9A-F]+)\s+(\d+)B\s", re.M)
LEAD = 24  # most bytes of controls before a string's first character
JAPANESE = re.compile("[\u3041-\u30f6\u4e00-\u9fff]")


def jp_left(path, *options):
    """[(offset, bytes)] of the runs jp_left.py reports."""
    done = subprocess.run([sys.executable, "-X", "utf8", JP_LEFT, path, "--sjis", "--kanji-runs", "--limit", "0", *options],
                          capture_output=True, text=True, encoding="utf-8")
    require(done.returncode in (0, 1), f"jp_left.py failed on {path}: {done.stderr}")
    hits = [(int(at, 16), int(size)) for at, size in HIT.findall(done.stdout)]
    require(bool(hits) == bool(done.returncode),
            f"jp_left.py {path}: exit {done.returncode} with {len(hits)} runs read\n{done.stdout[-600:]}{done.stderr[-600:]}")
    return hits


def drawable(exe):
    """Two-byte codes the game's fonts hold: kana and symbols, level-1 kanji, and 41 others."""
    others = set(struct.unpack_from("<41H", exe, 0x80071C48 - verify.EXE_BASE))

    def check(code):
        if code & 0xFF < 0x40:
            return False
        return 0x8140 <= code <= 0x84BE or 0x889F <= code <= 0x9872 or code in others

    return check


def code_spans(data):
    """Stretches of MIPS: returns (jr ra) no more than 0x2000 apart."""
    spans = []
    for at in range(0, len(data) - 3, 4):
        if mips.word(data, at) == 0x03E00008:
            if spans and at - spans[-1][1] <= 0x2000:
                spans[-1][1] = at + 8
            else:
                spans.append([at, at + 8])
    return spans


def references(files):
    """{file: sorted addresses} each program file names, by a stored word or a lui pair."""
    out = {}
    for number, data in files.items():
        base = verify.CODE_FILES[number]
        found = set()
        for shift in range(4):  # packed records hold pointers at any offset
            found.update(w for (w,) in struct.iter_unpack("<I", data[shift:shift + (len(data) - shift) // 4 * 4])
                         if 0x80010000 <= w < 0x80200000)
        for at in range(0, len(data) - 3, 4):
            if mips.is_lui(mips.word(data, at)) and 0x8001 <= mips.word(data, at) & 0xFFFF <= 0x8020:
                found.update(address for _, address in mips.consumers(data, at, base))
        out[number] = sorted(found)
    return out


class Program:
    """One program file and what the game can reach in it."""

    def __init__(self, number, original, refs, known):
        self.number, self.known = number, known
        self.base = verify.CODE_FILES[number]
        self.spans = code_spans(original)
        # an EXE string can be named by any overlay, an overlay's only by itself
        sources = refs.values() if number == 0 else (refs[number],)
        self.refs = sorted({a for found in sources for a in found if self.base <= a < self.base + len(original)})

    def _step(self, data, at, back):
        """Bytes of the character before (back) or at `at`, 0 when the string ends there."""
        if back:
            if at >= 2 and self.known(data[at-2] << 8 | data[at-1]):
                return 2
            return 1 if at >= 1 and 0x20 <= data[at-1] < 0x7F else 0
        if at + 1 < len(data) and self.known(data[at] << 8 | data[at+1]):
            return 2
        return 1 if at < len(data) and 0x20 <= data[at] < 0x7F else 0

    def reachable(self, data, start, size):
        if any(a <= start < b for a, b in self.spans):
            return False
        end = start + size
        while step := self._step(data, end, False):
            end += step
        if end < len(data) and data[end] >= 0x20:
            return False
        first = start
        while step := self._step(data, first, True) or (1 if first and 0 < data[first-1] < 0x20 else 0):
            first -= step  # line breaks and page waits are inside a string; only a NUL ends it
        k = bisect_left(self.refs, self.base + first - LEAD)  # control codes and their arguments lead the string
        return k < len(self.refs) and self.refs[k] <= self.base + start


def on_character(data, start):
    """False when `start` is the second byte of a character, read from the last NUL before it."""
    at = data.rfind(0, 0, start) + 1
    while at < start:
        at += 2 if 0x81 <= data[at] <= 0x9F or 0xE0 <= data[at] <= 0xFC else 1
    return at == start


def kept():
    """[(file, start, end, reason)]"""
    rows = [line.split("\t") for line in KEPT.read_text(encoding="utf-8").splitlines() if line and line[0] != "#"]
    return [(int(r[0]), int(r[1], 16), int(r[2], 16), r[3]) for r in rows]


def regions(disc_spans):
    """{file: [(start, end)]} that hold text."""
    out = {number: [r for group in pools.values() for r in group] for number, (_, _, pools) in BANKS.items()}
    for number in (38, 39, 118, 133):
        out[number] = disc_spans[number]
    return out


def scan(tree, original, spans, banks):
    """(errors, how many listed runs were met). `original` holds the untouched bytes of the files of `tree`."""
    known = drawable(original[0])
    listed, met, errors = kept(), set(), []

    def excused(number, at):
        found = [(n, a, b, why) for n, a, b, why in listed if n == number and a <= at < b]
        met.update(found)
        return bool(found)

    refs = references({number: original[number] for number in PROGRAMS})
    programs = {number: Program(number, original[number], refs, known) for number in PROGRAMS}

    def path_of(number):
        return tree / "SLPS_025.97" if not number else next(tree.glob(f"SUB*/DAT{number:03}.*"))

    with tempfile.TemporaryDirectory() as temp:
        temp = Path(temp)
        for number, data in original.items():
            (temp / f"{number}.orig").write_bytes(data)

        for number, (name, _, _) in BANKS.items():
            hits = [(a, n) for a, n in jp_left(temp / f"{number}.orig", "--min", "2")]
            caught = [(a, a + n) for a, n in hits if programs[number].reachable(original[number], a, n)]
            for row in banks[name]:
                a, b = row["offset"], row["offset"] + row["size"]
                if row["ptr"] and "data" not in row and JAPANESE.search(row["jp"]) \
                        and any(a < s + n and s < b for s, n in hits) \
                        and not any(a < e and s < b for s, e in caught):
                    errors.append(f"{row['id']}: the leftover scan would miss this original string")

        for number, wanted in regions(spans).items():
            # only the text itself goes to jp_left.py, field after field: it can't hold the 200 MB battle archive
            wanted = sorted(wanted)
            starts, built, before = [], bytearray(), bytearray()
            data = path_of(number).read_bytes()
            for a, b in wanted:
                starts.append(len(built))
                built += data[a:b] + bytes(2)
                before += original[number][a:b] + bytes(2)
            (temp / f"{number}.text").write_bytes(built)
            (temp / f"{number}.was").write_bytes(before)
            for at, _ in jp_left(temp / f"{number}.text", "--orig", temp / f"{number}.was", "--min", "1"):
                k = bisect_right(starts, at) - 1
                where = wanted[k][0] + at - starts[k]
                if not excused(number, where) and on_character(built, at):
                    errors.append(f"DAT{number:03}+{where:#x}: Japanese left in a text region")

        for number in PROGRAMS:
            data = path_of(number).read_bytes()
            for at, size in jp_left(path_of(number), "--orig", temp / f"{number}.orig", "--min", "2"):
                if programs[number].reachable(data, at, size) and not excused(number, at):
                    text = data[at:at+size].decode("cp932", "replace")
                    errors.append(f"DAT{number:03}+{at:#x}: Japanese left that could be drawn: {text[:30]}")
    errors += [f"{KEPT.name}: DAT{n:03}+{a:#x} is listed but nothing is found there"
               for n, a, _, _ in sorted(set(listed) - met)]
    return errors, len(met)


def main() -> int:
    """Scan build/nemuru_en.bin directly against the clean original disc."""
    import insert
    import tour
    from extract import word

    built_cue = ROOT / "build/nemuru_en.cue"
    orig_cue = ROOT / "rom/Nemuru Mayu (Japan).cue"
    banks = insert.script()
    checked = sorted({*PROGRAMS, 38, 39, 118, 133})
    with tempfile.TemporaryDirectory() as temp:
        tree = Path(temp)
        sub = tree / "SUB000"
        sub.mkdir()
        pristine = {}
        for number in checked:
            name = "SLPS_025.97" if not number else f"DAT{number:03}.BIN"
            pristine[number] = tour.disc_file(orig_cue, name)
            dst = tree / name if not number else sub / name
            dst.write_bytes(tour.disc_file(built_cue, name))
        spans = {38: [], 39: [], 118: [], 133: []}
        for bank in banks.values():
            for row in bank:
                if "command" in row:
                    spans[118].append((row["offset"], row["offset"] + row["size"]))
        for row in banks["names"]:
            spans[38].append((row["offset"], row["offset"] + row["max"] + 1))
        records, lore = pristine[15], pristine[39]
        for row in banks["lore"]:
            if row["box"] == "bestiary":
                start, _ = struct.unpack_from("<II", records, 0x546E8 + 8 * row["enemy"])
                spans[39].append((row["offset"], start + word(lore, start)))
            else:
                spans[39].append((row["offset"], row["offset"] + 24))
        for row in banks["battle_names"]:
            spans[133].append((row["offset"], row["offset"] + 24))
        errors, listed = scan(tree, pristine, spans, banks)
    if errors:
        print(f"leftover: {len(errors)} errors:\n" + "\n".join(errors[:60]), file=sys.stderr)
        return 1
    print(f"leftover: ok ({listed} listed non-text/kept runs, no Japanese left on build/nemuru_en.bin)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
