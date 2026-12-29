"""English for lines that another route already has, with only names swapped.

    python -X utf8 tools/route_twins.py OUT.tsv [--files "map_0[2-7]*.json"] [--near N]

The four routes repeat scenes with the spirit, element, colour, floor and place names changed. For every untranslated line
this looks for a translated one whose Japanese is the same outside the known terms (glossary.md, docs/names.tsv,
tbl/speakers.tsv, FAMILIES below), swaps the English names, and runs every check. Apply OUT.tsv with
`batches.py fix OUT.tsv --since none`. Lines that would need another voice or pronoun are left for a translator.
--near N prints N untranslated lines that differ from a translated one in a short unknown part (candidates for FAMILIES).
"""
import argparse
import difflib
import re
from collections import defaultdict
from pathlib import Path

import batches

ROOT = Path(__file__).resolve().parents[1]
# terms that differ by route and are no glossary rows, one family per line: Japanese=English(/other forms)
FAMILIES = """
深き炎寺院=Deep Fire Temple 深き光寺院=Deep Light Temple 深き氷寺院=Deep Ice Temple 深き闇寺院=Deep Dark Temple
炎寺院=Fire Temple 光寺院=Light Temple 氷寺院=Ice Temple 闇寺院=Dark Temple
赤の迷宮=red labyrinth 白の迷宮=white labyrinth 青の迷宮=blue labyrinth 黒の迷宮=black labyrinth
赤い迷宮=red labyrinth 白い迷宮=white labyrinth 青い迷宮=blue labyrinth 黒い迷宮=black labyrinth
炎の大精霊=Great Spirit of fire 光の大精霊=Great Spirit of light 氷の大精霊=Great Spirit of ice 闇の大精霊=Great Spirit of darkness
"""
VOICES = {"イズィム", "シリコ", "ダクロ", "カソア"}
WOMEN = re.compile(r"\b(she|her|hers|herself)\b", re.I)
MEN = re.compile(r"\b(he|him|his|himself)\b", re.I)
NUMBER = re.compile(r"[０-９]+")
COLOR = re.compile(r"\{color:[0-9A-Fa-f]+\}")


def vocabulary():
    """{JP: [EN forms]}: names first, so a glossary ruling wins."""
    words = {}
    for line in (ROOT / "tbl/speakers.tsv").read_text(encoding="utf-8").splitlines():
        if line and not line.startswith("#"):
            jp, en = line.split("\t")[:2]
            words[jp] = [en]
    for jps, ens, _ in batches.glossary():
        for jp in jps:
            if jp:
                words[jp] = ens
    for item in FAMILIES.replace("\n", " ").split("  "):
        for jp, en in re.findall(r"(\S+?)=([^=]+?)(?= \S+=|$)", item.strip()):
            words[jp] = en.split("/")
    return words


def parse(jp, pattern):
    """(literal skeleton, terms): the skeleton marks each term, number and colour code with its kind."""
    skeleton, terms, at = [], [], 0
    for m in pattern.finditer(jp):
        skeleton.append(jp[at:m.start()])
        kind = "#" if NUMBER.fullmatch(m[0]) else "%" if COLOR.fullmatch(m[0]) else "@"
        skeleton.append(kind)
        terms.append((kind, m[0]))
        at = m.end()
    return "\0".join(skeleton + [jp[at:]]), terms


def ascii_number(text):
    return str(int(text.translate(str.maketrans("０１２３４５６７８９", "0123456789"))))


def swap(source, old, new, words):
    """The English of `source` with the terms of `old` replaced by those of `new`, or the reason it can't be done."""
    pairs = {}
    for (kind, a), (_, b) in zip(old, new):
        if pairs.setdefault((kind, a), b) != b:
            return None, "one term, two replacements"
    en, slots = source["en"], []
    for (kind, a), b in sorted(pairs.items(), key=lambda p: -len(p[0][1])):
        if a == b:
            continue
        if kind == "%":
            forms = [(a, b)]
        elif kind == "#":
            forms = [(ascii_number(a), ascii_number(b))]
        else:
            if (WOMEN.search(en) or MEN.search(en)) and (a in VOICES or a in PEOPLE or b in PEOPLE):
                return None, f"pronoun about {a} or {b}"
            left, right = words[a], words[b]
            forms = [(x, right[i] if len(right) == len(left) else right[0]) for i, x in enumerate(left)]
            forms = sorted(((x.strip(), y.strip()) for x, y in forms), key=lambda f: -len(f[0]))
        found = False
        for x, y in forms:
            edge = r"(?<![A-Za-z0-9])" if kind == "@" else r"(?<!\d)" if kind == "#" else ""
            stop = r"(?![A-Za-z0-9])" if kind == "@" else r"(?!\d)" if kind == "#" else ""
            hit = re.compile(edge + re.escape(x) + stop)
            if hit.search(en):
                found = True
                slots.append(y)
                en = hit.sub(f"\0{len(slots) - 1}\0", en)
        if not found and kind != "%":
            return None, f"{a} is not in the English"
    return re.sub("\0(\\d+)\0", lambda m: slots[int(m[1])], en), ""


