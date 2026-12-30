#!/usr/bin/env python3
"""Plain envelopes, from the makers' drawings, of the parts for which KiCad has no model. Origin: the footprint's; y up. Run: make.py [FOLDER]"""
import os, re, sys
import build123d as bd
out = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__))


def box(x0, x1, y0, y1, z0, z1): return bd.Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * bd.Box(x1 - x0, y1 - y0, z1 - z0)
def leg(x, y, d, long): return bd.Pos(x, y, .5 - (long + .5) / 2) * bd.Cylinder(d / 2, long + .5)


PARTS = {
    "HF118F_1HS5": [box(-1.7, 26.8, -1.24, 8.86, 0, 12.5), *(leg(x, y, 1.0, 3.5) for x, y in ((0, 0), (0, 7.62), (18.9, 0), (23.94, 7.62)))],       # Hongfa HF118F, p. 239
    "XFCN_PTF-77-B": [box(-.95, 23.45, -4.7, 4.7, 0, 11.6), *(leg(x, 0, 1.0, 3.4) for x in (0, 22.5))],                                              # XFCN PTF-77-B, rev A2, lid on
    "AC05_P22.5": [bd.Pos(11.25, 0, 4.75) * bd.Rot(0, 90, 0) * bd.Cylinder(3.75, 17), *(leg(x, 0, .8, 3) + box(min(x, 11.25), max(x, 11.25), -.4, .4, 4.35, 5.15) + bd.Pos(x, 0, 2.6) * bd.Cylinder(.4, 5.1) for x in (0, 22.5))],   # Vishay AC05: 17 long, 7.5 thick; stood 1 mm off the board
    "JST_B2P3-VH_with_plug": [box(-1.95, 9.87, -4.8, 3.7, 0, 16.5), *(leg(x, 0, 1.14, 3.4) for x in (0, 7.92))],                                    # JST eVH, B2P3-VH with VHR-3N on
    **{f"Copper_Bar_{l}x{w}": [box(-l / 2, l / 2, -w / 2, w / 2, .1, 1.1)] for l, w in ((6, 3), (30, 3), (11, 4), (14, 4.5), (16, 5), (21, 5), (40, 5), (11, 6), (18, 6), (25, 6))},      # Milliohm HoT-1-w-l-I, 1 thick, on 0.1 of solder
}
for n, q in PARTS.items():
    f = os.path.join(out, n + ".step")
    s = q[0]
    for r in q[1:]: s = s + r
    bd.export_step(bd.Part(s.wrapped), f)
    t = open(f).read()
    open(f, "w").write(re.sub(r"'\d{4}-\d\d-\d\dT[\d:]{8}'", "'2000-01-01T00:00:00'", t))
    b = s.bounding_box(); print(n, [round(v, 2) for v in (*b.min, *b.max)])
