"""Textbook checks of plate.py. ~1 min. Each has a planted fault that must fail."""
import numpy as np, sys, scipy.sparse.linalg as spl
sys.dont_write_bytecode = True
import plate as P
from plate import *
bad = 0
def chk(name, got, want, tol):
    global bad
    ok = abs(got / want - 1) <= tol; bad += not ok
    print(f"{'PASS' if ok else 'FAIL'} {name}: {got:.5g} against {want:.5g} ({100 * (got / want - 1):+.2f} %, {100 * tol:.1f} allowed)")
def fixsolve(p, fixed, F):
    free = np.setdiff1d(np.arange(p.nd), fixed); U = np.zeros((p.nd,)); U[free] = spl.spsolve(p.K[free][:, free], F[free]); return U
# 1 square plate, simply supported (Timoshenko, table 8 and art. 34)
for n in (20, 40, 80):
    p = Plate(grid_mesh(100, 100, n, n), 1.0, 70e3, 0.3); D = p.Db[0, 0]
    edge = np.nonzero(np.isclose(abs(p.xy).max(1), 50))[0]; F = np.zeros(p.nd); F[::3] = p.nodeA * 1e-3
    U = fixsolve(p, 3 * edge, F); w = U[::3].max()
    print(f"   mesh {n}: w {w:.5f}, thin plate {0.004062 * 1e-3 * 100**4 / D:.5f}")
chk("square plate, even load, sag", w, 0.004062 * 1e-3 * 100 ** 4 / D, 0.01)
s = p.stress_op('mid') @ U; chk("the same, stress in the middle", principal(s)[0].max(), 0.0479 * 1e-3 * 100 ** 2 * 6, 0.01)
free = np.setdiff1d(np.arange(p.nd), 3 * edge); M = sp.diags(p.m[free]).tocsc()
lam = spl.eigsh(p.K[free][:, free], 1, M=M, sigma=0)[0][0]
chk("the same, first natural frequency", np.sqrt(lam), 2 * np.pi ** 2 / 100 ** 2 * np.sqrt(D / (P.RHO * 1.0)), 0.01)
# 2 ring plate, free hole, simply supported outside, edge moment M0 all round: M_theta(a) = 2 M0 b^2 / (b^2 - a^2)
a, b, t = 9.0, 90.0, 4.0
for first, nth in ((1.4, 48), (0.7, 96), (0.35, 96), (0.18, 192)):
    p = Plate(disc_mesh(a, b, nth, 40, first), t); outer = np.arange(p.nn - nth, p.nn); F = np.zeros(p.nd); L = 2 * np.pi * b / nth
    r = p.xy[outer] / b; F[3 * outer + 1] = L * r[:, 0]; F[3 * outer + 2] = L * r[:, 1]
    U = fixsolve(p, 3 * outer, F); e = principal(p.stress_op('edge') @ U)[0].max(); print(f"   first ring {first}, {nth} round: factor {e / (6 / t ** 2):.4f}")
chk("hole bent all round, stress at its rim", e, 2 * b * b / (b * b - a * a) * 6 / t ** 2, 0.01)
# 3 hole in a wide plate bent one way, shear-flexible theory (Reissner 1945), worked out here from its field equations so as not to trust a remembered formula:
# all-round half gives exactly 1; for the cos 2th half w = A r^2 + B + C / r^2, twist potential H K2(q r) sin 2th, q^2 = 10 / t^2, and at the hole Mr = Mrth = Qr = 0.
def reissner(a, t, nu):
    import mpmath as mp
    mp.mp.dps = 40; D = mp.mpf(P.E) * t ** 3 / 12 / (1 - nu ** 2); S = mp.mpf(5) / 6 * P.E / 2 / (1 + nu) * t; q = mp.sqrt(10) / t
    lap = lambda f: (lambda r: mp.diff(f, r, 2) + mp.diff(f, r) / r - 4 * f(r) / r ** 2)
    def terms(f, H):                                            # returns Mr, Mth (cos), Mrth (sin), Qr (cos) at a
        g = lambda r: f(r) + D / S * lap(f)(r)
        br = lambda r: -mp.diff(g, r) + 2 * H(r) / r            # b = -grad(w + D/S lap w) + curl(H sin 2th)
        bt = lambda r: 2 * g(r) / r - mp.diff(H, r)
        dbr, dbt = mp.diff(br, a), mp.diff(bt, a)
        err = dbr; hoop = br(a) / a + 2 * bt(a) / a; tw = -2 * br(a) / a + dbt - bt(a) / a
        return D * (err + nu * hoop), D * (hoop + nu * err), D * (1 - nu) / 2 * tw, S * (br(a) + mp.diff(f, a))
    Z = lambda r: mp.mpf(0)
    A = terms(lambda r: r ** 2, Z); far = A[0]                   # w = r^2 cos 2th is pure twist bending: Mr = far cos 2th everywhere
    c = [terms(lambda r: mp.mpf(1), Z), terms(lambda r: (a / r) ** 2, Z), terms(Z, lambda r: mp.besselk(2, q * r) / mp.besselk(2, q * a))]
    x = mp.lu_solve(mp.matrix([[v[i] for v in c] for i in (0, 2, 3)]), mp.matrix([-A[i] for i in (0, 2, 3)]))
    hoop = (A[1] + sum(x[k] * c[k][1] for k in range(3))) / far  # over the far moment of the cos 2th half; at th = 90 deg cos 2th = -1
    return float(1 - 0.5 * hoop)
for a_, t_, tol in ((9.0, 4.0, 0.02), (6.0, 4.0, 0.02), (9.0, 0.2, 0.03)):
    p = Plate(disc_mesh(a_, 40 * a_ / 2, 96, 60, 0.05 * a_ if t_ > 1 else 0.004 * a_), t_); b_ = 20 * a_; outer = np.arange(p.nn - 96, p.nn); F = np.zeros(p.nd); L = 2 * np.pi * b_ / 96
    F[3 * outer + 1] = L * p.xy[outer][:, 0] / b_                       # Mx = 1 far away
    i = outer[0]; j = outer[24]; k_ = outer[48]
    U = fixsolve(p, [3 * i, 3 * j, 3 * k_], F); chk(f"hole {2 * a_:.0f} in {t_} plate bent one way", principal(p.stress_op('edge') @ U)[0].max() / (6 / t_ ** 2), reissner(a_, t_, P.NU), tol)
print(f"   thin limit {(5 + 3 * P.NU) / (3 + P.NU):.3f}, thick 3")
# 4 planted fault: with the hole's rim read at the first element's middle on a coarse mesh the check must notice
p = Plate(disc_mesh(9.0, 90.0, 48, 12, 4.0), 4.0); outer = np.arange(p.nn - 48, p.nn); F = np.zeros(p.nd); L = 2 * np.pi * 90 / 48; r = p.xy[outer] / 90; F[3 * outer + 1] = L * r[:, 0]; F[3 * outer + 2] = L * r[:, 1]
U = fixsolve(p, 3 * outer, F); m = principal(p.stress_op('mid') @ U)[0].max() / (2.0202 * 6 / 16)
print(f"{'PASS' if abs(m - 1) > 0.05 else 'FAIL'} a mesh too coarse is seen: {100 * (m - 1):+.0f} %"); bad += abs(m - 1) <= 0.05
print("RESULT:", "PASS" if not bad else f"{bad} FAIL"); sys.exit(bool(bad))
