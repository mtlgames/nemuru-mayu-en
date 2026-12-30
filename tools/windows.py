"""Route source rows to measured display limits. All offsets are original."""
import re
from pathlib import Path

BOXES = Path(__file__).resolve().parents[1]/"docs/boxes.tsv"
PACKED = {"center_0388B4", "center_054692", "evmenu06_001820"}
VARIABLE = re.compile(r"\{(hero|number|reg|item|element)(?::\w+)?\}")


# The longest name the name entry accepts, in pixels. It holds 10 two-byte cells (20 bytes); the 10-byte default
# "Cursed One" takes 5 of them at 8 px a letter, and 5 full-width characters of 12 px can follow it.
HERO_PIXELS = 10 * 8 + 5 * 12
HERO_CELLS = HERO_PIXELS / 8


def budgets():
    result = {}
    for line in BOXES.read_text(encoding="utf8").splitlines():
        if not line or line.startswith("#"):
            continue
        group, wrap, width, shot, note = line.split("\t")
        if group in result:
            raise ValueError(f"duplicate group {group}")
        # Width in ASCII cells except where the project checks mixed pixels.
        result[group] = (int(width)//8 if wrap == "px" else int(width), int(note.split()[0]))
    return result


def choice_columns(rows, data):
    """VM 3A column offsets are in full cells. A second column needn't start on row 0."""
    positions = {}
    for r in rows:
        if "command" in r and r["box"] == "choice":
            x = data[r["offset"]-5]
            positions.setdefault(r["command"], set()).add(x)
    return {cmd: max(xs) for cmd, xs in positions.items()}


def group(r, columns=None, data=None):
    key, box, p = r["id"], r["box"], r["offset"]
    if key in PACKED:
        return "packed"
    if key == "center_041D59":
        return "ending"
    if box == "choice" and "command" in r:
        split = columns[r["command"]]
        if split:
            return f"choice{split}" + ("R" if data[p-5] else "L")
        return "choice"
    if key.startswith("center_"):
        if 0x42991 <= p < 0x42F3E or 0x4E8C4 <= p < 0x4EAC5:
            return "side"
        if 0x44F38 <= p < 0x49A3B or p == 0x4EADF:  # the TRANSFORM help shows in the item description's box
            return "description"
        if 0x25F0E <= p < 0x25F8E:
            return "effect"
        if 0x536E4 <= p < 0x5387F:
            return "title"
        if p == 0x546D4:
            return "magic_caption"
        if p == 0x4D59D:
            return "plate"
    if key.startswith("evmenu06_") and 0x1C7E <= p < 0x222B:
        return "side"
    if box == "pause" and "{reset}" in r["jp"]:
        return "dialogue"
    if box == "save" and "{" not in r["jp"]:
        return "slot"
    if box == "category" and p < 0x6C4E0:  # item types: only ever put into a sentence, never into the grid
        return "name"
    if box == "name" and key.startswith("exe_") and p < 0x6C46C:
        return "prefix" if not 0x6C41C <= p <= 0x6C43C else "suffix"
    if box == "spirit":
        if p == 0x193C:
            return "suffix"
        if p >= 0x1960:
            return "ability"
    if box == "enemy" and key.startswith("battle_names_"):
        return "battle"
    if box == "choice":
        return "help"
    return box


def reserve(token, row):
    m = VARIABLE.fullmatch(token)
    if not m:
        return 0
    if m[1] == "reg":
        if token == "{reg:01}":
            return 2  # controller glyph
        if row["id"].startswith("center_02B"):
            return 19  # a floor: "Tower of Dreams 13F"
        return 15
    return {"hero": HERO_CELLS, "number": 10, "item": 15, "element": 3}[m[1]]
