#!/usr/bin/env python3
"""Does the bench heatsink still fit if JLCPCB solders BR1? Uses bench-sink-r1's own positions and tolerances.

A soldered BR1 cannot follow its screw, so its lead play becomes a position error and it can be the part that
sticks out furthest. The floating sink then stops on BR1 and every transistor needs a shim. Run: python3 -I factory_br1.py
"""
import contextlib, io, os, sys
sys.dont_write_bytecode = True
here = os.path.dirname(os.path.abspath(__file__))
S = os.path.join(here, "../../../zapote/power-stage-120v/validation-results/11-candidates/bench-sink-r1/scripts")
sys.path.insert(0, S)
import bench_mech as M, bench_params as P, bench_thermal as BT, bench_tolerance as T

with contextlib.redirect_stdout(io.StringIO()):
    face = M.sink_face_range()                      # sink face y: most-proud, nominal, least-proud transistor row
    windows = T.pad_windows(BT.clamp(P.PAD_CHOICE))
reach = max(w["shim_to"] for w in windows.values())
play = (P.BR1_DRILL_FIN[1] - P.GBJ["lead_t"][0]) / 2    # lead play, forward or backward
error = play + P.HOLE_POS_TOL + (P.GBJ["L"][1] - P.GBJ["L"][0]) / 2     # plus hole position and body thickness
stack = P.GREASE_BLT + P.PADS[P.PAD_CHOICE]["t"]
br1_face = (P.Y_BR1_BACK - error - stack, P.Y_BR1_BACK + error - stack)   # sink face position that just touches BR1
step = 0.05
n = int(round((face[2] - face[0]) / step))
worst_fet = worst_br1 = 0.0
first = 0                                           # layouts where BR1, not a transistor, stops the sink
for i in range(n + 1):
    for j in range(i, n + 1):                       # most-proud and least-proud transistor
        near, far = face[0] + i * step, face[0] + j * step
        for b in br1_face:
            sink = min(near, b)
            first += b < near
            worst_fet = max(worst_fet, far - sink)
            worst_br1 = max(worst_br1, b - sink)
ok = worst_fet <= reach and worst_br1 <= P.SHIM_MAX_DESIGN and worst_fet <= P.SHIM_MAX_DESIGN
print(f"BR1 position error once soldered +/-{error:.3f} mm")
print(f"thickest transistor shim {worst_fet:.3f} mm (clamp pads cover {reach:.3f}, thermal model covers {P.SHIM_MAX_DESIGN})")
print(f"thickest BR1 shim {worst_br1:.3f} mm (thermal model covers {P.SHIM_MAX_DESIGN})")
print(f"BR1 can stop the sink first: {'yes' if first else 'no'}, so every transistor may need a shim")
print("fits" if ok else "NOT SHOWN TO FIT: past what the heatsink design covers. Keep BR1 owner-fitted.")
print("Not computed at all: a leaning BR1, and its screw hole lining up. shim_select.py also ignores a soldered BR1.")
