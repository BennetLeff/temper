"""Compare disposable position exports with each other and the pinned RFQ CPL."""

import csv
import json
import sys
from decimal import Decimal
from pathlib import Path


def table(path, key):
    with Path(path).open(newline="") as stream:
        rows = list(csv.DictReader(stream))
    by_ref = {row[key]: row for row in rows}
    assert len(rows) == len(by_ref) == 343
    return by_ref


def xy(row):
    return tuple(Decimal(row["Pos" + axis]) for axis in "XY")


moves = json.loads(Path(__file__).with_name("drills.json").read_text(), parse_float=Decimal)[
    "moves"
]
quote = table(sys.argv[1], "Designator")
before, after = (table(p, "Ref") for p in sys.argv[2:])
assert before.keys() == after.keys() == quote.keys()
assert {ref for ref in before if before[ref] != after[ref]} == set(moves)
offsets = set()
lines = ["ref\told_X\told_Y\ttrial_X\ttrial_Y\tKiCad_deg\tRFQ_deg"]
for ref in sorted(before):
    a, b, q = before[ref], after[ref], quote[ref]
    assert a["Side"] == q["Layer"].lower()
    center = tuple(Decimal(q["Mid " + axis].removesuffix("mm")) for axis in "XY")
    if any(abs(center[i] - xy(a)[i]) > Decimal("0.0005") for i in (0, 1)):
        offsets.add(ref)
    if ref not in moves:
        continue
    assert center == xy(a)
    assert a | {"PosX": b["PosX"], "PosY": b["PosY"]} == b
    x, y = xy(a)
    dx, dy = moves[ref]
    assert xy(b) == (x + dx, y - dy)
    lines.append("\t".join(map(str, [ref, *center, *xy(b), int(Decimal(b["Rot"])), q["Rotation"]])))
assert offsets == {"J1", "J2", "J3", "J4", "J7", "J9", "J10", "J12", "J13", "J14", "J15", "U4"}
Path("positions.tsv").write_text("\n".join(lines) + "\n")
print("343 positions compared, 3 changes, 12 existing origin offsets retained for review")
