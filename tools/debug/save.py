"""Edit a game-written Nemuru Mayu PS1 memory card (.mcd) and recompute its chained-XOR frame checksums.

Always start from a real game-written base card (work/saves/base.mcd), never from zeros.

Examples:
    python -X utf8 tools/debug/save.py work/saves/base.mcd --info
    python -X utf8 tools/debug/save.py work/saves/base.mcd -o work/saves/stress_max.mcd \
        --hp 999 --max-hp 999 --ip 9999 --stats 999,999,999,999 --all-bestiary --all-magic
"""
import argparse
import struct
import sys
from pathlib import Path

BLOCK_SIZE = 0x2000
SAVE_BLOCKS = 2
HEADER_SIZE = 0x200
PAYLOAD_SIZE = 0x2A30
NUM_FRAMES = 86  # ceil(0x2A30 / 0x7F)
FRAME_SIZE = 0x80
FRAME_DATA = 0x7F


def find_save_block(card: bytes, slot: int = 0) -> int:
    """Return the starting block index (1..15) of BISLPS-02597MAYU-G<slot>."""
    target = f"BISLPS-02597MAYU-G{slot}".encode("ascii")
    for blk in range(1, 16):
        entry = card[blk * 0x80 : (blk + 1) * 0x80]
        if entry[0] == 0x51 and entry[0x0A : 0x0A + len(target)] == target:
            return blk
    raise ValueError(f"Save slot {target.decode()} not found in memory card")


def unpack_save(card: bytes, slot: int = 0) -> tuple[int, bytearray, bytearray]:
    """Extract (start_block, header[0x200], payload[0x2A30]) verifying every chained-XOR frame."""
    blk_idx = find_save_block(card, slot)
    off = blk_idx * BLOCK_SIZE
    raw = card[off : off + SAVE_BLOCKS * BLOCK_SIZE]
    hdr = bytearray(raw[:HEADER_SIZE])
    payload = bytearray()
    prev = 0
    for i in range(NUM_FRAMES):
        fr = raw[HEADER_SIZE + i * FRAME_SIZE : HEADER_SIZE + (i + 1) * FRAME_SIZE]
        calc = prev
        for b in fr[1:]:
            calc ^= b
        if calc != fr[0]:
            raise ValueError(f"Frame {i} checksum mismatch: stored=0x{fr[0]:02X}, expected=0x{calc:02X}")
        prev = fr[0]
        payload.extend(fr[1:])
    return blk_idx, hdr, bytearray(payload[:PAYLOAD_SIZE])


def pack_save(card: bytearray, blk_idx: int, hdr: bytes, payload: bytes) -> None:
    """Write header + chained-XOR framed payload back into card at blk_idx."""
    assert len(hdr) == HEADER_SIZE
    assert len(payload) == PAYLOAD_SIZE
    off = blk_idx * BLOCK_SIZE
    card[off : off + HEADER_SIZE] = hdr
    padded = payload + bytes(NUM_FRAMES * FRAME_DATA - PAYLOAD_SIZE)
    prev = 0
    for i in range(NUM_FRAMES):
        chunk = padded[i * FRAME_DATA : (i + 1) * FRAME_DATA]
        chk = prev
        for b in chunk:
            chk ^= b
        fr_off = off + HEADER_SIZE + i * FRAME_SIZE
        card[fr_off] = chk
        card[fr_off + 1 : fr_off + FRAME_SIZE] = chunk
        prev = chk


def set_bit(buf: bytearray, base_off: int, bit_idx: int, value: bool = True) -> None:
    word_off = base_off + (bit_idx >> 5) * 4
    w = struct.unpack_from("<I", buf, word_off)[0]
    mask = 1 << (bit_idx & 31)
    w = (w | mask) if value else (w & ~mask)
    struct.pack_into("<I", buf, word_off, w)


