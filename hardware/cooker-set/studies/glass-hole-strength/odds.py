"""Chances of breaking, the home proof test, heat. Uses sweep.json. ~20 s."""
import json, sys, numpy as np, scipy.sparse.linalg as spl
sys.dont_write_bytecode = True
from plate import *
from strength import CLASSES, rate_gain, pfail
R = {(r["sec"][0], r["name"]): r for r in json.load(open("sweep.json"))}
K = list(CLASSES)[:3]
def corners(s, cls, times=1):                                   # worst: low strength, little gain; best: high strength, much gain
    (a, m), (b, n) = CLASSES[cls]; return pfail(s * times ** (1 / 30), a * rate_gain(1.5, 51.7), m), pfail(s * times ** (1 / 51.7), b * rate_gain(1.5, 30), n)
pc = lambda p: "100 %" if p > .995 else f"{100 * p:.0f} %" if p > .0995 else f"{100 * p:.1f} %" if p > .00095 else "<0.1 %"
print(f"strength gain of a 1.5 ms rise over the 2 MPa/s test: x {rate_gain(1.5, 51.7):.2f} (n 51.7, dry) to {rate_gain(1.5, 30):.2f} (n 30, wet)\n")
print("Chance that the hole's edge breaks, worst to best corner of the strength figures, one drop\n" + " " * 62 + "MPa  " + " | ".join(k.split(",")[0][:24].center(24) for k in K))
ev = [("A", "as drawn, vessel stiff"), ("A", "bare vessel 0.5 kg, 1.3 kg loose sand (its real make-up)"), ("B", "1.8 kg from 25 mm, base 100"), ("B", "1.8 kg from 50 mm, base 100"), ("B", "1.0 kg from 50 mm, base 120"), ("B", "1.0 kg from 150 mm, base 120"), ("B", "2.5 kg from 25 mm, base 160"), ("B", "2.5 kg from 50 mm, base 160"), ("C", "1.0 kg from 150, tilted 10 deg, edge lands 12 from the middle"), ("C", "1.8 kg from 150, tilted 10 deg, edge lands 12 from the middle"), ("C", "1.8 kg from 150, tilted 10 deg, edge lands 50 from the middle"), ("D", "thickness 5.0"), ("D", "thickness 6.0")]
for k in ev:
    s = R[k]["rim"]; print(f"{k[1]:60s} {s:5.0f}  " + " | ".join(f"{pc(corners(s, c)[0]):>10s} to {pc(corners(s, c)[1]):<10s}" for c in K))
s = R[ev[0]]["rim"]; print(f"{'the standard: ten such drops':60s} {s:5.0f}  " + " | ".join(f"{pc(corners(s, c, 10)[0]):>10s} to {pc(corners(s, c, 10)[1]):<10s}" for c in K))
p0 = R[("A", "no hole: the glass as it is")]["away"]; (a, m), (b, n) = CLASSES["smooth face away from the hole"]; print(f"{'the same glass without a hole, away from any edge':60s} {p0:5.0f}  {pc(pfail(p0, a * rate_gain(1.5, 51.7), m))} to {pc(pfail(p0, b * rate_gain(1.5, 30), n))}")
print("\nHeight from which one flat 1.8 kg drop breaks half / one in a hundred (stress goes with the root of the height):")
for c in K:
    for w, (S, mm), g in (("worst", CLASSES[c][0], rate_gain(1.5, 51.7)), ("best", CLASSES[c][1], rate_gain(1.5, 30))): print(f"  {c:46s} {w:5s} {150 * (S * g * np.log(2) ** (1 / mm) / s) ** 2:5.0f} mm / {150 * (S * g * .01005 ** (1 / mm) / s) ** 2:4.0f} mm")
