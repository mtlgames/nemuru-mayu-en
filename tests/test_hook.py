"""The routines of asm/hook.asm, assembled and run (tests/mipsrun.py): narrow codes, the code check, the kanji the
BIOS font supplies, and the save summary's class line and name. Needs the original disc (or work/disc) and the BIOS."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(Path(__file__).parent))
import build  # noqa: E402
import encode  # noqa: E402
import insert  # noqa: E402
import narrow  # noqa: E402
import verify  # noqa: E402
from mipsrun import Machine  # noqa: E402

BIOS = ROOT / "tools/bios/scph5500.bin"
FONT, CODE = 0x80063C10, 0x80068000
TITLES, NAME_PAIRS, NAME_BUFFER = CODE + 0x5000, CODE + 0x5100, CODE + 0x5200
STRINGS, RECORDS, DOLL_NAMES = CODE + 0x5300, CODE + 0x6000, CODE + 0x5080
KROM, WIDTH, DRAW, MEMCPY, COLOURS = 0x8003384C, 0x8005BB5C, 0x8005B6FC, 0x800492F8, 0x80151558
CLASS_LINE, HIDDEN = 0x8015138C, 0x200


@pytest.fixture(scope="module")
def assembled(tmp_path_factory):
    """{file number: bytes} of the hooked files, assembled over the originals."""
    tree = ROOT / "work/disc"
    if not (tree / "SLPS_025.97").exists():
        if not build.SOURCE.exists():
            pytest.skip("needs the original disc")
        build.check_rom.check()
        folder = tmp_path_factory.mktemp("disc")
        build.unpack(folder)
        tree = folder / "tree"
    folder = tmp_path_factory.mktemp("hook")
    paths = {}
    for number in insert.HOOKED:
        paths[number] = folder / insert.HOOKED[number]
        paths[number].write_bytes(insert.Disc(tree).path(number).read_bytes())
    insert.assemble(paths, narrow=FONT, code=CODE, code_room=verify.CODE_ROOM, dict_offs=CODE + 0x1000,
                    dict_words=CODE + 0x2000, ext_table=CODE + 0x3000, scan=CODE + 0x4000, titles=TITLES,
                    doll_names=DOLL_NAMES, name_pairs=NAME_PAIRS, name_buffer=NAME_BUFFER)
    return {number: path.read_bytes() for number, path in paths.items()}


def load(assembled):
    m = Machine()
    for number, data in assembled.items():
        if number in (0, 3):
            m.load(verify.CODE_FILES[number], data)
    return m


@pytest.fixture(scope="module")
def machine(assembled):
    if not BIOS.exists():
        pytest.skip("needs the BIOS")
    m = load(assembled)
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


def units(text):
    """The game's measure in 4 px units: 2 for a one-byte letter, 3 for a two-byte cell."""
    total, i = 0, 0
    while i < len(text):
        total, i = (total + 3, i + 2) if text[i] >= 0x80 else (total + 2, i + 1)
    return total


@pytest.fixture(scope="module")
def summary(assembled):
    """The save summary's routines, with the strings the build makes and stand-ins for the game's own calls."""
    rows = json.loads((ROOT / "script/exe.json").read_text(encoding="utf-8"))
    glyphs = encode.Glyphs()
    strings, pairs = insert.summary_strings(assembled[0], rows, glyphs)
    m, draws = load(assembled), []
    at = STRINGS
    for i, raw in enumerate(strings):
        m.load(at, raw + b"\0")
        m.write(TITLES + 4 * i, at, 4)
        at += len(raw) + 1
    m.load(NAME_PAIRS, pairs)

    def text(address):
        out = bytearray()
        while m.read(address + len(out), 1):
            out.append(m.read(address + len(out), 1))
        return bytes(out)

    def clobber(value=0):
        for register in (*range(3, 16), 24, 25):  # what a real call may leave behind
            m.r[register] = 0xBAD0BAD0
        return value

    def draw(x):
        draws.append((x, m.r[5], text(m.r[7])))
        return clobber()

    def memcpy(to):
        source, size = m.r[5], m.r[6]
        m.load(to, bytes(m.read(source + i, 1) for i in range(size)))
        return clobber(to)

    m.calls.update({WIDTH: lambda s: clobber(units(text(s))), DRAW: draw, MEMCPY: memcpy,
                    COLOURS: lambda _: clobber()})
    return m, draws, strings, pairs


