"""Choose the words the dialogue engine expands from two-byte codes (07, 0A and 0B, 255 words each).

Greedy by bytes saved: each round counts every candidate run of words in what is still spelled out, then takes the
best ones that do not overlap. A word costs two bytes where it is used and its letters plus three in the table.
"""
import re
from collections import Counter

CODES = (0x07, 0x0A, 0x0B)
SIZE = 255 * len(CODES)
UNIT = re.compile(r"[A-Za-z0-9']+|[^A-Za-z0-9']")
LONGEST = 28


def _candidates(piece):
    units = UNIT.findall(piece)
    starts = [0]
    for unit in units:
        starts.append(starts[-1] + len(unit))
    for i in range(len(units)):
        for j in range(i + 1, min(i + 9, len(units) + 1)):
            a, b = starts[i], starts[j]
            if b - a > LONGEST:
                break
            if b - a >= 3:
                yield piece[a:b]
        if units[i] == " ":
            continue
        # Stems and endings inside longer words.
        unit = units[i]
        for size in (3, 4, 5):
            for k in range(len(unit) - size + 1):
                if size != len(unit):
                    yield unit[k:k+size]


def build(pieces, rounds_of=12, reserve=0):
    """pieces: every plain run of the boxed text. Returns the chosen words, best first."""
    live = Counter(p for p in pieces if len(p) >= 3)
    chosen, size = [], SIZE - reserve
    while len(chosen) < size:
        count = Counter()
        for piece, n in live.items():
            for c in _candidates(piece):
                count[c] += n
        ranked = sorted(((n * (len(c) - 2) - (len(c) + 3), c) for c, n in count.items() if n > 1), reverse=True)
        picked = []
        for gain, word in ranked:
            if gain <= 0 or len(picked) >= min(rounds_of, size - len(chosen)):
                break
            if any(word in p or p in word for p in picked):
                continue
            picked.append(word)
        if not picked:
            break
        chosen += picked
        pattern = re.compile("|".join(map(re.escape, sorted(picked, key=len, reverse=True))))
        cut = Counter()
        for piece, n in live.items():
            for part in pattern.split(piece):
                if len(part) >= 3:
                    cut[part] += n
        live = cut
    return chosen


class Packer:
    """Replace chosen words with their codes, using the cheapest split of each piece."""

    def __init__(self, words):
        self.index = {w: i for i, w in enumerate(words)}

    def __call__(self, piece):
        n = len(piece)
        cost, step = [0] * (n + 1), [None] * (n + 1)
        for i in range(n - 1, -1, -1):
            cost[i] = cost[i+1] + len(piece[i].encode("cp932"))
            step[i] = (i + 1, None)
            for j in range(i + 3, min(n, i + LONGEST) + 1):
                word = self.index.get(piece[i:j])
                if word is not None and cost[j] + 2 < cost[i]:
                    cost[i], step[i] = cost[j] + 2, (j, word)
        out, i = bytearray(), 0
        while i < n:
            j, word = step[i]
            if word is None:
                out += piece[i:j].encode("cp932")
            else:
                out += bytes([CODES[word // 255], word % 255 + 1])
            i = j
        return bytes(out)
