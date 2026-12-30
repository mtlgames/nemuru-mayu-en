"""Turn a script row's `en` (plain prose from a translator) into the string the game reads.

`en` holds the message body only. compose() puts back what surrounds it in the Japanese: colours, the speaker
name (tbl/speakers.tsv), the wait at the end. It wraps to the measured box (docs/boxes.tsv) and adds pages when
the English is longer. The batch check and the build both use it, so a line that passes is the line on the disc.

In `en`: `\\n` (backslash n) forces a line break, `{page}` waits for a button and clears the box.
"""
import json
import re
from functools import lru_cache
from pathlib import Path

import windows

ROOT = Path(__file__).resolve().parents[1]
MAP_ARCHIVE = ROOT / "work/disc/SUB003/DAT118.BIN"
COLUMNS = ROOT / "tbl/choice_columns.json"
SPEAKERS = ROOT / "tbl/speakers.tsv"

TOKEN = re.compile(r"\{[^{}\n]*\}|\[[0-9A-F]{2}\]")
SILENT = r"\{(?:reset|instant|flags|speed|voice|param32|param36|color|wait|sound|skip|set|nop|half|full)(?::\w+)?\}"
LEAD = re.compile(rf"(?:{SILENT}|[　 ])*")
HEADER = re.compile(r"([^{}：]{1,24})：((?:\{color:\w+\}|\{br\}|　)*)")
TAIL = re.compile(rf"(?:{SILENT}|\{{(?:press|clear|br)\}}|[　 ])*$")
PAGE = re.compile(r"((?:\{press\}|\{wait:\w+\})?\{clear\})")
SENTENCE = re.compile(r"(?<=[.!?])(?<!Mr\.)(?<!Ms\.)(?<!No\.)[\"')]*\s+")
WIDE = "○×△□★☆♪♥→←↑↓▲▼"  # 12 px glyphs of the original font, 1.5 ASCII cells
MICRO = {"category", "stat", "packed", "weapon"}  # 24 px cells: tiny two-row lettering drawn over unused kanji
MICRO_WIDTH, MICRO_ROWS = 6, 2
PACK = {"center_0388B4": 10, "center_054692": 9, "evmenu06_001820": 10, "center_04D5A2": 5}  # one word per 24 px cell
# Latin in the original already, and drawn as sprites cut or placed at its 12 px steps: these keep the original's text.
FULL_WIDTH = {
    "center_055E84", "center_055EC0", "center_055F50", "center_055F70",  # duel screen
    "center_04D5D0", "center_0529F5", "evmenu08_000A11", "center_0546D4", "center_02D8A0",  # Level, Magic, Miss!!
    # (Miss!! read a byte off looks like kanji: docs/notes/japanese-kept.tsv)
    "dungeon_0570D6", "dungeon_0570E7", "dungeon_0570F6",  # pause menu
    "battle_000010", "dungeon_055450", "dungeon_055500", "dungeon_055510", "dungeon_055520", "dungeon_055530",  # .. GET
}
# The labyrinth's notice line joins these onto an item or ability name: 26 bytes and 156 px for both. The value is the
# style; narrow letters where the longest name leaves no room for plain ones.
JOINED = {"dungeon_055448": "plain", "dungeon_055204": "narrow", "dungeon_0551FC": "narrow", "dungeon_0557FC": "narrow",
          "dungeon_0559E8": "narrow", "dungeon_0559F0": "narrow"}
SLOT_LIMIT = {"prefix": 10, "suffix": 6}  # one title part; asm/hook.asm lays the assembled save-summary line out
# Text in these stays on one page, so a line too long at 8 px is drawn 6 px wide: two letters share one 12 px glyph.
# Dialogue keeps the 8 px font and adds a page instead.
WIDE_ONLY = {"dialogue", "training", "ending", "prefix", "suffix", "punctuation", "hero"} | MICRO


@lru_cache
def speakers():
    rows = [line.split("\t") for line in SPEAKERS.read_text(encoding="utf-8").splitlines()
            if line and not line.startswith("#")]
    return {r[0]: r[1] for r in rows}


@lru_cache
def speaker_fixes():
    rows = [line.split("\t") for line in SPEAKERS.with_name("speaker_fixes.tsv").read_text(encoding="utf-8").splitlines()
            if line and not line.startswith("#")]
    return {r[0]: r[1] for r in rows}


def speaker(row, name):
    """The label printed for the Japanese speaker name, unless this one line names the wrong person."""
    return speaker_fixes().get(row.get("id"), speakers()[name])


@lru_cache
def columns():
    return {int(k): v for k, v in json.loads(COLUMNS.read_text(encoding="utf-8")).items()}


class _Offsets:
    """choice column byte per row offset, so routing needs no unpacked disc."""

    def __getitem__(self, at):
        return choice_x().get(at, 0)


