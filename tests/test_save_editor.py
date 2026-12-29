"""Unit tests for tools/debug/save.py (chained-XOR PS1 memory card framing and field editing)."""
import struct
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools" / "debug"))
import save as save_mod  # noqa: E402


def make_synthetic_card() -> bytearray:
    card = bytearray(131072)
    card[0:2] = b"MC"
    # Directory entry for block 1: BISLPS-02597MAYU-G0
    entry = bytearray(0x80)
    entry[0] = 0x51
    struct.pack_into("<I", entry, 4, 0x4000)
    struct.pack_into("<H", entry, 8, 1)
    name = b"BISLPS-02597MAYU-G0"
    entry[0x0A : 0x0A + len(name)] = name
    chk = 0
    for b in entry[:0x7F]:
        chk ^= b
    entry[0x7F] = chk
    card[0x80:0x100] = entry

    hdr = bytearray(save_mod.HEADER_SIZE)
    hdr[0:4] = b"SC\x13\x02"
    hdr[4:13] = "眠ル繭１".encode("cp932") + b"\x00"
    payload = bytearray(save_mod.PAYLOAD_SIZE)
    struct.pack_into("<H", hdr, 0x30, 114)
    struct.pack_into("<H", hdr, 0x32, 114)
    struct.pack_into("<H", payload, 0x1C16, 114)
    struct.pack_into("<H", payload, 0x15A8, 114)
    save_mod.pack_save(card, 1, hdr, payload)
    return card


def test_pack_unpack_roundtrip_and_checksum_detect():
    card = make_synthetic_card()
    blk, hdr, payload = save_mod.unpack_save(bytes(card), slot=0)
    assert blk == 1
    assert struct.unpack_from("<H", hdr, 0x30)[0] == 114
    assert struct.unpack_from("<H", payload, 0x1C16)[0] == 114

    # Corrupt 1 payload byte -> chained XOR check must fail
    bad = bytearray(card)
    bad[0x2000 + save_mod.HEADER_SIZE + 5] ^= 0x01
    with pytest.raises(ValueError, match="checksum mismatch"):
        save_mod.unpack_save(bytes(bad), slot=0)


def test_cli_edits_fields_and_keeps_valid_checksum(tmp_path):
    src = tmp_path / "base.mcd"
    dst = tmp_path / "edited.mcd"
    src.write_bytes(make_synthetic_card())

    rc = save_mod.main([
        str(src), "-o", str(dst),
        "--hp", "999", "--max-hp", "999", "--ip", "9999",
        "--stats", "111,222,333,444", "--spirit", "2",
        "--flags", "0x16c,0x16e", "--all-bestiary", "--all-magic",
    ])
    assert rc == 0
    _, hdr, payload = save_mod.unpack_save(dst.read_bytes(), slot=0)
    assert struct.unpack_from("<H", hdr, 0x30)[0] == 999
    assert struct.unpack_from("<H", hdr, 0x32)[0] == 999
    assert struct.unpack_from("<4H", hdr, 0x34) == (111, 222, 333, 444)
    assert struct.unpack_from("<4H", hdr, 0x3C) == (111, 222, 333, 444)
    assert struct.unpack_from("<H", payload, 0x1C16)[0] == 999
    assert struct.unpack_from("<H", payload, 0x15A8)[0] == 999
    assert struct.unpack_from("<H", payload, 0x1C18)[0] == 9999
    assert payload[0x158E] == 2
    assert all(b == 0xFF for b in payload[0x1DD0 : 0x1DD0 + 80])
    assert all(b == 0xFF for b in payload[0x1E20 : 0x1E20 + 80])
    assert all(b == 0x10 for b in payload[0x1DB5 : 0x1DB5 + 27])


@pytest.mark.skipif(not (ROOT / "work" / "saves" / "base.mcd").is_file(), reason="needs work/saves/base.mcd")
def test_real_game_save_unpacks():
    blk, hdr, payload = save_mod.unpack_save((ROOT / "work" / "saves" / "base.mcd").read_bytes(), slot=0)
    assert blk == 1
    assert hdr[0:2] == b"SC"
    assert len(payload) == save_mod.PAYLOAD_SIZE
