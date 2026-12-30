"""The little MIPS decoding the build checks need: who consumes a `lui`, and where branches land.

Positions are file offsets. `base` is the file's load address.
"""
import struct

LOADS = set(range(0x20, 0x27))
STORES = {0x28, 0x29, 0x2A, 0x2B, 0x2E}
CALLER_SAVED = {1, 2, 3, *range(4, 16), 24, 25, 31}
ADDIU, ORI = 0x09, 0x0D


def word(data, at):
    return struct.unpack_from("<I", data, at)[0]


def fields(w):
    return w >> 26, w >> 21 & 31, w >> 16 & 31, w >> 11 & 31, w & 0xFFFF


def signed(imm):
    return imm - 0x10000 if imm & 0x8000 else imm


def is_lui(w):
    return w >> 26 == 0x0F and w >> 21 & 31 == 0


def pair_value(data, high, low):
    """The address a lui / addiu (or ori) pair builds, or None when the two are not such a pair."""
    a, b = word(data, high), word(data, low)
    op, rs, _, _, imm = fields(b)
    if not is_lui(a) or op not in (ADDIU, ORI) or rs != a >> 16 & 31:
        return None
    return (((a & 0xFFFF) << 16) + (imm if op == ORI else signed(imm))) & 0xFFFFFFFF


def _written(w):
    """The register an instruction sets, or None."""
    op, rs, rt, rd, _ = fields(w)
    if op == 0:
        funct = w & 63
        return None if funct in (8, 12, 13, 17, 19, 24, 25, 26, 27) else rd
    if op in LOADS or 8 <= op <= 15:
        return rt
    if op in (0x10, 0x12) and rs in (0, 2):  # mfc0, mfc2, cfc2
        return rt
    return None


def _flow(data, at, base):
    """(successor offsets, is a call) of a control transfer at `at`, or None for any other instruction."""
    w = word(data, at)
    op, rs, rt, _, imm = fields(w)
    if op in (4, 5, 6, 7, 1):
        target = at + 4 + 4 * signed(imm)
        if op == 4 and rs == rt:  # b
            return [target], False
        return [target, at + 8], op == 1 and rt >= 16
    if op in (2, 3):
        target = (((base + at + 4) & 0xF0000000) | (w & 0x3FFFFFF) << 2) - base
        return ([at + 8], True) if op == 3 else ([target], False)
    if op == 0 and w & 63 == 8:
        return [], False
    if op == 0 and w & 63 == 9:
        return [at + 8], True
    return None


def consumers(data, lui, base, limit=4000):
    """{(offset, address)} of every instruction reached from the lui that builds an address out of it.

    The walk follows both sides of each branch, stops where the register is set again, and follows the value through
    an `addu` (a table index)."""
    start = word(data, lui)
    high = (start & 0xFFFF) << 16
    found, seen = set(), set()
    held = frozenset([start >> 16 & 31])
    before = _flow(data, lui - 4, base) if lui >= 4 else None
    if before:  # a lui in a delay slot goes on where that jump goes
        successors, call = before
        work = [(s, held - CALLER_SAVED if call else held) for s in successors]
    else:
        work = [(lui + 4, held)]

    def step(at, regs):
        w = word(data, at)
        op, rs, rt, rd, imm = fields(w)
        if rs in regs and (op in (ADDIU, ORI) or op in LOADS or op in STORES or op in (0x32, 0x3A)):
            found.add((at, (high + (imm if op == ORI else signed(imm))) & 0xFFFFFFFF))
        carried = op == 0 and w & 63 in (0x20, 0x21) and (rs in regs or rt in regs)
        target = _written(w)
        if carried and target:
            return regs | {target}
        return regs - {target} if target in regs else regs

    while work and len(seen) < limit:
        at, regs = work.pop()
        if not regs or not 0 <= at <= len(data) - 4 or (at, regs) in seen:
            continue
        seen.add((at, regs))
        flow = _flow(data, at, base)
        if flow is None:
            work.append((at + 4, step(at, regs)))
            continue
        successors, call = flow
        after = step(at + 4, regs) if at + 8 <= len(data) else regs
        if call:
            after = after - CALLER_SAVED
        work.extend((s, after) for s in successors)
    return found


def reaching(data, low, base, window=0x400):
    """Offsets of every nearby lui whose value the instruction at `low` can see. Two equal luis around a branch look
    alike, so the recorded partner of an addiu is not necessarily the one that feeds it."""
    register = word(data, low) >> 21 & 31
    return [at for at in range(max(0, low - window), min(len(data) - 3, low + window), 4)
            if is_lui(word(data, at)) and word(data, at) >> 16 & 31 == register
            and any(o == low for o, _ in consumers(data, at, base))]


def jumps_into(data, base, start, end):
    """Offsets of branches, jumps and pointer words that land inside (start, end), past the first instruction.
    `start` and `end` are addresses."""
    found = []
    for at in range(0, len(data) - 3, 4):
        w = word(data, at)
        op, _, _, _, imm = fields(w)
        if op in (1, 4, 5, 6, 7):
            target = base + at + 4 + 4 * signed(imm)
        elif op in (2, 3):
            target = ((base + at + 4) & 0xF0000000) | (w & 0x3FFFFFF) << 2
        else:
            target = w
        if start < target < end and not start <= base + at < end:
            found.append(at)
    return found
