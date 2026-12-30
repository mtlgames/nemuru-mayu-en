"""The build's own checks must fail on the mistakes they exist for. No disc needed: each case is made by hand."""
import struct
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import encode  # noqa: E402
import insert  # noqa: E402
import leftover  # noqa: E402
import mips  # noqa: E402
import verify  # noqa: E402

HEADER = b"PS-X EXE" + bytes(0x1F8)


@pytest.fixture
def disc(tmp_path):
    (tmp_path / "SLPS_025.97").write_bytes(HEADER)
    return insert.Disc(tmp_path, {0: [(0x100, 0x140)]})


def test_a_write_to_the_header_is_refused(disc):
    with pytest.raises(ValueError, match="outside the allowed ranges"):
        disc.write(0, 0, b"X")
    assert disc.get(0) == HEADER


def test_a_byte_changed_behind_the_log_is_reported(disc):
    disc.write(0, 0x100, b"text")
    assert verify.writes(disc) == []
    disc.get(0)[0] = ord("X")  # no write() call, as a careless patcher would
    errors = verify.writes(disc)
    assert errors and all(e.startswith("DAT000") for e in errors) and any("orig=50 new=58" in e for e in errors)


def test_two_writers_may_not_collide(disc):
    disc.write(0, 0x100, bytes(16), clear=True)
    disc.write(0, 0x100, b"first")
    disc.write(0, 0x102, b"rst")  # the same bytes again: a shared half of two pointers
    with pytest.raises(ValueError, match="overwrites"):
        disc.write(0, 0x104, b"second")
    assert verify.writes(disc) == []


def test_a_write_to_the_file_after_the_last_save_is_reported(disc, tmp_path):
    """The packer reads the files, not the buffers the other checks read."""
    before = verify.digests(tmp_path)
    disc.write(0, 0x100, b"text")
    disc.save()
    assert verify.files(tmp_path, disc, before) == []
    raw = bytearray(disc.path(0).read_bytes())
    raw[0] = ord("X")
    disc.path(0).write_bytes(raw)
    assert verify.writes(disc) == []  # the buffer still reads "PS-X EXE"
    assert verify.files(tmp_path, disc, before) == ["SLPS_025.97: the file on disk differs from the audited bytes"]


def test_the_file_set_may_not_change(disc, tmp_path):
    before = verify.digests(tmp_path)
    (tmp_path / "EXTRA.BIN").write_bytes(b"x")
    assert verify.files(tmp_path, disc, before) == ["EXTRA.BIN: added or removed"]


def test_an_omitted_table_is_reported(monkeypatch):
    """What must be read back comes from the script rows, so an encoder that skips a table cannot lower the bar."""
    banks = insert.script()
    required = verify.inventory(banks)
    monkeypatch.setattr(encode, "english", lambda row: False)
    assert verify.inventory(banks) == required and required["battle"] == {"battle_000010"}
    read = {name: set(ids) for name, ids in required.items() if name != "battle"}
    assert verify.missing(required, read) == ["battle_000010: in battle but not read back"]
    assert sum(map(len, required.values())) == 10833 and len([t for t in required.values() if t]) == 131


def words(*values):
    return struct.pack(f"<{len(values)}I", *values)


LUI_V0 = 0x3C02801D          # lui   v0, 0x801d
ADDIU_A0 = 0x24440010        # addiu a0, v0, 0x10
ADDIU_A1 = 0x24450020        # addiu a1, v0, 0x20
JR_RA, NOP = 0x03E00008, 0


def test_every_consumer_of_a_shared_high_half_is_found():
    code = words(LUI_V0, ADDIU_A0, ADDIU_A1, JR_RA, NOP, ADDIU_A0)
    assert mips.consumers(code, 0, 0x80010000) == {(4, 0x801D0010), (8, 0x801D0020)}


def test_the_lui_in_a_branch_delay_slot_belongs_to_the_branch_target():
    # bnez s3, +3 / lui (slot) / lui (fall through) / j over / addiu / target: addiu / jr
    code = words(0x16600004, LUI_V0, LUI_V0, 0x08004006, ADDIU_A0, ADDIU_A1, JR_RA, NOP)
    assert mips.reaching(code, 16, 0x80010000) == [8]
    assert mips.reaching(code, 20, 0x80010000) == [4]


def test_a_jump_into_a_hooked_pair_is_found():
    base = 0x80010000
    code = words(NOP, NOP, NOP, 0x1000FFFD)  # b back to the second word
    assert mips.jumps_into(code, base, base + 4, base + 12) == []  # lands on the first word: fine
    assert mips.jumps_into(code, base, base, base + 12) == [12]


def test_leftover_needs_a_string_the_game_can_reach():
    exe = bytes(0x80071C48 - verify.EXE_BASE + 82)
    known = leftover.drawable(exe)
    data = words(JR_RA, NOP) + bytes(0x4000) + "テスト".encode("cp932") + b"\0\0"
    program = leftover.Program(0, data, {0: []}, known)
    assert not program.reachable(data, 0x4008, 6)
    program = leftover.Program(0, data, {0: [verify.EXE_BASE + 0x4008]}, known)
    assert program.reachable(data, 0x4008, 6)
    assert not leftover.on_character(b"\0\x81\x40\x82\x8d\0", 2) and leftover.on_character(b"\0\x81\x40\x82\x8d\0", 3)
