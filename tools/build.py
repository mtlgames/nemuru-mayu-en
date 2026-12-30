"""Rebuild the single-track Nemuru Mayu disc from a fresh extraction."""
import argparse
import filecmp
import subprocess
import tempfile
from pathlib import Path

import check_rom

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "rom" / "Nemuru Mayu (Japan).cue"
MKPSXISO = ROOT / "tools" / "mkpsxiso" / "mkpsxiso-2.30-win64"
IMAGE = "nemuru_en.bin"
CUE = "nemuru_en.cue"


def unpack(folder: Path) -> None:
    # dumpsxiso records -x in the XML. Keep it relative to layout.xml.
    subprocess.run(
        [MKPSXISO / "dumpsxiso.exe", "-q", "-x", "tree", "-s", "layout.xml", SOURCE],
        cwd=folder, check=True,
    )


def pack(folder: Path) -> None:
    subprocess.run(
        [MKPSXISO / "mkpsxiso.exe", "-q", "-y", "-o", IMAGE, "-c", CUE, "layout.xml"],
        cwd=folder, check=True,
    )


def verify_identity(folder: Path) -> None:
    if not filecmp.cmp(SOURCE.with_suffix(".bin"), folder / IMAGE, shallow=False):
        raise ValueError("Rebuilt track differs from the original disc")
    expected = f'FILE "{IMAGE}" BINARY TRACK 01 MODE2/2352 INDEX 01 00:00:00'
    if (folder / CUE).read_text(encoding="ascii").split() != expected.split():
        raise ValueError("Expected a single MODE2/2352 track pointing to the rebuilt BIN")


def english(tree: Path, log: Path | None = None) -> None:
    """Translate the unpacked disc in place, then check what was written (tools/verify.py)."""
    import fmv_insert  # these import this module through extract
    import gfx_insert
    import insert
    import keyboard
    import leftover
    import verify

    before = verify.digests(tree)
    disc, meant = insert.texts(tree)
    keyboard.patch(disc)
    gfx_insert.patch(disc)
    fmv_insert.patch(disc)
    errors = verify.writes(disc, log)
    errors += verify.relocations(tree, disc, meant["banks"])
    read, unread = verify.readback(disc, **meant)
    errors += unread
    errors += verify.missing(verify.inventory(insert.script()), read)
    # an untouched copy of every file the scan reads
    pristine = {n: disc.original[n] if n in disc.original else disc.path(n).read_bytes()
                for n in {*leftover.PROGRAMS, 38, 39, 118, 133}}
    japanese, listed = leftover.scan(tree, pristine, disc.allowed, meant["banks"])
    errors += japanese
    errors += verify.files(tree, disc, before)  # last, so nothing can write after it and before the packer
    if errors:
        raise ValueError(f"{len(errors)} build check errors:\n" + "\n".join(errors[:60]))
    print(f"checks: {sum(map(len, read.values()))} strings read back in {len(read)} tables; every write logged and in "
          f"range; {listed} listed non-text runs, no Japanese left")
    if log:
        export(disc, meant, log.parent)


def string_numbers(banks: dict) -> dict:
    """A number for every string the game can show, the same in every build: the QA tour's coverage logs use it."""
    ids = [row["id"] for name in sorted(banks) for row in banks[name] if not row.get("data")]
    return {key: i + 1 for i, key in enumerate(ids)}


def export(disc, meant: dict, folder: Path) -> None:
    """For the QA tour: text.tsv (id, group, jp, en, the bytes the game reads) and strings.tsv (id, number)."""
    import layout

    numbers = string_numbers(meant["banks"])
    lines = ["id\tgroup\tjp\ten\tbytes"]
    for name, rows in meant["banks"].items():
        for row in rows:
            if row["id"] not in numbers:
                continue
            raw = meant["encoded"].get(row["id"], b"")  # nothing for a row that needed no English
            if name == "lore" and raw:  # as it stands in its slot: a long one continues out of line
                lore = disc.get(39)
                raw = lore[row["offset"]:lore.index(0, row["offset"])]
            lines.append("\t".join([row["id"], layout.group(row), row["jp"], layout.compose(row), raw.hex()]))
    (folder / "text.tsv").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    (folder / "strings.tsv").write_text("".join(f"{key}\t{n:X}\n" for key, n in numbers.items()), encoding="utf-8",
                                        newline="\n")


def build(*, identity: bool = False, audit: bool = False) -> None:
    check_rom.check()
    output = ROOT / "build"
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output) as temp:
        folder = Path(temp)
        unpack(folder)
        if identity:
            pack(folder)
            verify_identity(folder)
            print("Identity check passed. Rebuilt track is byte-identical and the cue sheet matches.")
            return

        if audit:
            english(folder / "tree")
            return
        english(folder / "tree", output / "writes.log")
        pack(folder)
        for name in (IMAGE, CUE):
            (folder / name).replace(output / name)
        print(f"Built build/{IMAGE} and build/{CUE}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--identity", action="store_true", help="test a clean rebuild without replacing build outputs")
    parser.add_argument("--audit", action="store_true", help="translate a fresh unpack and run its checks, no outputs")
    args = parser.parse_args()
    build(identity=args.identity, audit=args.audit)
