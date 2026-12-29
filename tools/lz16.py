"""The game's 16-bit LZ (docs/re/compression.md): groups of a flag word and up to 16 halfword tokens, bit 15 first.
Flag 1 is a literal halfword; 0 is a copy of 2..65 halfwords from 1..1024 halfwords back.
"""
import struct


def decompress(data, start, size):
    """(size bytes, number of compressed bytes read)"""
    out, pos = bytearray(), start
    while len(out) < size:
        flags, = struct.unpack_from("<H", data, pos)
        pos += 2
        for bit in range(15, -1, -1):
            token, = struct.unpack_from("<H", data, pos)
            pos += 2
            if flags >> bit & 1:
                out += struct.pack("<H", token)
            else:
                back = 0x800 - 2 * (token & 0x3FF)
                if back > len(out):
                    raise ValueError(f"copy from before the start at {pos - 2:#x}")
                for _ in range(2 * ((token >> 10) + 2)):
                    out.append(out[-back])
            if len(out) >= size:
                break
    if len(out) != size:
        raise ValueError(f"stream at {start:#x} gives {len(out)} bytes, not {size}")
    return bytes(out), pos - start


def compress(raw):
    """Fewest tokens: at each halfword the longest earlier match is known, and any shorter length of it is valid."""
    if len(raw) % 2:
        raise ValueError("odd length")
    words = struct.unpack(f"<{len(raw) // 2}H", raw)
    n = len(words)
    seen, match = {}, [(0, 0)] * n
    for i in range(n - 1):
        best, where = 0, 0
        for j in reversed(seen.get((words[i], words[i+1]), ())):
            if i - j > 1024:
                break
            length = 2
            while length < 65 and i + length < n and words[j+length] == words[i+length]:
                length += 1
            if length > best:
                best, where = length, j
                if length == 65:
                    break
        match[i] = best, where
        seen.setdefault((words[i], words[i+1]), []).append(i)
    cost, step = [0] * (n + 1), [1] * n
    for i in range(n - 1, -1, -1):
        cost[i] = cost[i+1] + 1
        for length in range(2, match[i][0] + 1):
            if cost[i+length] + 1 < cost[i]:
                cost[i], step[i] = cost[i+length] + 1, length
    tokens, i = [], 0
    while i < n:
        if step[i] == 1:
            tokens.append((1, words[i]))
        else:
            distance = i - match[i][1]
            tokens.append((0, (step[i] - 2) << 10 | (0x400 - distance)))
        i += step[i]
    out = bytearray()
    for at in range(0, len(tokens), 16):
        group = tokens[at:at+16]
        out += struct.pack("<H", sum(flag << (15 - k) for k, (flag, _) in enumerate(group)))
        out += b"".join(struct.pack("<H", token) for _, token in group)
    return bytes(out)