@lru_cache
def choice_x():
    return {int(k): v for k, v in json.loads(COLUMNS.with_name("choice_x.json").read_text(encoding="utf-8")).items()}


def group(row):
    if row["id"] in PACK:
        return "packed"
    if row["box"] in ("data", "template"):
        return row["box"]
    return windows.group(row, columns(), _Offsets())


@lru_cache
def _budgets():
    return windows.budgets()


def limits(row):
    """(ASCII cells per line, rows on a page)"""
    g = group(row)
    if row["id"] in PACK:
        return MICRO_WIDTH, PACK[row["id"]]
    if g in MICRO:
        return MICRO_WIDTH, MICRO_ROWS
    if g in SLOT_LIMIT:
        return SLOT_LIMIT[g], 1
    return _budgets().get(g, (28, 4))


def narrow_limits(row):
    cells, rows = limits(row)
    return cells * 8 // 6, rows


def is_narrow(row, en=None):
    """True when the text fits its box only in the narrow font (never for text that pages)."""
    en = row["en"] if en is None else en
    if group(row) in WIDE_ONLY or not en or not _layout(row, en, limits(row))[2]:
        return False
    return not _layout(row, en, narrow_limits(row))[2]


def parts(row):
    """lead + name + mid + body + tail == jp (name includes its colon)"""
    jp = row["jp"]
    lead = LEAD.match(jp)[0]
    rest, name, mid = jp[len(lead):], "", ""
    m = HEADER.match(rest)
    if m and m[1] in speakers():
        name, mid = m[1], m[2]
        rest = rest[m.end():]
    tail = TAIL.search(rest)[0]
    return {"lead": lead, "name": name, "mid": mid, "body": rest[:len(rest) - len(tail)], "tail": tail}


def shown(jp):
    """The Japanese as translators and reviewers see it."""
    return jp.replace("{press}{clear}", "{page}").replace("{br}", " / ")


def width(text, row):
    cells = sum(windows.reserve(t, row) for t in TOKEN.findall(text))
    plain = TOKEN.sub("", text)
    return cells + len(plain) + 0.5 * sum(c in WIDE for c in plain)


# Two-word entries of game.bin's voice-cue table: the engine only finds them on one line (docs/re/text.md).
CUES = ("Demon Sword", "Linked One", "Sealing King")


def wrap(text, limit, row):
    out = []
    for hard in text.split("\\n"):
        line = ""
        for cue in CUES if row.get("box") == "dialogue" else ():
            hard = hard.replace(cue, cue.replace(" ", "\xa0"))
        for word in hard.split(" "):
            trial = f"{line} {word}" if line else word
            if line and width(trial, row) > limit:
                out.append(line)
                line = word
            else:
                line = trial
        out.append(line)
    return [line.replace("\xa0", " ") for line in out]


def lonely(line, row):
    """One word, or next to nothing: poor as the last line of a message."""
    return " " not in line or width(line, row) < 7


