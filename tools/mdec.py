"""PlayStation STR video (version 2): read a frame into its run/level symbols and write it back.

Blocks that are not redrawn keep their symbols, so they decode to exactly the original pixels. A frame is 20x15
macroblocks, column by column, each Cr, Cb, Y0..Y3. A block is a 10-bit DC, run/level codes (MPEG-1 table B.14,
escape = 000001 + 6-bit run + 10-bit level) and the end code 10. Bits fill 16-bit little-endian words from the top.
"""
import struct

import numpy as np

COLUMNS, ROWS, BLOCKS = 20, 15, 6
SECTOR, PAYLOAD = 2336, 2016  # bytes of a sector in the dumped file, bitstream bytes in a video sector
ZIGZAG = [0, 1, 8, 16, 9, 2, 3, 10, 17, 24, 32, 25, 18, 11, 4, 5, 12, 19, 26, 33, 40, 48, 41, 34, 27, 20, 13, 6, 7,
          14, 21, 28, 35, 42, 49, 56, 57, 50, 43, 36, 29, 22, 15, 23, 30, 37, 44, 51, 58, 59, 52, 45, 38, 31, 39, 46,
          53, 60, 61, 54, 47, 55, 62, 63]
QUANT = np.array([
    2, 16, 19, 22, 26, 27, 29, 34, 16, 16, 22, 24, 27, 29, 34, 37, 19, 22, 26, 27, 29, 34, 34, 38,
    22, 22, 26, 27, 29, 34, 37, 40, 22, 26, 27, 29, 32, 35, 40, 48, 26, 27, 29, 32, 35, 40, 48, 58,
    26, 27, 29, 34, 38, 46, 56, 69, 27, 29, 35, 38, 46, 56, 69, 83], np.float64)


def _series(prefix, width, first, pairs):
    """Consecutive codes counting down from `first`, after `prefix` zeros."""
    return {pair: "0" * prefix + format(first - i, f"0{width}b") for i, pair in enumerate(pairs)}


CODES = {
    (0, 1): "11", (1, 1): "011", (0, 2): "0100", (2, 1): "0101", (0, 3): "00101", (3, 1): "00111", (4, 1): "00110",
    (1, 2): "000110", (5, 1): "000111", (6, 1): "000101", (7, 1): "000100", (0, 4): "0000110", (2, 2): "0000100",
    (8, 1): "0000111", (9, 1): "0000101", (0, 5): "00100110", (0, 6): "00100001", (1, 3): "00100101",
    (3, 2): "00100100", (10, 1): "00100111", (11, 1): "00100011", (12, 1): "00100010", (13, 1): "00100000",
    (0, 7): "0000001010", (1, 4): "0000001100", (2, 3): "0000001011", (4, 2): "0000001111",
    (5, 2): "0000001001", (14, 1): "0000001110", (15, 1): "0000001101", (16, 1): "0000001000",
    (0, 8): "000000011101", (0, 9): "000000011000", (0, 10): "000000010011", (0, 11): "000000010000",
    (1, 5): "000000011011", (2, 4): "000000010100", (3, 3): "000000011100", (4, 3): "000000010010",
    (6, 2): "000000011110", (7, 2): "000000010101", (8, 2): "000000010001", (17, 1): "000000011111",
    (18, 1): "000000011010", (19, 1): "000000011001", (20, 1): "000000010111", (21, 1): "000000010110",
    (0, 12): "0000000011010", (0, 13): "0000000011001", (0, 14): "0000000011000", (0, 15): "0000000010111",
    (1, 6): "0000000010110", (1, 7): "0000000010101", (2, 5): "0000000010100", (3, 4): "0000000010011",
    (5, 3): "0000000010010", (9, 2): "0000000010001", (10, 2): "0000000010000",
    **_series(8, 5, 31, [(22, 1), (23, 1), (24, 1), (25, 1), (26, 1)]),
    **_series(9, 5, 31, [(0, level) for level in range(16, 32)]),
    **_series(10, 5, 24, [(0, level) for level in range(32, 41)]),
    **_series(10, 5, 31, [(1, level) for level in range(8, 15)]),
    **_series(11, 5, 19, [(1, 15), (1, 16), (1, 17), (1, 18)]),
    (6, 3): "0000000000010100",
    **_series(11, 5, 26, [(11, 2), (12, 2), (13, 2), (14, 2), (15, 2), (16, 2)]),
    **_series(11, 5, 31, [(27, 1), (28, 1), (29, 1), (30, 1), (31, 1)]),
}
EOB, ESCAPE = "10", "000001"
END = "0111111111"


