#!/usr/bin/env python3
"""What the cheap rig changes, on the project's own heat model of S1 (heat.py and sensor.py are unchanged copies).
OPENBLAS_NUM_THREADS=2 ~/.local/share/temper/cadenv/bin/python rig_heat.py > rig_heat.txt      (a few minutes)
Asked: (1) may a steel or aluminium plate stand in for the glass, (2) may a thin thermocouple stand in for the chips, (3) may the housing be left out."""
import math, os, sys, tempfile
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
TMP = tempfile.mkdtemp(); os.makedirs(TMP + "/out"); os.environ["HEAT_CUTS"] = TMP
import numpy as np, build123d as bd, heat, sensor as S
from heat import DES, Model, PANS, contact, K
NA = 24
def cuts(s):
    out = []
    for i in range(NA):
        a = math.radians(360 / NA * (i + .5) + .37); c, n = math.cos(a), math.sin(a)
        k = (bd.Plane(origin=(0, 0, 0), x_dir=(c, n, 0), z_dir=(n, -c, 0)) * bd.Pos(20, -10) * bd.Rectangle(40, 100)) & s; tri = []
        for q in ([] if k is None else k if isinstance(k, list) else [k]):
            for f in q.faces():
                v, t = f.tessellate(.01, .1); p = np.array([(x.X * c + x.Y * n, x.Z) for x in v])
                if len(t): tri.append(p[np.array(t)])
        out.append(np.concatenate(tri) if tri else np.zeros((0, 3, 2)))
    return out
heat.K["nisilver"] = (40., 3.3e6)
MATS = dict(cap_Ti2="ti", cement_Pt100="cement", cement_Pt1000="cement", chip_Pt100="chip", chip_Pt1000="chip", leads_Pt100="silver", leads_Pt1000="nickel", joints_Pt100="nisilver", joints_Pt1000="nisilver", film_under_leads="pi", mica_bar="mica", stem_PEEK="peek",
            ring_RTV106="rtv", bead_at_rim="rtv", bead_at_glass="rtv", blanket="wool", lip_strip="rtv", head_PEEK="peek", ring_shims="pa", shell_PA12="pa", key_PA12="pa", lid_PA12="pa", spring="spring", splices="rtv")
MOVES = ("cap", "cement", "chip", "leads", "joints", "film", "mica", "stem", "bead_at_rim")
q = S.parts(1.0); np.savez_compressed(f"{TMP}/out/cut_S.npz", **{f"{n}|{j}": c for n in MATS for j, c in enumerate(cuts(q[n]))})
base = dict(proud=0., rc=S.FLAT, F=2.2, Ra=.4, floor=-30., foil=True, lip=(14., 15.8, -.45, 0.), cut="S")
P = lambda names: [(n, MATS[n], "m" if n.startswith(MOVES) else "f") for n in names]
DES["S"] = dict(base, read="chip_Pt100", wires=(6, None, 4.0, -19.), parts=P(MATS))
CHIPS = ("chip_Pt100", "chip_Pt1000", "leads_Pt100", "leads_Pt1000", "joints_Pt100", "joints_Pt1000", "cement_Pt1000")
tc = [n for n in MATS if n not in CHIPS]                                         # the cement of the Pt100 stays: it is the bead's cement, and is what is read
DES["TC"] = dict(base, read="cement_Pt100", wires=(2, None, 4.0, -19.), parts=P(tc))
bare = [n for n in tc if n not in ("blanket", "lip_strip", "head_PEEK", "ring_shims", "shell_PA12", "key_PA12", "lid_PA12", "splices", "film_under_leads")]
DES["BARE"] = dict(DES["TC"], parts=P(bare))
ROOM = dict(T_up=25., T_low=25.); PN = list(PANS)
PLATE = dict(glass=(1.6, 2.4e6), stainless=(16., 4.0e6), aluminium=(150., 2.4e6), tile=(1.2, 2.0e6))
DES["WOOL"] = dict(DES["TC"], parts=P(bare + ["blanket"])); heat.K["wool2"] = (.07, .2e6); DES["WOOL"]["parts"] = [(n, "wool2" if n == "blanket" else m, v) for n, m, v in DES["WOOL"]["parts"]]      # ordinary ceramic wool in place of aerogel
WIRE = dict(WOOL=dict(wire_d=.127, wire_k=25.), S=dict(), TC=dict(wire_d=.127, wire_k=25.), BARE=dict(wire_d=.127, wire_k=25.))
def row(tag, d, plate, wire=None):
    m = Model(d, mat=dict(glass=PLATE[plate]), **(wire or WIRE[d])); lo = [250 - m.read(m.steady(contact(d, p, .002), **ROOM)) for p in PN]; t = [m.step(contact(d, p, .002, T=140.)) for p in PN]
    print(f"{tag:52s}" + "".join(f"{a:7.2f}/{b:4.2f}" for a, b in zip(lo, t)) + f"   {max(lo) - min(lo):.2f}", flush=True); return max(lo) - min(lo), max(t)
