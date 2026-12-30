"""The glyph routines of asm/hook.asm, assembled and run (tests/mipsrun.py): narrow codes, the code check, and the
kanji the BIOS font supplies. Needs the unpacked original in work/disc and the BIOS dump."""
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(Path(__file__).parent))
import narrow  # noqa: E402
import verify  # noqa: E402
from mipsrun import Machine  # noqa: E402

EXE, GAME = ROOT / "work/disc/SLPS_025.97", ROOT / "work/disc/SUB000/DAT003.BIN"
BIOS = ROOT / "tools/bios/scph5500.bin"
FONT, CODE = 0x80063C10, 0x80068000
KROM = 0x8003384C


@pytest.fixture(scope="module")
def machine(tmp_path_factory):
    if not (EXE.exists() and GAME.exists() and BIOS.exists()):
        pytest.skip("needs work/disc and the BIOS")
    folder = tmp_path_factory.mktemp("hook")
    for source, name in ((EXE, "exe"), (GAME, "game")):
        (folder / name).write_bytes(source.read_bytes())
    values = {"NARROW": FONT, "CODE": CODE, "CODE_ROOM": verify.CODE_ROOM, "DICT_OFFS": CODE + 0x1000,
              "DICT_WORDS": CODE + 0x2000, "EXT_TABLE": CODE + 0x3000, "SCAN": CODE + 0x4000}
    subprocess.run([ROOT / "tools/armips/armips.exe", ROOT / "asm/hook.asm",
                    "-strequ", "EXE", (folder / "exe").as_posix(), "-strequ", "GAME", (folder / "game").as_posix(),
                    *(x for n, v in values.items() for x in ("-equ", n, hex(v)))], check=True)
    m = Machine()
    m.load(verify.EXE_BASE, (folder / "exe").read_bytes())
    bios = BIOS.read_bytes()
    m.load(0xBFC00000 + 0x69D68, bios[0x69D68:0x69D68 + 30 * 2965])
    m.calls[KROM] = lambda code: 0xBFC00000 + 0x69D68 + 30 * level1(code)
    return m


def level1(code):
    """Place of a level-1 kanji in the BIOS font and the game's: rows of 94 from JIS row 16."""
    lead, trail = code >> 8, code & 255
    row = (lead - 0x81) * 2 + (trail >= 0x9F)
    cell = trail - 0x9F if trail >= 0x9F else trail - 0x40 - (trail > 0x7F)
    return (row - 15) * 94 + cell


def shrink(lines):
    lines = list(lines)
    while len(lines) > 11:
        costs = [bin(a ^ b).count("1") for a, b in zip(lines, lines[1:])]
        i = costs.index(min(costs))
        lines[i:i + 2] = [lines[i] | lines[i + 1]]
    return lines


def turn(lines, width):
    return [sum((row >> (width - 1 - x) & 1) << (len(lines) - 1 - y) for y, row in enumerate(lines))
            for x in range(width)]


def expected(code):
    at = 0x69D68 + 30 * level1(code)
    raw = BIOS.read_bytes()[at:at + 30]
    rows = shrink([(raw[2 * y] << 8 | raw[2 * y + 1]) >> 1 for y in range(15)])
    rows = turn(shrink(turn(rows, 15)), 11)
    bits = 0
    for row in rows:
        bits = bits << 12 | row << 1
    return (bits << 4).to_bytes(17, "big")


def glyph(machine, code):
    at = machine.run(0x8001FDBC, a0=code)
    return bytes(machine.read(at + i, 1) for i in range(17)), at


@pytest.mark.parametrize("char", "亜唖娃一龍由麗腕")
def test_kanji_come_from_the_bios_font(machine, char):
    code = int.from_bytes(char.encode("cp932"), "big")
    drawn, _ = glyph(machine, code)
    assert drawn == expected(code) and any(drawn)


def test_narrow_codes_reach_their_glyphs(machine):
    for index in (0, 1, 187, 188, 375, 376, 840, 188 * len(narrow.LEADS) - 1):
        code = int.from_bytes(narrow.code(index), "big")
        assert machine.run(0x8001FDBC, a0=code) == FONT + 17 * index, index


def test_the_code_check_accepts_narrow_codes_and_nothing_new_besides(machine):
    ok = lambda code: bool(machine.run(0x8001FE8C, a0=code))
    assert all(map(ok, (0x8140, 0x889F, 0x9872, 0x8540, 0x86FC, 0xEB40, 0xEFFC)))
    assert not any(map(ok, (0x813F, 0x9873, 0x989F, 0xE040, 0xEAA4, 0xF040)))