LABELS = {}
PEOPLE = set()


def articles(old, new):
    """a/an corrected where the word after it changed."""
    def fix(m):
        vowel = re.match(r"[AEIOaeio]|[Uu](?!ni|se|su)", m[2]) is not None
        return ("An" if m[1][0] == "A" else "an") + " " + m[2] if vowel else m[1][0] + " " + m[2]
    return new if old == new else re.sub(r"\b([Aa]n?) ([A-Z][a-z]+)", fix, new)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("out")
    parser.add_argument("--files", default="map_0[2-7]*.json")
    parser.add_argument("--near", type=int, default=0)
    parser.add_argument("--leaders", help="file for the ids of one line per group still untranslated (batches.py split --ids)")
    parser.add_argument("--refresh", nargs="+", default=[], metavar="OUT.tsv",
                        help="earlier outputs: redo the lines still exactly as filled, after their sources were edited")
    args = parser.parse_args()
    filled = {}
    for path in args.refresh:
        filled |= dict(line.split("\t", 1) for line in Path(path).read_text(encoding="utf-8").splitlines())
    words, terms = vocabulary(), batches.glossary()
    for line in (ROOT / "tbl/speakers.tsv").read_text(encoding="utf-8").splitlines():
        PEOPLE.add(line.split("\t")[0])
    keys = sorted(words, key=len, reverse=True)
    pattern = re.compile("|".join([COLOR.pattern, *map(re.escape, keys), NUMBER.pattern]))
    known, todo = defaultdict(list), []
    for path, _, rows in batches.docs():
        for row in rows:
            speaker = re.match(r"(?:\{[^}]*\})*([^{：]{1,16})：", row["jp"])
            LABELS[row["id"]] = {speaker[1]} if speaker else set()
            if row["en"] and filled.get(row["id"]) == row["en"]:
                todo.append(row)
            elif row["en"]:
                known[parse(batches.body(row), pattern)[0]].append(row)
            elif path.match(args.files) and batches.needs_english(row):
                todo.append(row)
    out, why, left = [], defaultdict(int), []
    for row in todo:
        skeleton, new = parse(batches.body(row), pattern)
        reason = "no twin"
        for source in known.get(skeleton, []):
            old = parse(batches.body(source), pattern)[1]
            if {t for t in LABELS[source["id"]] if t in VOICES} != {t for t in LABELS[row["id"]] if t in VOICES}:
                reason = "another spirit speaks"
                continue
            en, reason = swap(source, old, new, words)
            if en is None:
                continue
            en = articles(source["en"], en)
            if bad := batches.problems(row, en, terms):
                reason = bad[0][:50]
                continue
            if en != row["en"]:
                out.append((row["id"], en, source["id"]))
            reason = ""
            break
        if reason:
            why[reason.split(":")[0]] += 1
            left.append(row)
    Path(args.out).write_text("".join(f"{a}\t{b}\n" for a, b, _ in out), encoding="utf-8", newline="\n")
    if args.leaders:  # translate one line of each group of twins first, then run this again
        first = {}
        for row in left:
            voice = tuple(sorted(t for t in LABELS[row["id"]] if t in VOICES))
            first.setdefault((parse(batches.body(row), pattern)[0], voice), row["id"])
        Path(args.leaders).write_text("".join(f"{i}\n" for i in first.values()), encoding="utf-8", newline="\n")
        print(f"{len(first)} leaders in {args.leaders}")
    size = sum(len(batches.TOKEN.sub("", r["jp"])) for r in left)
    print(f"{len(todo)} untranslated, {len(out)} filled from another route, {len(left)} left ({size} characters)")
    print(", ".join(f"{k} {v}" for k, v in sorted(why.items(), key=lambda p: -p[1])[:25]))
    if args.near:
        skeletons = list(known)
        for row in left[:: max(1, len(left) // args.near)]:
            mine = parse(batches.body(row), pattern)[0]
            close = difflib.get_close_matches(mine, [s for s in skeletons if abs(len(s) - len(mine)) < 12], 1, 0.75)
            if close:
                other = known[close[0]][0]
                print(f"\n{row['id']} {row['jp'][:200]}\n{other['id']} {other['jp'][:200]}")


if __name__ == "__main__":
    main()
