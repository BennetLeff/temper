"""The drops. Two processes, ~10 min. Result in sweep.txt"""
import sys, numpy as np
sys.dont_write_bytecode = True
from multiprocessing import Pool
from drop import *
SAND = (1.3e-3, 4800.0, 2.0)                                    # guess: loose sand 70 high on 113 cm2, 30 MPa, well damped
C = []
def add(sec, name, g={}, **k): C.append((sec, name, g, k))
st = dict(m=1.8e-3, h=150.0, R=50.0)
S = "A. The standard's vessel, 1.8 kg flat from 150 mm on the middle"
add(S, "as drawn, vessel stiff", **st)
for kc in (3e3, 8e3, 1e5): add(S, f"vessel's base {kc:.0f} N/mm (20000 above)", kc=kc, **st)
add(S, "bare vessel 0.5 kg, 1.3 kg loose sand (its real make-up)", m=0.5e-3, h=150.0, R=50.0, fill=SAND)
add(S, "the same, sand twice as stiff", m=0.5e-3, h=150.0, R=50.0, fill=(1.3e-3, 9600.0, 3.0))
add(S, "stiff deck, as the old study", dict(kd=None), **st); add(S, "stiff deck, vessel stiff 100000", dict(kd=None), kc=1e5, **st)
add(S, "deck moves with 0.8 kg only", dict(md=0.8e-3), **st); add(S, "deck twice as stiff", dict(kd=754.0), **st)
add(S, "10 % of critical damping at 300 Hz", damp=2 * 0.1 / (2 * np.pi * 300), **st)
add(S, "no hole: the glass as it is", dict(d=0), **st)
S = "B. Other pans, solid (cast iron), flat"
for m, h, R in ((1.0, 150, 60), (1.0, 50, 60), (2.5, 150, 80), (2.5, 50, 80), (2.5, 25, 80), (5.0, 50, 100), (5.0, 25, 100), (1.8, 25, 50), (1.8, 50, 50), (1.8, 75, 50), (1.8, 100, 50)): add(S, f"{m} kg from {h} mm, base {2 * R}", m=m * 1e-3, h=float(h), R=float(R))
S = "C. On its edge: the pan's lowest edge meets the glass at the distance given from the middle, then it slaps flat"
for tilt in (2.0, 10.0, 25.0):
    for x in (12.0, 25.0, 50.0): add(S, f"1.8 kg from 150, tilted {tilt:.0f} deg, edge lands {x:.0f} from the middle", m=1.8e-3, h=150.0, R=60.0, xc=x + 60.0, tilt=tilt, kc=2e5)
add(S, "2.5 kg from 50, tilted 10 deg, edge lands 12 from the middle", m=2.5e-3, h=50.0, R=80.0, xc=92.0, tilt=10.0, kc=2e5)
add(S, "1.0 kg from 150, tilted 10 deg, edge lands 12 from the middle", m=1.0e-3, h=150.0, R=60.0, xc=72.0, tilt=10.0, kc=2e5)
S = "D. Changes, against the first line of A"
for d in (12, 14, 16, 20, 25): add(S, f"hole {d}", dict(d=d), **st)
for t in (3.8, 4.3, 5.0, 6.0): add(S, f"thickness {t}", dict(t=t), **st)
add(S, "softer seat: silicone 5 mm foam, 0.1 N/mm3", dict(ks=0.1), **st); add(S, "softer seat still, 0.03", dict(ks=0.03), **st)
S = "E. The same changes for an edge landing 12 from the middle, 1.8 kg, 150, 10 deg"
for g in (dict(), dict(d=12), dict(d=14), dict(d=25), dict(t=5.0), dict(t=6.0), dict(ks=0.1)): add(S, str(g) or "as drawn", g, m=1.8e-3, h=150.0, R=60.0, xc=72.0, tilt=10.0, kc=2e5)
def one(c):
    g = setup(nth=64, n1=22, n2=14, **c[2]) if c[2].get("d", 18) else setup(**c[2]); r = drop(g, dt=2e-5, **c[3]); return {k: float(r[k]) for k in ("rim", "away", "F", "sink", "t")}
if __name__ == "__main__":
    with Pool(2) as p: R = p.map(one, C, chunksize=1)
    sec = None; import json; json.dump([dict(sec=c[0], name=c[1], **r) for c, r in zip(C, R)], open("sweep.json", "w"), indent=0)
    for c, r in zip(C, R):
        if c[0] != sec: sec = c[0]; print(f"\n{sec}\n{'':66s} hole rim MPa  away  force N  glass against deck mm  at ms")
        print(f"{c[1]:66s} {r['rim']:9.0f} {r['away']:9.0f} {r['F']:8.0f} {r['sink']:12.2f} {r['t']:12.1f}")
