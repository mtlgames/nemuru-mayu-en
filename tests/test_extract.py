"""Fast script and format tests. The slow test re-extracts from the original disc."""
import json
import sys
import tempfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import extract as ex  # noqa: E402


@pytest.fixture(scope="module")
def table():
    return ex.codec()


def test_controls(table):
    raw = b"\x10\0\x08\x04\x05\x11\0\x80\xfd\x06\x1e\x03\0" + "　……".encode("cp932") + b" \0"
    jp, size = table.decode(raw)
    assert jp == "{color:00}{hero}[04]{br}{item:0080}{icon:06}{jump:0300}　…… {end}"
    assert size == len(raw)
    assert table.encode(jp) == raw
    with pytest.raises(ValueError, match="malformed message"):
        ex.row(table, "test", b"\x10\0", 0, 2, "dialogue")


def test_vm_lengths():
    line = "あ".encode("cp932") * 150
    long = b"\x42\x2c\x01" + line + b"\0"
    assert ex.event_fields(long, 0, len(long)) == [(3, 304, 2)]
    assert ex.event_fields(long, 0, len(long)-1) == []
    choices = bytes.fromhex("3a0202 00010600 02 e3a9 00 00020700 04 8268826f 00")
    assert ex.event_fields(choices, 0, len(choices)) == [(8, 11, 1), (16, 21, 1)]
    assert not ex.event_fields(choices[:-1]+b"!", 0, len(choices))
    for op in (0x10, 0x3B):
        single = bytes([op, 2, 16, 0, 0])
        assert ex.event_fields(single, 0, len(single)) == [(2, 5, 1)]


def test_reference_forms():
    # An unaligned u32 and LUI / JAL / ADDIU in the delay slot with signed low half.
    block = bytes.fromhex("00000000 0180053c 1234000c 0080a524 00 00800080")
    assert ex.pointers(block, 0x80000000, {0x8000}) == {0x8000: [17, [4, 12]]}


def test_source_check_and_no_clobber(tmp_path):
    keys = tmp_path / "keys.json"
    folder = tmp_path / "script"
    path = folder / "example.json"
    original = {"example": [{"id": "example_000001", "jp": "　…"}]}
    ex.script_files(original, {}, "en", False, folder, keys)
    saved = json.loads(path.read_text(encoding="utf8"))
    saved[0].update(en=" ...", status="done")
    path.write_text(json.dumps(saved), encoding="utf8")
    ex.script_files(original, {}, "en", True, folder, keys)
    with pytest.raises(ValueError, match="overwrite"):
        ex.script_files(original, {}, "en", False, folder, keys)
    saved[0]["jp"] = "…"
    path.write_text(json.dumps(saved), encoding="utf8")
    with pytest.raises(ValueError, match="jp differs"):
        ex.script_files(original, {}, "en", True, folder, keys)


def test_source_inventory(table):
    ids = set()
    for path in ex.SCRIPT.glob("*.json"):
        rows = json.loads(path.read_text(encoding="utf8"))
        for r in rows:
            assert r["id"] not in ids
            ids.add(r["id"])
            raw = table.encode(r["jp"] + "{end}")
            assert len(raw) == r["size"] <= r["max"] + 1
            assert table.decode(raw) == (r["jp"] + "{end}", r["size"])
            if "jumps" in r:
                assert r["id"] == "center_02A356"
                assert len(r["jumps"]) == 5
                assert all(raw[p] == 0x16 and raw[q] in (0x16, 0x81) for p, q in r["jumps"])
        if path.stem.startswith("map_"):
            for left, right in zip(rows, rows[1:]):
                assert left["offset"] + left["size"] <= right["offset"]
            assert all(r["max"] < 256**r["length_width"] for r in rows)
    assert len(ids) == 10868
    assert {"battle_names_0CFEDC", "battle_names_17F1E64", "battle_000010",
            "map_018FE5", "map_5D54E9"} <= ids
    assert "map_5D54F5" not in ids  # length-like bytes inside a message


@pytest.mark.slow
@pytest.mark.skipif(not ex.build.SOURCE.with_suffix(".bin").is_file(), reason="needs the original disc")
def test_disc_roundtrip():
    ex.check_rom.check()
    with tempfile.TemporaryDirectory() as temp:
        ex.build.unpack(Path(temp))
        banks, keyboards = ex.extract(Path(temp) / "tree")
    ex.script_files(banks, keyboards, "en", True)
