"""What a hole's edge holds. Turns the published loads of rings pressed on glass with a hole (Sanders 2021, table 4, annealed soda-lime, t 8, load ring 51, support ring 127, 250 square, 2 MPa/s)
into edge stresses with this folder's plate model, sets them beside SCHOTT's own figures for ground Zerodur (TIE-33, table 1), and gives the classes the other scripts use."""
import numpy as np, sys, scipy.sparse.linalg as spl
sys.dont_write_bytecode = True
from plate import *
from math import gamma
def fit(mean, cov):                                             # Weibull characteristic strength and modulus from mean and scatter
    lo, hi = 2.0, 80.0
    for _ in range(60):
        m = (lo + hi) / 2; c = np.sqrt(gamma(1 + 2 / m) / gamma(1 + 1 / m) ** 2 - 1); lo, hi = (m, hi) if c > cov else (lo, m)
    return mean / gamma(1 + 1 / m), m
def sanders(d):
    p = Plate(ring_mesh(d / 2, 250, 250, 96, 22, 14, 63.5, 0.35), 8.0, 70e3, 0.23)
    r = np.hypot(*p.xy.T); sup = np.nonzero(np.isclose(r, 63.5))[0]; th = np.arange(96) * 2 * np.pi / 96 + 0.01
    F = np.asarray(p.points([(25.5 * np.cos(q), 25.5 * np.sin(q)) for q in th]).sum(1)).ravel() / 96 * 1000
    free = np.setdiff1d(np.arange(p.nd), 3 * sup); U = np.zeros(p.nd); U[free] = spl.spsolve(p.K[free][:, free], F[free]); return principal(p.stress_op('edge') @ U)[0].max()
# lab strength at 2 MPa/s on the hole's own edge: characteristic (63 %) and modulus. low: soda-lime as measured; high: x 1.33, what SCHOTT's equal finish (SiC 600) gains from float glass to Zerodur, 108.0 / 80.9
if __name__ == "__main__":
    s12, s24 = sanders(12.0), sanders(24.0)
    print(f"stress at the hole per kN: d 12 {s12:.1f}, d 24 {s24:.1f} MPa")
    for name, F, cov, s, ch in (("water jet, no chamfer, d 12 (series 13)", 2.87, .149, s12, 1.0), ("core drilled, 0.9 chamfer, d 12 (14)", 3.21, .099, s12, 0.95), ("water jet, d 24 (15)", 2.36, .072, s24, 1.0)):
        S0, m = fit(F * s * ch, cov); print(f"{name}: mean {F * s * ch:.0f} MPa, scatter {100 * cov:.0f} %, characteristic {S0:.0f}, m {m:.1f}; x 1.33 for glass-ceramic {1.33 * S0:.0f}")
    print("ground Zerodur, SCHOTT TIE-33, flat faces, 113 mm2, 2 MPa/s: D251 48.8 (m 11.1), D151 53.7 (22.7), D64 64.0 (12.5), D35 78.7 (15.7), SiC 600 108.0 (16.0), D15A 130.6 (10.6), optical polish 293.8 (5.3)")
# classes used everywhere: name: ((S0 low, m), (S0 high, m))
CLASSES = {"water jet as cut": ((50, 8), (67, 8)), "drilled or ground, D64 to D151, chamfered": ((54, 11), (72, 11)), "fine ground last, D15 or 600 grit, chamfered": ((80, 10), (120, 10)), "smooth face away from the hole": ((110, 8), (170, 6))}
def rate_gain(ms, n):                                           # strength gain of a pulse that rises in ms milliseconds against 2 MPa/s
    return (60 / (ms * 1e-3) / 2) ** (1 / (n + 1))
def pfail(sig, S0, m): return 1 - np.exp(-(np.asarray(sig) / S0) ** m)
