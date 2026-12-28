"""Test pieces: 120 x 120 x 4 with the same 18 hole, broken slowly on a 100 ring through a 40 ring. What load, what five of them prove. Also the free gap to the coil's crossing lead."""
import sys, numpy as np, scipy.sparse.linalg as spl
sys.dont_write_bytecode = True
from plate import *
from strength import CLASSES
for S, Rs, Rl in ((120, 50, 20), (150, 65, 20)):
    p = Plate(ring_mesh(9.0, S, S, 96, 26, 10, Rs, 0.35), 4.0); sup = 3 * np.nonzero(np.isclose(np.hypot(*p.xy.T), Rs))[0]
    F = np.asarray(p.points([(Rl * np.cos(q), Rl * np.sin(q)) for q in (np.arange(96) + .5) * 2 * np.pi / 96]).sum(1)).ravel() / 96 * 1000; free = np.setdiff1d(np.arange(p.nd), sup); U = np.zeros(p.nd); U[free] = spl.spsolve(p.K[free][:, free], F[free])
    s = principal(p.stress_op('edge') @ U)[0].max(); print(f"{S} square, support {2 * Rs}, load {2 * Rl}: {s:.0f} MPa a kN; 70 MPa = {70 / s * 1000:.0f} N = {70 / s * 1000 / 9.81:.0f} kg")
print("chance that the lowest of five holds 70 MPa, brought on in a minute:")
for c, v in list(CLASSES.items())[:3] + [("fine ground, middle figures", ((100, 10), (100, 10)))]:
    print(f"  {c:46s}" + " to ".join(f"{100 * np.exp(-5 * (70 / (S0 * (0.9 / 40) ** (1 / n))) ** m):5.1f} %" for (S0, m), n in zip(v, (30, 51.7))))
from static import *
g = setup(); r = np.hypot(*g.xy.T); le = (r > 30) & (r < 90)
gg = setup(kd=None); U = gg.solve(gg.pressure(RR(40)) * 1000)[:, 0]; w = U[::3][le].max(); print(f"a hand on the middle, glass against its seat above the coil's crossing lead: {w:.2f} mm a kN; the 0.5 free under the mica is used up at {0.5 / w * 1000:.0f} N")
from strength import pfail
print("a person's hand on the middle, 10 s, stress and chance at the hole, worst to best corner:")
k = principal(g.edge @ g.solve(g.pressure(RR(40)) * 1000)[:, 0])[0].max()
for N_ in (250, 500, 1000):
    s = k * N_ / 1000; print(f"  {N_} N: {s:.0f} MPa; " + "; ".join(f"{c.split(',')[0]} {100 * pfail(s, a * (.09) ** (1 / 30), m):.1f} to {100 * pfail(s, b * (.09) ** (1 / 51.7), n):.1f} %" for c, ((a, m), (b, n)) in list(CLASSES.items())[1:3]))