print("Block or pan at 250, room 25 all round, steady: reads low by, K / 63 % of a step 25 to 200, s   (pans: " + ", ".join(PN) + "), last: spread between pans, K")
r0 = row("S1 complete, glass", "S", "glass")
for p in ("stainless", "aluminium"): row(f"S1 complete, {p} plate", "S", p)
r1 = row("thermocouple 0.127 in place of chips, glass", "TC", "glass")
row("  the same, stainless plate", "TC", "stainless")
r2 = row("  no housing, no blanket: stem, spring, ring; glass", "BARE", "glass")
row("  no housing, but ceramic wool round the pin; aluminium", "WOOL", "aluminium"); r3 = row("  the same, stainless plate", "BARE", "stainless"); r4 = row("  the same, aluminium plate", "BARE", "aluminium")
row("  stainless, thermocouple of 0.255 (30 AWG)", "BARE", "stainless", dict(wire_d=.255, wire_k=25.)); row("  stainless, thermocouple of 0.080 (40 AWG)", "BARE", "stainless", dict(wire_d=.080, wire_k=25.))
print("\nFaults planted in the cheap rig (aluminium plate, wool round the pin): low by, K, clad / rough, spread")
m = Model("WOOL", mat=dict(glass=PLATE["aluminium"]), **WIRE["WOOL"]); lo = lambda pan, **k: 250 - m.read(m.steady(contact("WOOL", pan, k.pop("tilt", .002), **k), **ROOM))
for tag, k in (("good", {}), ("burnt oil 0.2 on the cap", dict(film=2e-4)), ("half the force", dict(F=1.1)), ("one degree left untrue", dict(tilt=.0175)), ("two degrees left untrue", dict(tilt=.035))):
    a, b = lo("clad", **k), lo("rough", **k); print(f"  {tag:28s}{a:6.2f} /{b:6.2f}   {b - a:.2f}")
print("  one pan clean, the next with 0.2 of burnt oil, clad: %.2f K apart" % (lo("clad", film=2e-4) - lo("clad")))
print("\nA pan that does not touch, cap level with nothing, 0.1 / 0.3 of air under it, clad: low by " + " / ".join("%.0f" % lo("clad", film=g * 1e-3, kf=.045) for g in (.1, .3)) + " K")
print("\nHow long until the plate has caught up, cold plate, pan arrives at 250 at once-like 25 K/s: low by after 10, 60, 300, 900 s")
for pl in ("glass", "stainless", "aluminium"):
    m = Model("BARE", mat=dict(glass=PLATE[pl]), **WIRE["BARE"]); print(f"  {pl:10s}" + "".join(f"{x:7.2f}" for x in m.ramp(contact("BARE", "clad", .002), rate=25., T_up=25., T_low=25., at=(10, 60, 300, 900))))