def describe(hdr: bytes, payload: bytes) -> str:
    slot_title = hdr[4:0x0D].split(b"\x00")[0].decode("cp932", errors="replace")
    hdr_name = hdr[0x0D:0x22].split(b"\x00")[0].decode("cp932", errors="replace")
    ram_name = payload[0x1579:0x158D].split(b"\x00")[0].decode("cp932", errors="replace")
    hp = struct.unpack_from("<H", payload, 0x1C16)[0]
    max_hp = struct.unpack_from("<H", payload, 0x15A8)[0]
    ip = struct.unpack_from("<H", payload, 0x1C18)[0]
    pwr, life, tech, spd = struct.unpack_from("<4H", payload, 0x159A)
    spirit = payload[0x158E]
    seen = sum(bin(b).count("1") for b in payload[0x1DD0 : 0x1DD0 + 80])
    analyzed = sum(bin(b).count("1") for b in payload[0x1E20 : 0x1E20 + 80])
    return (
        f"slot={slot_title!r} name={ram_name!r} (hdr={hdr_name!r}) spirit=0x{spirit:02X} "
        f"HP={hp}/{max_hp} IP={ip} stats=({pwr},{life},{tech},{spd}) "
        f"bestiary=seen:{seen}/analyzed:{analyzed}"
    )


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("card", help="Input .mcd memory card file")
    ap.add_argument("-o", "--out", help="Output .mcd memory card file")
    ap.add_argument("--slot", type=int, default=0, help="Save slot 0..3 (default 0 = G0)")
    ap.add_argument("--info", action="store_true", help="Print decoded save summary")
    ap.add_argument("--name", help="Set protagonist name (Shift-JIS/ASCII, max 19 bytes)")
    ap.add_argument("--hp", type=int, help="Set current HP")
    ap.add_argument("--max-hp", type=int, help="Set max HP")
    ap.add_argument("--ip", type=int, help="Set Image Points (0..9999)")
    ap.add_argument("--stats", help="Set POWER,LIFE,TECH,SPEED (4 comma-separated ints)")
    ap.add_argument("--spirit", type=lambda s: int(s, 0), help="Set active spirit ID (e.g. 0..3 or 0xFF)")
    ap.add_argument("--flags", help="Comma-separated story flag IDs to set (hex or dec)")
    ap.add_argument("--all-bestiary", action="store_true", help="Mark all 630 bestiary entries seen + analyzed")
    ap.add_argument("--all-magic", action="store_true", help="Set magic slots 0..31 to level 16")
    args = ap.parse_args(argv)

    card = bytearray(Path(args.card).read_bytes())
    blk_idx, hdr, payload = unpack_save(card, args.slot)

    if args.name is not None:
        raw_name = args.name.encode("cp932")[:19]
        hdr[0x0D:0x21] = raw_name.ljust(20, b"\x00")
        payload[0x1579:0x158D] = raw_name.ljust(20, b"\x00")
    if args.hp is not None:
        struct.pack_into("<H", hdr, 0x30, args.hp)
        struct.pack_into("<H", payload, 0x1C16, args.hp)
    if args.max_hp is not None:
        struct.pack_into("<H", hdr, 0x32, args.max_hp)
        struct.pack_into("<H", payload, 0x15A8, args.max_hp)
    if args.ip is not None:
        struct.pack_into("<H", payload, 0x1C18, min(9999, max(0, args.ip)))
    if args.stats is not None:
        vals = [int(x) for x in args.stats.split(",")]
        if len(vals) != 4:
            sys.exit("--stats needs 4 comma-separated integers: POWER,LIFE,TECH,SPEED")
        struct.pack_into("<4H", hdr, 0x34, *vals)
        struct.pack_into("<4H", hdr, 0x3C, *vals)
        struct.pack_into("<4H", payload, 0x159A, *vals)
    if args.spirit is not None:
        hdr[0x22] = args.spirit & 0xFF
        payload[0x158E] = args.spirit & 0xFF
    if args.flags:
        for tok in args.flags.split(","):
            set_bit(payload, 0x011C, int(tok.strip(), 0), True)
    if args.all_bestiary:
        for i in range(80):
            payload[0x1DD0 + i] = 0xFF
            payload[0x1E20 + i] = 0xFF
    if args.all_magic:
        for i in range(0x1B):  # 0x1FB5..0x1FCF (27 magic slots, right before bestiary @ 0x1FD0)
            payload[0x1DB5 + i] = 0x10

    if args.info or not args.out:
        print(describe(hdr, payload))
    if args.out:
        pack_save(card, blk_idx, hdr, payload)
        # Re-verify roundtrip before writing
        unpack_save(bytes(card), args.slot)
        out_path = Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_bytes(card)
        print(f"Wrote {out_path} ({describe(hdr, payload)})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
