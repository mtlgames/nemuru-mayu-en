"""Setup checks: the dump is the one the notes describe, and no template placeholder is left in the build's inputs."""
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import check_rom  # noqa: E402

DISC = ROOT / "rom" / "Nemuru Mayu (Japan).bin"


def test_rom_sha1_is_filled_in():
    lines = [x for x in (ROOT / "rom.sha1").read_text(encoding="utf-8").splitlines() if x and not x.startswith("#")]
    assert lines and all(re.fullmatch(r"[0-9a-f]{40}  rom/.+", x) for x in lines)


@pytest.mark.skipif(not DISC.is_file(), reason="needs the original disc")
def test_dump_matches():
    check_rom.check()


@pytest.mark.skipif(not DISC.is_file(), reason="needs the original disc")
def test_disc_is_raw_mode2():
    assert DISC.stat().st_size % 2352 == 0
    with open(DISC, "rb") as f:
        f.seek(16 * 2352)
        sector = f.read(2352)
    assert sector[:12] == b"\x00" + b"\xff" * 10 + b"\x00" and sector[15] == 2
    assert sector[24:30] == b"\x01CD001"
