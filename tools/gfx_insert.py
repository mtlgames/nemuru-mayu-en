"""Put the redrawn pictures of gfx/out/ into the disc files, each inside the room of the one it replaces.
Addresses and formats: docs/re/graphics.md.
"""
import json
import struct

from PIL import Image

import lz16
from extract import require
from gfx import KEEP, OUT

TITLE, PROLOG, PROGRP, DUNGEON, DNGGRP = 4, 9, 10, 44, 45
DUNGEON_BASE = 0x80163058
CAPTIONS = (0x2460, 0x2B1A)  # image headers: u16 width in halfwords, u16 height, stream
CREDITS = (0x3B91C, 22)
CRAWL = (((0x1DAF6, 0x25EBA), (0x25ECC, 0x26808)), ((0x2681A, 0x2FB48), (0x2FB5A, 0x304AA)))  # left, right
PLAQUE = 0x1DEC


def picture(name):
    with Image.open(OUT / name) as image:
        return image.convert("L")


def indices(image, top):
    """Grey levels back to palette indices."""
    return bytes(round(v * top / 255) for v in image.tobytes())


def pack4(pixels):
    """Two pixels a byte, the left one in the low nibble."""
    return bytes(pixels[i] | pixels[i+1] << 4 for i in range(0, len(pixels), 2))


def unpack4(raw):
    return bytes(x for b in raw for x in (b & 15, b >> 4))


def put(disc, number, start, raw, room, what):
    stream = lz16.compress(raw)
    require(len(stream) <= room, f"{what}: {len(stream)} bytes compressed, room for {room}")
    disc.write(number, start, stream)
    return stream


def image4(disc, number, header, image, what):
    """Replace one 4bpp record; returns the offset just past the original."""
    data = disc.get(number)
    halfwords, height = struct.unpack_from("<HH", data, header)
    require((halfwords * 4, height) == image.size, f"{what}: {image.size} replaces {halfwords * 4}x{height}")
    _, used = lz16.decompress(data, header + 4, halfwords * height * 2)
    put(disc, number, header + 4, pack4(indices(image, 15)), used, what)
    return header + 4 + used


def captions(disc):
    for n, header in enumerate(CAPTIONS, 1):
        image4(disc, PROGRP, header, picture(f"caption_{n}.png"), f"caption {n}")


def credits(disc):
    strip = picture("credits.png")
    at, count = CREDITS
    top = 0
    for page in range(count):
        height = struct.unpack_from("<H", disc.get(TITLE), at + 2)[0]
        at = image4(disc, TITLE, at, strip.crop((0, top, 256, top + height)), f"credits page {page}")
        top += height
    require(top == strip.height, "credits pages do not cover the strip")


def crawl(disc):
    for n, halves in enumerate(CRAWL, 1):
        image = picture(f"crawl_{n}.png")
        for (start, end), box in zip(halves, ((0, 0, 256, 256), (256, 0, 320, 256))):
            part = image.crop(box)
            lz16.decompress(disc.get(PROLOG), start, part.width * part.height)  # the stream is where we think
            put(disc, PROLOG, start, part.tobytes(), end - start, f"crawl {n} at {start:#x}")


def plaque(disc):
    data = disc.get(DNGGRP)
    halfwords, height = struct.unpack_from("<HH", data, PLAQUE)
    require((halfwords, height) == (64, 16), "plaque sheet header")
    old, used = lz16.decompress(data, PLAQUE + 4, 2048)
    new = bytearray(indices(picture("plaque.png"), 15))
    old = unpack4(old)
    for x0, y0, x1, y1 in KEEP:  # the digits and animated dots stay as they are on the disc
        for y in range(y0, y1):
            new[y*256+x0:y*256+x1] = old[y*256+x0:y*256+x1]
    put(disc, DNGGRP, PLAQUE + 4, pack4(new), used, "plaque sheet")

    cels = json.loads((OUT / "plaque_cels.json").read_text(encoding="utf-8"))
    for address, sprites in cels["cels"].items():
        at = int(address, 16) - DUNGEON_BASE
        require(struct.unpack_from("<H", disc.get(DUNGEON), at)[0] == len(sprites), f"cel {address}: sprite count")
        for i, s in enumerate(sprites):
            record = at + 2 + 12 * i
            flag, _, _, _, _, _, _, clut = struct.unpack_from("<BBhhHBBH", disc.get(DUNGEON), record)
            disc.write(DUNGEON, record, struct.pack("<BBhhHBBH", flag, s["h"], s["x"], s["y"], s["w"], s["u"], s["v"], clut))
    at = int(cels["spirits"]["address"], 16) - DUNGEON_BASE
    for i, row in enumerate(cels["spirits"]["rows"]):
        disc.write(DUNGEON, at + 6 * i, struct.pack("<hB", row["x"], row["u"]))
        disc.write(DUNGEON, at + 6 * i + 4, struct.pack("<B", row["w"]))
    at = int(cels["floors"]["address"], 16) - DUNGEON_BASE
    for i, row in enumerate(cels["floors"]["rows"]):
        disc.write(DUNGEON, at + 8 * i, struct.pack("<hhB", row["labyrinth"], row["tower"], row["u"]))
        disc.write(DUNGEON, at + 8 * i + 6, struct.pack("<B", row["v"]))


def patch(disc):
    captions(disc)
    credits(disc)
    crawl(disc)
    plaque(disc)
    disc.save()
