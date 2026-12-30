"""English text in the opening movie: redraw the frames that carry text, each inside its own sectors.

The clean picture comes from the player's prorog.str (the same movie without text), the layer from gfx/. Only the
macroblocks under Japanese or English letters are encoded afresh; the rest keep their original symbols.
"""
import numpy as np

import fmv_text
import mdec
from extract import require

OPENING, CLEAN = 264, 265


def _tiles(area):
    """Macroblock numbers (column by column) that touch a True pixel."""
    return {x * mdec.ROWS + y for x in range(mdec.COLUMNS) for y in range(mdec.ROWS)
            if area[y*16:y*16+16, x*16:x*16+16].any()}


def _requantise(block, old, new):
    out, run = [block[0]], 0
    for skip, level in block[1:]:
        run += skip
        level = max(-511, min(511, round(level * old / new)))
        if level:
            out.append((run, level))
            run = 0
        else:
            run += 1
    return out


def fit(qscale, blocks, fresh, picture, room, what):
    """The smallest quantiser step, from the original's up, at which the frame fits its sectors."""
    for q in range(qscale, 64):
        out = list(blocks) if q == qscale else [_requantise(b, qscale, q) for b in blocks]
        for m in fresh:
            x, y = divmod(m, mdec.ROWS)
            out[m * mdec.BLOCKS:(m + 1) * mdec.BLOCKS] = mdec.macroblock(picture, x, y, q)
        stream, count = mdec.encode(q, out)
        if len(stream) <= room:
            return stream, count, q
    require(False, f"{what}: does not fit at any quantiser step")


def patch(disc):
    movie, clean = mdec.Movie(disc.get(OPENING)), mdec.Movie(disc.get(CLEAN))
    rows = fmv_text.table(fmv_text.FRAMES)
    layers = fmv_text.masks()
    steps = []
    for key, (first, last) in fmv_text.ranges().items():
        english = fmv_text.spread(layers[key], 4) > 0.02
        for row in (r for r in rows if r["id"] == key):
            n = int(row["frame"])
            require(first <= n <= last, f"movie frame {n} is outside text {key}")
            qscale, blocks = mdec.decode(movie.stream(n))
            plain = mdec.rgb(*mdec.decode(clean.stream(n)))
            # the two movies are identical apart from the text, its glow and the tint around it
            japanese = np.abs(mdec.rgb(qscale, blocks) - plain).max(2) > 4
            picture = fmv_text.compose(plain, layers[key], row)
            fresh = _tiles(japanese | english)
            stream, count, q = fit(qscale, blocks, fresh, picture, movie.room(n), f"movie frame {n}")
            for start, end in movie.replace(n, stream, count):
                disc.note(OPENING, start, end, f"movie frame {n}")
            steps.append(q - qscale)
    print(f"{len(steps)} movie frames redrawn, {sum(s > 0 for s in steps)} with a coarser step (at most {max(steps)})")
    disc.save()