def balanced(text, limit, row):
    """wrap(), narrowed when it leaves one word alone on the last line, as long as the number of lines stays."""
    lines = wrap(text, limit, row)
    if len(lines) > 1 and lonely(lines[-1], row):
        for w in range(limit - 1, limit // 2, -1):
            trial = wrap(text, w, row)
            if len(trial) != len(lines):
                break
            if not lonely(trial[-1], row):
                return trial
    return lines


def cut(text, limit, rows, row):
    """A sentence longer than the page: (the lines of this page, the rest). At least three words go over to the next."""
    for w in range(limit, limit // 2, -1):
        lines = wrap(text, w, row)
        rest = " ".join(lines[rows:])
        if rest.count(" ") >= 2:
            return lines[:rows], rest
    lines = wrap(text, limit, row)
    return lines[:rows], " ".join(lines[rows:])


def paginate(text, limit, first, rows, row):
    """Pages of wrapped lines, broken after a sentence where that leaves no nearly empty page."""
    def size():
        return rows if pages else first

    pages, cur = [], ""
    if len(balanced(text, limit, row)) <= first:
        return [balanced(text, limit, row)]
    for n, para in enumerate(text.split("\\n")):
        glue = "\\n" if n else ""
        for sentence in re.split(SENTENCE, _keep_quotes(para)):
            sentence = sentence.replace("\0", " ")
            while sentence:
                trial = f"{cur}{glue or ' '}{sentence}" if cur else sentence
                got = wrap(trial, limit, row)
                if len(got) <= size():
                    cur, sentence = trial, ""
                elif cur and len(wrap(cur, limit, row)) >= 2:
                    pages.append(balanced(cur, limit, row))
                    cur = ""
                else:
                    page, sentence = cut(trial, limit, size(), row)
                    pages.append(page)
                    cur = ""
                glue = ""
    if cur:
        pages.append(balanced(cur, limit, row))
    return pages


def _keep_quotes(para):
    """Move a closing quote's following space so the split keeps the quote with its sentence."""
    return re.sub(r"([.!?][\"')]+) ", lambda m: m[1] + "\0", para)


def layout(row, en=None):
    """(pages of lines, [terminator of each page], problems) for the body of one row"""
    en = row["en"] if en is None else en
    return _layout(row, en, narrow_limits(row) if is_narrow(row, en) else limits(row))


def _layout(row, en, box):
    p, (limit, rows), bad = parts(row), box, []
    g, jp = group(row), row["jp"]
    first = rows - (1 if p["name"] and "{br}" in p["mid"] else 0)
    can_page = "{clear}" in jp or "{press}" in jp and g in ("dialogue", "help", "training", "save", "ending")
    jp_rows = max(len(x.split("{br}")) for x in PAGE.split(jp)[::2] if x or True)
    if not can_page and g in ("dialogue", "training", "help", "save", "ending"):
        rows = first = max(1, min(first, jp_rows - (rows - first)))
    elif g == "dialogue" and row["id"].startswith("map_") and not p["lead"] and not p["name"]:
        # text that may continue a box whose first line is a speaker name from an earlier command
        first = min(rows, max(3, len(PAGE.split(jp)[0].split("{br}"))))
    if "{page}" in en and "{clear}" not in jp and "{press}" not in jp:
        bad.append("{page} in a box that never waits for a button")
    chunks = PAGE.split(en.replace("{page}", "{press}{clear}"))
    pages, ends = [], []
    head = f"{speaker(row, p['name'])}:" if p["name"] else ""
    indent = f"{head} " if head and "{br}" not in p["mid"] else ""
    if head and width(head, row) > limit:
        bad.append(f"speaker name over {limit} cells: {head}")
    for i in range(0, len(chunks), 2):
        text = chunks[i].strip()
        stop = chunks[i + 1] if i + 1 < len(chunks) else ""
        if i == 0 and indent:
            text = indent + text
        got = paginate(text, limit, first if i == 0 else rows, rows, row)
        if len(got) > 1 and not can_page:
            bad.append(f"{sum(map(len, got))} rows, this box holds {first} of {limit} characters and has no pages")
        for page in got:
            pages.append(page)
            ends.append(stop or "{press}{clear}")
        ends[-1] = stop
    if indent and pages:
        pages[0][0] = pages[0][0][len(head):].lstrip()
    for page in pages:
        for line in page:
            if width(line, row) > limit:
                bad.append(f"{line!r} is {width(line, row):g} cells, limit {limit}")
    if len(pages) > 1 and can_page and len(pages[-1]) == 1 and width(pages[-1][0], row) < 7 and pages[-2][-1][-1:] not in tuple(".!?\"'"):
        bad.append(f"last page is only {pages[-1][0]!r}")
    return pages, ends, bad


def is_centred(row):
    """Picture frames and warnings: the Japanese pads every line with blanks, so the English is centred in the box."""
    p = parts(row)
    padded = p["mid"].replace("{br}", "") + p["body"] if p["name"] else row["jp"]
    lines = [TOKEN.sub("", x) for x in re.split(r"\{br\}|\{press\}|\{clear\}", padded)]
    return group(row) == "dialogue" and all(x.startswith("　　") for x in lines if x) and any("　　　　　" in x for x in lines)


def compose(row, en=None):
    """The full string to encode: Japanese envelope, English body."""
    p = parts(row)
    if row["box"] == "data" or not (p["name"] or (row["en"] if en is None else en)):
        return row["jp"]
    if not p["body"]:
        body, tail = "", p["tail"]
    else:
        pages, ends, _ = layout(row, en)
        if is_centred(row):
            limit = limits(row)[0]
            pages = [[" " * int((limit - width(line, row)) / 2) + line for line in page] for page in pages]
        body, tail = "".join("{br}".join(page) + stop for page, stop in zip(pages, ends)), p["tail"]
    head = f"{speaker(row, p['name'])}:" if p["name"] else ""
    if head and "{br}" not in p["mid"]:
        head += " "
    blank = re.compile("[　 ]+")
    return blank.sub("", p["lead"]) + head + p["mid"].replace("　", "") + body + blank.sub("", tail)


if __name__ == "__main__":
    import sys
    rows = {r["id"]: r for f in sorted((ROOT / "script").glob("*.json")) for r in json.loads(f.read_text(encoding="utf-8"))}
    for key in sys.argv[1:]:
        print(compose(rows[key]).replace("{br}", "\n").replace("{clear}", "{clear}\n----\n"))
