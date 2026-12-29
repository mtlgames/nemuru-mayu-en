"""The two codecs the redrawn graphics go back through: the game's LZ16 and the movie's run/level bitstream."""
import struct
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import lz16  # noqa: E402
import mdec  # noqa: E402


@pytest.mark.parametrize("raw", [
    bytes(2), bytes(4096), bytes(range(256)) * 12, b"ab" * 3000,
    np.random.default_rng(1).integers(0, 4, 6000, np.uint8).tobytes(),
])
def test_lz16_roundtrip(raw):
    stream = lz16.compress(raw)
    assert lz16.decompress(stream, 0, len(raw)) == (raw, len(stream))


def test_movie_bitstream_roundtrip():
    rng = np.random.default_rng(2)
    count = mdec.COLUMNS * mdec.ROWS * mdec.BLOCKS
    escapes = [(0, 500), (30, -2), (62, 1), (0, -511)]  # no short code: written as escapes
    blocks = [[int(rng.integers(-512, 512)), (0, 1), (1, -1), escapes[i % 4]][:4 if i % 4 != 2 else 1] for i in range(count)]
    blocks[2] = [5, (62, 1)]
    stream, codes = mdec.encode(3, blocks)
    assert len(stream) % 4 == 0 and struct.unpack_from("<4H", stream) == (codes, 0x3800, 3, 2)
    assert mdec.decode(stream) == (3, blocks)


def test_movie_macroblock_keeps_a_flat_colour():
    picture = np.zeros((240, 320, 3))
    picture[:] = (200, 40, 90)
    blocks = mdec.macroblock(picture, 0, 0, 1) * (mdec.COLUMNS * mdec.ROWS)
    assert np.abs(mdec.rgb(1, blocks) - picture).max() < 4
