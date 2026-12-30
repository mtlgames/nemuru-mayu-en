"""A very small R3000 interpreter, enough to run the hook's leaf routines in a test. Branch delay slots are modelled;
a value read in the slot after its load raises, as the hardware would still hold the old one."""


class Machine:
    def __init__(self):
        self.memory, self.r, self.lo, self.calls = {}, [0] * 32, 0, {}

    def load(self, address, data):
        self.memory.update(enumerate(data, address))

    def read(self, address, size):
        return int.from_bytes(bytes(self.memory.get(address + i, 0) for i in range(size)), "little")

    def write(self, address, value, size):
        self.load(address, (value & (1 << 8 * size) - 1).to_bytes(size, "little"))

    def run(self, start, a0=0, sp=0x801FF000, limit=200_000):
        """Call the routine at `start`; returns v0."""
        r, stop = self.r, 0xDEAD0000
        r[4], r[29], r[31] = a0, sp, stop
        pc, then, loading = start, start + 4, 0
        for _ in range(limit):
            if pc == stop:
                return r[2]
            if pc in self.calls:  # a routine outside the code under test, e.g. a BIOS call
                r[2] = self.calls[pc](r[4])
                pc, then, loading = r[31], r[31] + 4, 0
                continue
            w = self.read(pc, 4)
            op, rs, rt, rd = w >> 26, w >> 21 & 31, w >> 16 & 31, w >> 11 & 31
            imm, shamt, funct = w & 0xFFFF, w >> 6 & 31, w & 63
            simm = imm - 0x10000 if imm & 0x8000 else imm
            a, b = r[rs], r[rt]
            signed = lambda v: v - (1 << 32) if v >> 31 else v
            used = ({rt} if op == 0 and funct in (0, 2, 3) else {rs, rt} if op in (0, 4, 5) or op >= 0x28
                    else set() if op in (2, 3, 15) else {rs})
            if loading and loading in used:
                raise AssertionError(f"{pc:#x}: reads ${loading} in its load delay slot")
            loading, target, to, value = 0, None, 0, 0
            if op == 0:
                to = rd
                if funct == 0:
                    value = b << shamt
                elif funct == 2:
                    value = b >> shamt
                elif funct == 3:
                    value = signed(b) >> shamt
                elif funct == 4:
                    value = b << (a & 31)
                elif funct == 6:
                    value = b >> (a & 31)
                elif funct == 8:
                    target, to = a, 0
                elif funct == 9:
                    target, value = a, pc + 8
                elif funct == 0x12:
                    value = self.lo
                elif funct == 0x19:
                    self.lo, to = a * b, 0
                elif funct in (0x20, 0x21):
                    value = a + b
                elif funct in (0x22, 0x23):
                    value = a - b
                elif funct == 0x24:
                    value = a & b
                elif funct == 0x25:
                    value = a | b
                elif funct == 0x26:
                    value = a ^ b
                elif funct == 0x2A:
                    value = signed(a) < signed(b)
                elif funct == 0x2B:
                    value = a < b
                else:
                    raise AssertionError(f"{pc:#x}: funct {funct:#x}")
            elif op in (2, 3):
                target = (pc + 4 & 0xF0000000) | (w & 0x3FFFFFF) << 2
                if op == 3:
                    to, value = 31, pc + 8
            elif op in (4, 5, 6, 7, 1):
                taken = {4: a == b, 5: a != b, 6: signed(a) <= 0, 7: signed(a) > 0,
                         1: (signed(a) < 0) == (rt & 1 == 0)}[op]
                target = pc + 4 + 4 * simm if taken else None
            elif op in (8, 9):
                to, value = rt, a + simm
            elif op == 10:
                to, value = rt, signed(a) < simm
            elif op == 11:
                to, value = rt, a < simm & 0xFFFFFFFF
            elif op == 12:
                to, value = rt, a & imm
            elif op == 13:
                to, value = rt, a | imm
            elif op == 14:
                to, value = rt, a ^ imm
            elif op == 15:
                to, value = rt, imm << 16
            elif op in (0x20, 0x21, 0x23, 0x24, 0x25):
                size = {0x20: 1, 0x21: 2, 0x23: 4, 0x24: 1, 0x25: 2}[op]
                value = self.read(a + simm & 0xFFFFFFFF, size)
                if op in (0x20, 0x21) and value >> (8 * size - 1):
                    value -= 1 << 8 * size
                to, loading = rt, rt
            elif op in (0x28, 0x29, 0x2B):
                self.write(a + simm & 0xFFFFFFFF, b, {0x28: 1, 0x29: 2, 0x2B: 4}[op])
            else:
                raise AssertionError(f"{pc:#x}: opcode {op:#x}")
            if to:
                r[to] = int(value) & 0xFFFFFFFF
            pc, then = then, target if target is not None else then + 4
        raise AssertionError("the routine did not return")