def _lookup():
    table = [None] * (1 << 16)
    for symbol, code in [*CODES.items(), ("end", EOB), ("escape", ESCAPE)]:
        free = 16 - len(code)
        start = int(code, 2) << free
        if any(table[start:start + (1 << free)]):
            raise ValueError(f"code {code} is not prefix-free")
        table[start:start + (1 << free)] = [(symbol, len(code))] * (1 << free)
    return table


TABLE = _lookup()


def decode(stream):
    """(qscale, blocks): each block is [dc, (run, level), ...], in bitstream order."""
    _, magic, qscale, version = struct.unpack_from("<4H", stream)
    if magic != 0x3800 or version != 2:
        raise ValueError(f"not a version 2 frame: {magic:#x} {version}")
    words = struct.unpack_from(f"<{(len(stream) - 8) // 2}H", stream, 8)
    bits = "".join(format(w, "016b") for w in words) + "0" * 32
    at, blocks = 0, []
    for _ in range(COLUMNS * ROWS * BLOCKS):
        dc = int(bits[at:at+10], 2)
        at += 10
        block, place = [dc - 1024 if dc & 512 else dc], 0
        while True:
            entry = TABLE[int(bits[at:at+16], 2)]
            if entry is None:
                raise ValueError(f"bad code at bit {at}")
            symbol, length = entry
            at += length
            if symbol == "end":
                break
            if symbol == "escape":
                run, level = int(bits[at:at+6], 2), int(bits[at+6:at+16], 2)
                at += 16
                level -= 1024 if level & 512 else 0
            else:
                run, level = symbol
                if bits[at] == "1":
                    level = -level
                at += 1
            place += run + 1
            if place > 63:
                raise ValueError("block overflow")
            block.append((run, level))
        blocks.append(block)
    return qscale, blocks


def encode(qscale, blocks):
    """The frame's bitstream, padded to a multiple of 4 bytes, and the MDEC code count its header carries."""
    bits, count = [], 0
    for block in blocks:
        bits.append(format(block[0] & 1023, "010b"))
        for run, level in block[1:]:
            code = CODES.get((run, abs(level)))
            if code:
                bits.append(code + ("1" if level < 0 else "0"))
            else:
                bits.append(ESCAPE + format(run, "06b") + format(level & 1023, "010b"))
        bits.append(EOB)
        count += len(block) + 1
    bits.append(END)
    text = "".join(bits)
    text += "0" * (-len(text) % 16)
    words = [int(text[i:i+16], 2) for i in range(0, len(text), 16)]
    half = (count + 1) // 2
    header = struct.pack("<4H", (half + 31) & -32, 0x3800, qscale, 2)
    stream = header + struct.pack(f"<{len(words)}H", *words)
    return stream + bytes(-len(stream) % 4), (half + 31) & -32


def _basis():
    k, n = np.meshgrid(np.arange(8), np.arange(8), indexing="ij")
    basis = 0.5 * np.cos((2 * n + 1) * k * np.pi / 16)
    basis[0] /= np.sqrt(2)
    return basis


DCT = _basis()


