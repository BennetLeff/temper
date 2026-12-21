#!/usr/bin/env python3
"""Item 8: lead pitch against datasheet drawings, hardware-hole and top-edge clearance. usage: mech.py geo.json"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from shapely.geometry import Point, box

G = load(sys.argv[1]); F = {f["ref"]: f for f in G["fps"]}
def P(ref, num):
    return [(p["x"], p["y"]) for p in F[ref]["pads"] if p["num"] == num][0]
def d(ref, a, b):
    return math.dist(P(ref, a), P(ref, b))

print("== lead pitch: board vs drawing (mm)")
checks = [  # ref, pad a, pad b, drawing value, tolerance, source
    ("L1", "1", "2", 10.0, 0.5, "TDK B82726S22*3A020 (5/26) p.3, pins in a row"),
    ("L1", "1", "4", 19.5, 0.5, "TDK B82726S22*3A020 (5/26) p.3, ROW PITCH (25+/-0.5 is the base width)"),
    ("C5", "1", "3", 37.5, 0.4, "TDK B32676 e"), ("C5", "1", "2", 20.3, 0.4, "TDK B32676 P1"),
    ("PS1", "1", "2", 20.8, 0.5, "Mean Well MPM-20"), ("PS1", "3", "4", 8.0, 0.5, "MPM-20"),
    ("PS2", "1", "2", 30.0, 1.0, "Mean Well MPM-30"), ("PS2", "3", "4", 9.0, 1.0, "MPM-30"),
    ("BR1", "1", "2", 10.0, 0.2, "Diodes GBJ25 G"), ("BR1", "2", "3", 7.5, 0.2, "GBJ25 E"),
    ("Q2", "1", "2", 5.44, 0.1, "Infineon PG-TO247-3 e"), ("RV1", "1", "2", 7.5, 1.0, "TDK/LF TMOV20 e 6.5-8.5"),
    ("J1", "1", "2", 5.08, 0.1, "Phoenix 1711725 (10.16 wide, 2 poles)"),
]
bad = []
for ref, a, b, val, tol, src in checks:
    got = d(ref, a, b); ok = abs(got - val) <= tol
    print(f"{ref:4s} {a}-{b}: board {got:6.2f}  drawing {val:5.2f} +/-{tol}  {'ok' if ok else 'MISFIT'}  [{src}]")
    if not ok: bad.append((ref, a, b))
assert bad == [("L1", "1", "4")], bad          # the one known defect; anything else is a new failure
hole = [p["drill"] for p in F["L1"]["pads"]][0]
print(f"L1: rows differ by {d('L1','1','4') - 19.5:.1f} mm; {hole} mm holes take 2 mm pins with {(hole-2)/2:.2f} mm slack per side")

U = {(n, l): layer_union(G, n, l) for n in G["nets"] for l in range(4) if G["nets"][n]["poly"][l]}
SELV = {"selv_gnd", "v3v3", "pe", "v15_selv", "line_zc_raw"}
print("\n== proposed L1 pads 3/4 at y = 50.5: distance from 4 mm pad edge to other-net copper")
for num, x, own in (("3", 242.0, "n_filt"), ("4", 232.0, "l_filt")):
    near = sorted((Point(x, 50.5).distance(u) - 2.0, n, LAYERS[l]) for (n, l), u in U.items() if n and n != own and not u.is_empty)
    print(f"pad {num} ({own}): " + ", ".join(f"{g:.2f} mm {n} {l}" for g, n, l in near[:3]))
    if num == "3": assert near[0][0] >= 3.9
    else: assert near[0][1] == "n_filt" and near[0][0] < 0 and min(g for g, n, l in near if n != "n_filt") >= 3.9

print("\n== mounting holes: hole-centre distance to nearest non-SELV copper (washer radius 3.5 mm)")
for h in ("H1", "H2", "H3", "H4", "H5", "H6", "H7"):
    c = Point(F[h]["x"], F[h]["y"])
    for label, layers in (("outer", (0, 3)), ("inner", (1, 2))):
        best = min((c.distance(u), n, LAYERS[l]) for (n, l), u in U.items() if l in layers and n and n not in SELV and not u.is_empty)
        print(f"{h} {label}: {best[0]:5.2f} mm ({best[1]} {best[2]})", end=";  ")
    print()

print("\n== outer copper within 2 mm of the top edge (under any heatsink on the TO-247 tabs)")
ymin = {}
for (n, l), u in U.items():
    if l in (0, 3) and n and "gate" not in n:
        s = u.intersection(box(0, 0, 111, 2.0))
        if s.area > 0.05: ymin[n] = min(ymin.get(n, 9), round(s.bounds[1], 2))
print(ymin)
assert ymin and min(ymin.values()) < 0.8
print(f"TO-247 back face y = {min(p['y'] for p in F['Q2']['pads']) - 2.385:.2f}; GBJ back face y = {4.6 - 2.3:.2f} (step about 0.47 mm)")
