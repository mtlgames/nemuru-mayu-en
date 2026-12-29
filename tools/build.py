"""Rebuild the single-track Nemuru Mayu disc from a fresh extraction."""
import argparse
import filecmp
import hashlib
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


def english(tree: Path) -> None:
    """Translate the unpacked disc in place and refuse any change outside the declared ranges."""
    import fmv_insert  # these import this module through extract
    import gfx_insert
    import insert
    import keyboard

    before = digests(tree)
    disc = insert.texts(tree)
    keyboard.patch(disc)
    gfx_insert.patch(disc)
    fmv_insert.patch(disc)
    stray = insert.outside(disc)
    if stray:
        raise ValueError(f"{len(stray)} bytes changed outside the declared ranges, first {stray[:5]}")
    # and no file was written behind the range check's back
    after = digests(tree)
    unknown = {p for p in before.keys() | after.keys() if before.get(p) != after.get(p)} - {disc.path(n) for n in disc.data}
    if unknown:
        raise ValueError(f"files changed without declaring ranges: {sorted(p.name for p in unknown)}")


def digests(tree: Path) -> dict:
    out = {}
    for path in tree.rglob("*"):
        if path.is_file():
            with path.open("rb") as f:
                out[path] = hashlib.file_digest(f, "sha1").digest()
    return out


def build(*, identity: bool = False) -> None:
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

        english(folder / "tree")
        pack(folder)
        for name in (IMAGE, CUE):
            (folder / name).replace(output / name)
        print(f"Built build/{IMAGE} and build/{CUE}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--identity", action="store_true", help="test a clean rebuild without replacing build outputs")
    args = parser.parse_args()
    build(identity=args.identity)