# proof test: glass face up on a ring, load through a smaller ring
def bench(Rs, Rl, t=4.0, d=18.0, kn=None):
    p = Plate(ring_mesh(d / 2, LX, LY, 96, 26, 14, Rs, 0.35), t); r = np.hypot(*p.xy.T); sup = 3 * np.nonzero(np.isclose(r, Rs))[0]
    F = np.asarray(p.points([(Rl * np.cos(q), Rl * np.sin(q)) for q in (np.arange(96) + .5) * 2 * np.pi / 96]).sum(1)).ravel() / 96 * 1000; free = np.setdiff1d(np.arange(p.nd), sup); U = np.zeros(p.nd); U[free] = spl.spsolve(p.K[free][:, free], F[free])
    return principal(p.stress_op('edge') @ U)[0].max(), U[::3][:96].mean(), principal(p.stress_op('mid') @ U)[0][np.hypot(*p.C.mean(1).T) > Rl].max()
print("\nProof test at home: glass on a ring, load through a smaller ring, MPa and mm for 1 kN (102 kg)")
for Rs, Rl in ((75, 25), (75, 30), (80, 30), (84, 30), (50, 25)): b = bench(Rs, Rl); print(f"  support ring {2 * Rs}, load ring {2 * Rl}: hole {b[0]:.0f} MPa, sinks {b[1]:.2f} mm, elsewhere {b[2]:.0f}")
b = bench(80, 30); a_, b_, Rm = 30.0, 80.0, 140.0; pl = 3000 / (2 * np.pi * 16) * ((1 - NU) * (b_ * b_ - a_ * a_) / (2 * Rm ** 2) + (1 + NU) * np.log(b_ / a_)); q = bench(80, 30, d=1.0)
kth = principal(q and 0 or np.zeros((3, 1)))[0]; print(f"  textbook, no hole, inside the load ring (ASTM C1499 form): {pl:.1f} MPa; doubled by a small hole {2 * pl:.1f}; this model with a 3 mm hole {bench(80, 30, d=3.0)[0]:.1f}")
S1 = b[0]
for sp_ in (50, 60):
    kg = sp_ / S1 * 1000 / 9.81; print(f"\n  proof {sp_} MPa = {kg:.0f} kg on the 60 ring over the 160 ring, sinks {b[1] * sp_ / S1:.2f} mm; brought on in a minute, held 30 s")
    for c in K:
        o = []
        for (S, mm), n_ in zip(CLASSES[c], (30, 51.7)): o.append(pfail(sp_, S * (0.9 / 40) ** (1 / n_), mm))
        print(f"    breaks {pc(o[0])} to {pc(o[1])} of pieces: {c}")
    for n_ in (51.7, 30):
        e = sp_ * (40 / 4e-4) ** (1 / n_); print(f"    a piece that passed is good for one blow of {e:.0f} MPa (n {n_}): 1.8 kg flat from {150 * (e / s) ** 2:.0f} mm, 1 kg from {150 * (e / R[('B', '1.0 kg from 150 mm, base 120')]['rim']) ** 2:.0f} mm")
    for c in K[1:]:
        (S, mm), g = CLASSES[c][0], rate_gain(1.5, 51.7); S1h = 1.8e0
        for hh in (50, 150):
            x = s * (hh / 150) ** .5; pp = 1 - np.exp(-max((x / (S * g)) ** mm - (sp_ / (S * (0.9 / 40) ** (1 / 30))) ** mm, 0)); print(f"    then 1.8 kg flat from {hh}: worst corner breaks {pc(pp)} of the pieces that passed, {pc(pfail(x, S * g, mm))} of untested ones ({c.split(',')[0]})")
print("\nHeat: largest stress a glass-ceramic can see, E a dT / (1 - nu), water at 20 on glass at 300 (whole step at the surface; at the free rim of the hole it is E a dT, less)")
for n_, al in (("SCHOTT / EuroKera / NeoCeram N-0, 1e-7", 1e-7), ("twice that", 2e-7), ("NeoCeram N-11 (white), 13e-7", 13e-7), ("borosilicate, 33e-7 (not glass-ceramic)", 33e-7), ("window glass, 90e-7", 90e-7)): print(f"  {n_:44s} {E * al * 280 / (1 - NU):6.1f} MPa in the face, {E * al * 280:6.1f} at the hole's rim")
