"""KiCad's design-rule report, read honestly. rules.py NAME REPORT.json BOARD.kicad_pcb [--break]
Fails on any error, open net or difference from the schematic. KiCad writes down at most 199 warnings of one kind and does not say so: a kind that reaches 199 fails here, but for parts whose footprint library is not beside the board. Those are counted from the board itself and named: KiCad has not compared their pads with a library; lands/check.py compares them with the makers' drawings instead.
--break fills one kind up to 199: it must fail."""
import collections, json, re, sys
from pathlib import Path

CAP, LIB = 199, "lib_footprint_issues"


def without_library(board):
    """how many parts name a library that the board's own table does not lead to a folder for"""
    board = Path(board); table = (board.parent / "fp-lib-table"); table = table.read_text() if table.exists() else ""
    have = {n for n, uri in re.findall(r'\(name "?([^")]+)"?\)\s*\(type "[^"]*"\)\s*\(uri "([^"]+)"\)', table) if Path(uri.replace("${KIPRJMOD}", str(board.parent))).is_dir()}
    names = re.findall(r'^\t\(footprint "([^"]*)"', board.read_text(), re.M)
    return sum(":" in n and n.split(":")[0] not in have for n in names), len(names)


name, report, board = sys.argv[1:4]; d = json.load(open(report)); bad = []
kinds = collections.Counter(v["type"] for v in d["violations"] if v["severity"] == "warning")
if "--break" in sys.argv: kinds["silk_over_copper"] = CAP
errors = [v for v in d["violations"] if v["severity"] != "warning"]
for what, n in (("errors", len(errors)), ("open nets", len(d["unconnected_items"])), ("differences from the schematic", len(d["schematic_parity"]))):
    if n: bad.append(f"{n} {what}")
missing, parts = without_library(board)
for k, n in kinds.items():
    if n >= CAP and k != LIB: bad.append(f"{k} stops at KiCad's cap of {CAP}: the true number is not known")
if kinds[LIB] >= CAP: kinds[LIB] = missing
if bad: print(f"FAIL design rules {name}: " + "; ".join(bad)); sys.exit(1)
print(f"PASS design rules {name}: {sum(kinds.values())} warnings" + (": " + ", ".join(f"{n} {k}" for k, n in sorted(kinds.items(), key=lambda t: -t[1])) if kinds else "") + (f". Not covered: {missing} of {parts} footprints have no library beside the board" if missing else ""))
