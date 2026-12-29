"""Panel R2 against L1, both read afresh from their files. Run with KiCad's Python: verify.py L1.kicad_pcb R2.kicad_pcb [--break]
Checks: outline, holes and every old part where they were; every old track and via still there; old pads on their old nets but for GP5's new name; every new via still on the net
edit.py gave it; no scrap of a plane; the probe's circuit touches the old one only through the parts meant for it."""
import re, sys
from pathlib import Path
import pcbnew as p
L1, R2 = (p.LoadBoard(f) for f in sys.argv[1:3])
bad = []
check = lambda ok, text: print(("PASS " if ok else "FAIL ") + text) or ok or bad.append(text)
F1, F2 = ({f.GetReference(): f for f in b.GetFootprints()} for b in (L1, R2))
pads = lambda F: {(r, a.GetNumber()): a.GetNetname() for r, f in F.items() for a in f.Pads() if a.GetNumber()}
place = lambda f: (f.GetPosition().x, f.GetPosition().y, f.GetOrientationDegrees(), f.IsFlipped(), str(f.GetFPID().GetLibItemName()))
edge = lambda b: sorted((d.GetStart().x, d.GetStart().y, d.GetEnd().x, d.GetEnd().y, d.SHAPE_T_asString()) for d in b.GetDrawings() if d.GetLayer() == p.Edge_Cuts)
copper = lambda b: {(t.GetClass(), t.GetStart().x, t.GetStart().y, t.GetEnd().x, t.GetEnd().y, t.GetLayer(), t.GetNetname().replace("GP5_SPARE", "GP5_FOOD_SEL_N")) for t in b.GetTracks()}
check(edge(L1) == edge(R2), "outline and cut-outs as before")
moved = [r for r in F1 if r not in F2 or place(F1[r]) != place(F2[r])]
check(not moved, f"all {len(F1)} old parts and holes in their old places {moved or ''}")
check(not copper(L1) - copper(R2), f"every old track and via still there; {len(copper(R2) - copper(L1))} new pieces")
a, b = pads(F1), pads(F2)
if "--break" in sys.argv: b["U1", "11"] = "GP2_BTN_BACK"
other = {k: (a[k], b[k]) for k in a if a[k] != b[k] and (a[k], b[k]) != ("GP5_SPARE", "GP5_FOOD_SEL_N")}
check(not other, f"{len(a)} old pads on their old nets, GP5's renamed {other or ''}")
src = (Path(__file__).parent / "edit.py").read_text()
VIAS = eval(re.search(r"^VIAS = (.*?)\n# Print", src, re.M | re.S)[1], {"BIAS": "FOOD_BIAS", "FP": "FOOD_FORCE_P", "FN": "FOOD_FORCE_N"})
have = {(round(v.GetPosition().x / 1e6, 3), round(v.GetPosition().y / 1e6, 3)): (v.GetNetname(), v.GetIsFree()) for v in R2.GetTracks() if v.GetClass() == "PCB_VIA"}
wrong = [(n, x, y, have.get((x, y))) for n, x, y in VIAS if have.get((x, y)) != (n, True)]
check(not wrong, f"{len(VIAS)} new vias on the nets they were given, after saving and reading back {wrong or ''}")
for z in R2.Zones():
    if not z.GetIsRuleArea(): check(z.GetFilledPolysList(z.GetFirstLayer()).OutlineCount() == 1, f"{z.GetZoneName()} is one piece")
OLD = {n for n in a.values() if not n.startswith("unconnected")}
span = {}
for (r, n), net in b.items():
    if r not in F1: span.setdefault(r, set()).add(net)
cross = {r for r, s in span.items() if any(n.startswith("FOOD_") or n == "CS_FOOD_N" for n in s) and s & (OLD - {"GND"})}
check(cross == {"R40", "R42", "R43", "R44", "U12"}, f"the probe's circuit meets the old one only in {sorted(cross)}")
sys.exit(bool(bad))
