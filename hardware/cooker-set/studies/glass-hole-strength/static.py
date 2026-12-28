"""Slow loads: heavy pots, a person leaning, and what hole size, thickness, seats and a ring under the hole change. ~1 min."""
import numpy as np, sys
sys.dont_write_bytecode = True
from drop import setup, rim
from plate import *
from strength import CLASSES, pfail
RR = lambda R, xc=0: (lambda x, y: np.hypot(x - xc, y) <= R)
def ring(g, R, xc=0.0): return np.asarray(g.points(rim(R, xc)).sum(1)).ravel() / 48
def loads(g):
    a = g.a or 9.0
    return {"15 kg, even over a 220 base": (147, g.pressure(RR(110))), "15 kg, even over a 120 base": (147, g.pressure(RR(60))),
            "15 kg on its rim, 220 across": (147, ring(g, 110)), "15 kg on its rim, 100 across": (147, ring(g, 50)),
            "15 kg on a base bulged down, ring 30 across round the hole": (147, ring(g, 15)),
            "15 kg tipped on one edge, 4 mm spot 3 off the hole's rim": (147, g.pressure(RR(2, a + 3), 12)), "15 kg on one spot 40 off the middle": (147, g.pressure(RR(2, 40), 12)),
            "person, 1000 N on a hand 80 across, over the hole": (1000, g.pressure(RR(40))), "person, 1000 N on a hand, 50 off the middle": (1000, g.pressure(RR(40, 50)))}
def run(g, names=None):
    L = loads(g); L = {k: v for k, v in L.items() if not names or k in names}; U = g.solve(np.array([v[0] * v[1] for v in L.values()]).T); e, f = g.peak(U)
    r = np.hypot(*g.xy.T); lead = (r > 30) & (r < 90); return {k: (0 if e is None else e[i], f[i], U[::3, i][lead].max() - 0) for i, k in enumerate(L)}, U
if __name__ == "__main__":
    g = setup(); g0 = setup(d=0); res, U = run(g); r0, _ = run(g0); gr = setup(kd=None); rr, Ur = run(gr)
    print("glass 279.4 x 274.3 x 4, hole 18, MPa. Deck as drawn (377 N/mm) / stiff deck. 'plain' is the same glass without a hole.")
    print(f"{'load':62s} hole rim  stiff deck  away  plain glass  sinks against seat at the coil's crossing lead")
    for k in res: print(f"{k:62s} {res[k][0]:7.1f} {rr[k][0]:9.1f} {res[k][1]:8.1f} {r0[k][1]:9.1f} {rr[k][2]:16.2f} mm")
    print("\nchance of breaking under hours of load (fatigue: strength x 0.70 for 3 h, n 30, wet), worst static case at the hole:")
    for who in ("15 kg on its rim, 100 across", "15 kg on a base bulged down, ring 30 across round the hole", "person, 1000 N on a hand 80 across, over the hole"):
        s = res[who][0]; print(f"  {who} ({s:.0f} MPa): " + "; ".join(f"{c}: {pfail(s, .7 * lo[0], lo[1]):.1e} to {pfail(s, .7 * hi[0], hi[1]):.1e}" for c, (lo, hi) in list(CLASSES.items())[:3]))
    print("\nwhat changes the stress at the hole, a kN on a 100 ring (drop-like) / person over the hole / 15 kg bulged base, MPa")
    keys = ["15 kg on its rim, 100 across", "person, 1000 N on a hand 80 across, over the hole", "15 kg on a base bulged down, ring 30 across round the hole", "15 kg tipped on one edge, 4 mm spot 3 off the hole's rim"]
    def line(n, g):
        r, _ = run(g, keys); print(f"  {n:44s} {r[keys[0]][0] / .147:7.1f} {r[keys[1]][0]:7.1f} {r[keys[2]][0]:7.1f} {r[keys[3]][0]:7.1f}")
    for d in (12, 14, 16, 18, 20, 25): line(f"hole {d}", setup(d=d))
    for t in (3.8, 4.3, 5, 6): line(f"thickness {t}", setup(t=t))
    for kd in (150, 377, 800, None): line(f"deck {kd} N/mm", setup(kd=kd))
    line("silicone soft 0.94", setup(ks=0.94)); line("silicone stiff 19", setup(ks=19.0))
    for kr in (50, 200, 1000):
        for R in (14.0, 25.0): b = setup(); line(f"ring under the glass at r {R:.0f}, {kr} N/mm", setup(extra=[(kr, ring(b, R))]))
    b = setup(); line("four more seats, r 125 at 45 deg, 500 each", setup(extra=[(500, b.pressure(lambda x, y, i=i: np.hypot(x - 125 * np.cos(np.pi / 4 + i * np.pi / 2), y - 125 * np.sin(np.pi / 4 + i * np.pi / 2)) < 6, 8)) for i in range(4)]))
