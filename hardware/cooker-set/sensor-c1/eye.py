#!/usr/bin/env python3
"""Peak field in the coil's eye over this box's shield, 28 A, with the coil study's solver as enclosure/stack_field.py sets it up. ~/.local/share/temper/cadenv/bin/python eye.py > eye.txt      about 15 s"""
import math, os, sys
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../enclosure"))
import numpy as np
from stack_field import CM, G, M, W, I, GAP, grid
RAD, top = 175, 93 - GAP


def mg(lo, hi, reg, hmax, growth, mandatory=()):
    reg, m = list(reg), list(mandatory)
    if lo < 0:
        reg += [((top - 1.5) / 1e3, top / 1e3, .12e-3), (top / 1e3, .1, 1e-3), (.0988, .1002, .2e-3), ((top - 60) / 1e3, (top - 1.5) / 1e3, 2e-3)]
        m += [(top - 1.5) / 1e3, top / 1e3, .1]
    else:
        reg += [((RAD - 3) / 1e3, (RAD + 1) / 1e3, .4e-3), (.150, .26, 1.5e-3), (0, .025, .5e-3)]; m += [RAD / 1e3]
    return grid(lo, hi, reg, hmax, growth, mandatory=m)


CM.make_grid = mg
AT = {"spring_bottom": (4, 81), "spring_top": (4, 96.5), "chip": (1, 109), "wave_spring": (20.35, 93.5), "rim_bead": (14.5, 104), "wires": (12, 78)}       # heights in the study's frame: box + 7
print("peak mT at C1's metal parts")
for pan in (0, 1):
    for f in (40e3, 60e3):
        p = None
        if pan:
            p = M.pan("cast_iron", radius_mm=110, mu=100.); p["f_grid"] = f
        m = CM.build(W, pan=p); m.add_conductor("sheet", 0, RAD / 1e3, (top - 1.5) / 1e3, top / 1e3, M.SIGMA["Al5052"]); m.solve(f)
        b = lambda r, z: float(np.hypot(*(abs(v) for v in m.B_at(np.array([r / 1e3]), np.array([z / 1e3]))))[0] * I * 1e3)
        print("pan" if pan else "no pan", int(f / 1e3), "kHz |", " ".join(f"{n}={b(*q):.2f}" for n, q in AT.items()))