def pixels(block, qscale):
    """8x8 samples (-128 based) of one block."""
    coef = np.zeros(64)
    coef[0] = block[0] * QUANT[0]
    place = 0
    for run, level in block[1:]:
        place += run + 1
        natural = ZIGZAG[place]
        coef[natural] = level * QUANT[natural] * qscale / 8
    return DCT.T @ coef.reshape(8, 8) @ DCT


def block_of(samples, qscale, keep=63):
    """Quantise 8x8 samples, dropping everything past the zigzag position `keep`."""
    coef = (DCT @ samples @ DCT.T).reshape(64)
    levels = np.clip(np.round(coef * 8 / (QUANT * qscale)), -511, 511).astype(int).tolist()
    block = [max(-512, min(511, round(float(coef[0] / QUANT[0]))))]
    run = 0
    for place in range(1, keep + 1):
        level = levels[ZIGZAG[place]]
        if level:
            block.append((run, level))
            run = 0
        else:
            run += 1
    return block


def rgb(qscale, blocks):
    """The frame as the console shows it, float RGB, 240x320x3."""
    out = np.zeros((ROWS * 16, COLUMNS * 16, 3))
    for m in range(COLUMNS * ROWS):
        x, y = divmod(m, ROWS)
        cr, cb, *luma = (pixels(b, qscale) for b in blocks[m * BLOCKS:(m + 1) * BLOCKS])
        lum = np.block([[luma[0], luma[1]], [luma[2], luma[3]]]) + 128
        cr, cb = (np.kron(c, np.ones((2, 2))) for c in (cr, cb))
        out[y*16:y*16+16, x*16:x*16+16] = np.stack(
            [lum + 1.402 * cr, lum - 0.3437 * cb - 0.7143 * cr, lum + 1.772 * cb], 2)
    return np.clip(out, 0, 255)


def macroblock(image, x, y, qscale, keep=63):
    """The six blocks that show the 16x16 tile (x, y) of an RGB image."""
    tile = image[y*16:y*16+16, x*16:x*16+16]
    r, g, b = tile[..., 0], tile[..., 1], tile[..., 2]
    lum = 0.299 * r + 0.587 * g + 0.114 * b
    cb, cr = (b - lum) / 1.772, (r - lum) / 1.402
    cr, cb = (c.reshape(8, 2, 8, 2).mean((1, 3)) for c in (cr, cb))
    lum = lum - 128
    parts = [cr, cb, lum[:8, :8], lum[:8, 8:], lum[8:, :8], lum[8:, 8:]]
    return [block_of(p, qscale, keep) for p in parts]


class Movie:
    """The video sectors of a dumped .STR: {frame number: [sector offsets in chunk order]}."""

    def __init__(self, data):
        self.data, self.frames = data, {}
        for at in range(0, len(data), SECTOR):
            if data[at+2] & 0x04 or data[at+8:at+12] != b"\x60\x01\x01\x80":
                continue
            chunk, count, number = struct.unpack_from("<HHI", data, at + 12)
            sectors = self.frames.setdefault(number, [None] * count)
            sectors[chunk] = at

    def stream(self, number):
        size = struct.unpack_from("<I", self.data, self.frames[number][0] + 20)[0]
        return b"".join(bytes(self.data[at+40:at+40+PAYLOAD]) for at in self.frames[number])[:size]

    def room(self, number):
        return len(self.frames[number]) * PAYLOAD

    def replace(self, number, stream, count):
        """Write a new bitstream over the frame's sectors. Returns the byte ranges touched."""
        qscale = struct.unpack_from("<H", stream, 4)[0]
        full = stream.ljust(self.room(number), b"\0")
        spans = []
        for i, at in enumerate(self.frames[number]):
            struct.pack_into("<I", self.data, at + 20, len(stream))
            struct.pack_into("<HHH", self.data, at + 28, count, 0x3800, qscale)
            self.data[at+40:at+40+PAYLOAD] = full[i*PAYLOAD:(i+1)*PAYLOAD]
            spans += [(at + 20, at + 24), (at + 28, at + 34), (at + 40, at + 40 + PAYLOAD)]
        return spans