def merged(intervals):
    out = []
    for start, end in sorted(intervals):
        if out and start <= out[-1][1]:
            assert start == out[-1][1], f"overlap at {start}"
            out[-1][1] = end
        else:
            out.append([start, end])
    return out


@pytest.mark.parametrize("y", (0x60, 0xA8, 0xB4))  # the panels' class line and the duel screen's two
def test_every_class_line_fits_and_shows_exactly_what_it_drew(summary, y):
    m, draws, strings, _ = summary
    lines_seen = set()
    for title in range(6):
        for rank in range(5):
            draws.clear()
            m.r[5], m.r[6], m.r[7] = 0x240, y, title
            m.write(0x801FF000 + 0x10, rank, 4)
            first = m.run(CLASS_LINE, a0=RECORDS)
            whole = sum(map(units, (strings[title], strings[6 + rank], strings[16 + title])))
            two = whole > 32  # 128 px: the texture row is free up to the "LIFE POINT" label
            lines_seen.add(two)
            assert [s for *_, s in draws] == [strings[title], strings[(11 if two else 6) + rank], strings[16 + title]]

            texture, screen = {}, {}
            for x, row, s in draws:
                assert 0x240 <= x and x + units(s) <= 0x240 + 32
                texture.setdefault(row, []).append(((x - 0x240) * 4, (x - 0x240 + units(s)) * 4))
            shown = {}
            for record in range(3):
                for at in (RECORDS + 0x24 * record + 4, RECORDS + 0x24 * record + 0x10):
                    sx, sy = ((m.read(at + i, 2) ^ 0x8000) - 0x8000 for i in (0, 2))
                    w, u, v = m.read(at + 4, 1), m.read(at + 6, 1), m.read(at + 7, 1)
                    if sy == HIDDEN:
                        continue
                    assert w > 0  # a zero width draws a 256 px band
                    shown.setdefault(y + v, []).append((u, u + w))
                    screen.setdefault(sy, []).append((sx, sx + w))
            assert {row: merged(v) for row, v in shown.items()} == {row: merged(v) for row, v in texture.items()}
            laid = [merged(screen[sy]) for sy in sorted(screen)]
            assert len(laid) == (2 if two else 1) and all(len(line) == 1 for line in laid)
            assert laid[0][0] == [0, 4 * first] and 4 * first <= 128  # what the caller centres
            if two:  # with or without the separator, so never one line with nothing between class and ability
                width = 4 * units(strings[16 + title])
                assert laid[1][0] == [(4 * first - width) // 2, (4 * first - width) // 2 + width]
    assert lines_seen == {False, True}


def test_the_doll_screen_shows_the_whole_name(assembled):
    rows = {bank: json.loads((ROOT / f"script/{bank}.json").read_text(encoding="utf-8")) for bank in ("exe", "center")}
    suffix = next(r for r in rows["center"] if r["id"] == insert.DOLL)
    names = insert.doll_names(assembled[0], rows["exe"], suffix, encode.Glyphs())
    m, seen = load(assembled), {}
    m.load(verify.CODE_FILES[15], assembled[15])
    for i, raw in enumerate(names):
        m.load(STRINGS + 0x40 * i, raw + b"\0")
        m.write(DOLL_NAMES + 4 * i, STRINGS + 0x40 * i, 4)

    def note(key):
        def call(a0):
            seen.setdefault(key, []).append((a0, m.r[5], m.r[7]))
            return 0
        return call

    # clear, draw, small draw, time of day, one stat, number to text
    m.calls.update({0x8002FA1C: lambda at: note("clear")(m.read(at + 4, 2)), DRAW: note("draw"), 0x8005B8D8: note("small"),
                    0x80022748: lambda _: 0, 0x800212B4: lambda _: 0, 0x8005BE10: lambda _: 0})
    for rank in range(5):
        seen.clear()
        m.write(0x8012AD80, rank, 1)
        m.run(0x801D344C)
        assert seen["draw"] == [(0x240, 0x50, STRINGS + 0x40 * rank)]
        shown = m.read(0x8019B6D6, 1)
        assert 4 * units(names[rank]) <= shown == 4 * seen["clear"][0][0], rank
        assert [x for x, *_ in seen["small"]] == [0x240, *range(0x240, 0x240 + 54, 6)]


def test_label_sprites_are_as_wide_as_their_english(assembled):
    """center.bin's {u, v, width, height} records. Two narrow letters or one full character take 12 px, an ASCII
    letter 8."""
    center = {r["id"]: r for r in json.loads((ROOT / "script/center.json").read_text(encoding="utf-8"))}
    data, base, glyphs = assembled[15], verify.OVERLAYS[15], encode.Glyphs()

    def pixels(key):
        raw, total, i = encode.encode(center[key], glyphs), 0, 0
        while i < len(raw):
            wide = raw[i] >= 0x80
            total, i = total + (12 if wide else 8), i + 1 + wide
        return total

    goals = ["center_025F0E", "center_025F21", "center_025F36", "center_025F4F", "center_025F60", "center_025F75"]
    for at in (0x80187E3E, 0x80187E61):
        assert [data[at + 5 * i - base] for i in range(6)] == [pixels(k) for k in goals]
        for i, key in enumerate(goals):  # {x, y, shape}: x is the centre, and the list is flush left
            place = data.index((at - 2 + 5 * i).to_bytes(4, "little")) - 4
            assert int.from_bytes(data[place:place + 2], "little", signed=True) - pixels(key) // 2 == -88, key
    assert data[0x801AFC34 - base] == pixels("center_04D59D")
    # the weapon types: x, y, shape, u, v, palette
    types = [data[0x801AF676 + 11 * i - base:][:11] for i in range(5)]
    assert [t[8] for t in types] == [24 * i for i in range(5)]
    shapes = [data[int.from_bytes(t[4:8], "little") - base:][:4] for t in types]
    assert shapes == [bytes([0, 0xC0, width, 12]) for width in (24, 24, 24, 24, 12)]
    assert pixels("center_04D5A2") == 108


def test_every_legal_name_fits_its_120_px(summary, assembled):
    """The default name's one-byte letters, cut anywhere, then full-width characters up to 20 bytes."""
    m, _, _, pairs = summary
    jal = int.from_bytes(assembled[4][0x801D0F58 - 0x80163058:][:4], "little")
    name_fit, source = 0x80000000 | (jal & 0x3FFFFFF) << 2, STRINGS + 0x400
    back = {pairs[i+2:i+4]: pairs[i:i+2] for i in range(0, len(pairs), 4)}
    for letters in range(11):
        for count in range((20 - letters) // 2 + 1):
            name = b"Cursed One"[:letters] + ("Ｗ" * count).encode("cp932")
            m.load(source, name + b"\0")
            m.r[16] = source
            width = m.run(name_fit, a0=source)
            drawn = bytes(iter((lambda at=iter(range(64)): m.read(m.r[16] + next(at), 1)), 0))
            assert width == units(drawn) <= 30, name
            if units(name) <= 30:
                assert m.r[16] == source and drawn == name
                continue
            assert m.r[16] == NAME_BUFFER
            plain, i = b"", 0
            while i < len(drawn):
                if drawn[i:i+2] in back:
                    plain, i = plain + back[drawn[i:i+2]], i + 2
                else:
                    plain, i = plain + drawn[i:i+1], i + 1
            pad = b" " if letters % 2 else b""
            assert plain == name[:letters] + pad + name[letters:]
