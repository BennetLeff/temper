"""Netlist-to-pad agreement. argv: section.kicad_pcb kicad-netlist.xml atopile-default.net new.tsv
(KiCad python). Compares pin->net in the schematic XML with the board pads by name, the Atopile
netlist with the board pads by connectivity, and part numbers with the board values."""

import re
import sys
from collections import defaultdict
from pathlib import Path
from xml.etree import ElementTree as ET

import pcbnew as p

board = p.LoadBoard(sys.argv[1])
pads = defaultdict(set)  # (ref, pin) -> net names on that pin
for f in board.GetFootprints():
    for pad in f.Pads():
        if pad.GetNumber():
            pads[f.GetReference(), pad.GetNumber()].add(pad.GetNetname())
assert all(len(v) == 1 for v in pads.values()), "one pin number on two nets"
pcb = {k: next(iter(v)) for k, v in pads.items()}

doc = ET.parse(sys.argv[2])
offboard = {
    c.get("ref")
    for c in doc.findall("./components/comp")
    if any(q.get("name") == "exclude_from_board" for q in c.findall("property"))
}
assert offboard == {"K1", "K2"}, offboard  # the two panel contactors
xml = {}
for net in doc.findall("./nets/net"):
    for node in net.findall("node"):
        if node.get("ref") not in offboard:
            xml[node.get("ref"), node.get("pin")] = net.get("name")
missing = sorted(set(xml) - set(pcb))
assert not missing, ("schematic pins without pads", missing[:5])
wrong = sorted(k for k in xml if xml[k] != pcb[k])
assert not wrong, ("schematic/board net mismatch", wrong[:5])
# Test points, holes and fiducials exist on the board only.
boardonly = {
    f.GetReference() for f in board.GetFootprints() if f.GetAttributes() & p.FP_BOARD_ONLY
}
assert all(re.fullmatch(r"(TP|H|FID)\d+", r) for r in boardonly), boardonly
extra = sorted(k for k in set(pcb) - set(xml) if pcb[k] and k[0] not in boardonly)
assert not extra, ("board pads with a net but no schematic pin", extra[:5])

ato = Path(sys.argv[3]).read_text()
nets = re.split(r"\n\s*\(net\s", ato[ato.index("(nets") :])[1:]
groups = [
    frozenset(re.findall(r'\(node\s+\(ref\s+"?([^")\s]+)"?\)\s*\(pin\s+"?([^")\s]+)"?\)', n))
    for n in nets
]
groups = [frozenset(k for k in g if k[0] not in offboard) for g in groups]
groups = [g for g in groups if g]
pins = {k for g in groups for k in g}
assert pins <= set(pcb), ("Atopile pins without pads", sorted(pins - set(pcb))[:5])
by_net = defaultdict(set)
for k in pins:
    by_net[pcb[k]].add(k)
assert "" not in by_net, "Atopile-connected pin is netless on the board"
board_groups = {frozenset(v) for v in by_net.values()}
assert board_groups == set(groups), (
    "Atopile/board connectivity mismatch",
    [sorted(g)[:4] for g in set(groups) ^ board_groups][:5],
)

parts = dict(r.split("\t")[:2] for r in Path(sys.argv[4]).read_text().splitlines())
bad = [
    r
    for r, mpn in parts.items()
    if r not in offboard and board.FindFootprintByReference(r).GetValue() != mpn
]
assert not bad, ("board value differs from compiled part number", bad)
print(
    f"schematic XML: {len(xml)} pins match pads by net name; Atopile: {len(groups)} nets, "
    f"{len(pins)} pins match by connectivity; {len(parts)} part numbers match board values"
)
