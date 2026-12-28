"""Extra cases for the edge question. Uses ../glass-hole-strength (read only): plate.py, drop.py, strength.py. Writes nothing there. ~3 min, 2 processes."""
import os, sys, numpy as np
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../glass-hole-strength"))
from multiprocessing import Pool
from plate import *
from drop import drop, setup
from strength import CLASSES, rate_gain, pfail
# polished: nothing published for a hole polished by hand. high = SCHOTT TIE-33 optical polish on flat Zerodur 293.8 (m 5.3); low = guess, about half, for flaws left over
CL = dict(list(CLASSES.items())[:3]); CL["polished after 600 (low end is a guess)"] = ((150, 5.3), (290, 5.3))
pc = lambda p: "100 %" if p > .995 else f"{100*p:.0f} %" if p > .0995 else f"{100*p:.1f} %" if p > .00095 else "<0.1 %"
def corners(s, c, n=1):
    (a, m), (b, k) = CL[c]; return pfail(s*n**(1/30), a*rate_gain(1.5, 51.7), m), pfail(s*n**(1/51.7), b*rate_gain(1.5, 30), k)
C = [(f"{t} mm, hole {d}", dict(t=t, d=d)) for t, d in ((4.0, 18.0), (4.0, 10.0), (4.0, 40.0), (4.0, 60.0), (4.0, 80.0), (5.0, 18.0), (6.0, 18.0))]
def one(c):
    g = setup(nth=64, n1=22, n2=14, r1=75.0 if c[1]["d"] > 45 else 60.0, **c[1])
    return drop(g, 1.8e-3, 150.0, 50.0, dt=2e-5)["rim"]
if __name__ == "__main__":
    with Pool(2) as p: R = p.map(one, C, chunksize=1)
    S = {c[0]: r for c, r in zip(C, R)}
    print("standard's vessel, 1.8 kg flat from 150 mm, contact ring 100 across: stress at the hole; chance to break, worst to best corner: one drop / ten drops")
    for k, s in S.items():
        print(f"{k:16s} {s:5.0f} MPa")
        for c in CL: a, b = corners(s, c), corners(s, c, 10); print(f"    {c:48s} {pc(a[0]):>7s} to {pc(a[1]):<7s} / {pc(b[0]):>7s} to {pc(b[1]):<7s}")
    ok = S["4.0 mm, hole 18.0"]; print("check against ../glass-hole-strength/sweep.txt (133):", "PASS" if abs(ok/133-1) < .02 else "FAIL", f"{ok:.1f}")
    print("\nflaw that breaks at a given edge stress, toughness 0.9 MPa m^0.5 (glass-ceramic, assumed): a = (K / (Y s))^2, Y 1.26 (half-round) to 1.99 (long shallow)")
    for s in (43, 58, 64, 79, 108, 131, 160, 294): print(f"  {s:4d} MPa: {1e6*(0.9/(1.99*s))**2:5.0f} to {1e6*(0.9/(1.26*s))**2:5.0f} um")
    print("\nbushing held hard in the hole, heated 230 K; pressure p from its extra growth, thin glass plate round it, solid-ish bushing (upper figure)")
    for n, al, E2, nu2 in (("titanium", 8.6e-6, 105e3, .34), ("steel 304", 17e-6, 193e3, .29), ("alumina", 7.5e-6, 370e3, .22), ("same glass", 0.0, 93e3, .25)):
        p = al*230/((1+NU)/E + (1-nu2)/E2); print(f"  {n:10s} grows {al*230*9*1000:4.1f} um on the radius; free gap 1 mm takes it; held hard {p:5.0f} MPa round the hole")
    print("\nremoval plan, mm on the radius; rule (TIE-33): take off 3 to 4 x the deepest crack left before; deepest crack = largest grain (TIE-33)")
    d0 = d = 15.9; prev = 0.40
    for n, grain, cut in (("water jet at 5/8 in, deepest flaw seen 0.4 (Veer)", .40, 0), ("plated diamond 120 to 140 grit (D126)", .126, .50), ("loose SiC 220 (about 68 um)", .068, .38), ("loose SiC 400 (about 23 um)", .023, .20), ("loose SiC 600 (about 12 um at most)", .012, .07), ("polish: cerium oxide or 3 um diamond", .003, .04)):
        d += 2*cut; print(f"  {n:52s} takes {cut:.2f}, {'' if not cut else f'{cut/prev:.1f} x the crack before,'} hole now {d:.2f}"); prev = grain
    print(f"  glass removed {np.pi/4*(d*d-d0*d0)*4*2.6e-3:.2f} g")
    print("\ntest pieces 120 square, support ring 100, load ring 40, 81 MPa a kN (../glass-hole-strength/coupons.txt): what the slow strength must be for the 133 MPa drop")
    for g in (rate_gain(1.5, 51.7), rate_gain(1.5, 30)):
        for q in (.5, .1, .01):
            s0 = 133/g/(-np.log(1-q))**.1; print(f"  rate gain {g:.2f}, one drop breaks {100*q:.0f} %: middle strength (63 %) {s0:.0f} MPa = {s0/81*1000/9.81:.0f} kg")
    print("chance that the lowest of five holds a slow stress, polished low end / high end:")
    for x in (70, 100): print(f"  {x} MPa = {x/81*1000/9.81:.0f} kg: " + ", ".join(f"{c.split(',')[0]} {100*np.exp(-5*(x/a)**m):.0f} to {100*np.exp(-5*(x/b)**k):.0f} %" for c, ((a, m), (b, k)) in CL.items()))
