"""Ideas to spare the hole: a ring held up from the jet plate, and a ceramic ring stuck under the hole. Static and dropped. ~3 min. Also how stiff the jet plate is.
Both are added to plate.Seated here. A stuck ring is a second plate, same nodes, joined by the bond's stiffness across its thickness; its shear is left out (that is on the safe side)."""
import numpy as np, sys, scipy.sparse as sp
sys.dont_write_bytecode = True
from multiprocessing import Pool
import plate as P
from drop import *
def sub(M, k): return M.tocsc()
class Ringed(P.Seated):
    def __init__(s, sup=None, dbl=None, **k):
        super().__init__(**k); nd, N = s.nd, s.N
        if sup:                                                 # (radius, N/mm) against the mean of the deck
            v = np.zeros(N); v[:nd] = np.asarray(s.points(rim(sup[0])).sum(1)).ravel() / 48
            seat = s.seat_area(lambda x, y: (abs(x) > P.SEAT) | (abs(y) > P.SEAT)); v[nd:] = -seat[s.sn] / s.As
            v = sp.csc_matrix(v).T; s.KK = (s.KK + sup[1] * (v @ v.T)).tocsc()
        if dbl:                                                 # (outer radius, thick, E, bond N/mm3, density)
            R2, t2, E2, kn, rho2 = dbl; r = np.hypot(*s.xy.T); q = int(round((r <= R2 + 0.6).sum() / s.nth)); mesh = (s.xy[:q * s.nth], s.el[:(q - 1) * s.nth], s.nth)
            b = P.Plate(mesh, t2, E2, 0.22, rho2); s.R2 = np.hypot(*b.xy.T).max(); i = 3 * np.arange(b.nn); kk = kn * b.nodeA; J = sp.csc_matrix((np.ones(b.nn), (i, i)), shape=(b.nd, N))
            T = sp.csc_matrix((kk, (i, i)), shape=(b.nd, N)); W = sp.coo_matrix((kk, (i, i)), shape=(N, N)); V = sp.coo_matrix((kk, (i, i)), shape=(b.nd, b.nd))
            s.KK = sp.bmat([[s.KK + W, -T.T], [-T, b.K + V]]).tocsc(); s.M = np.r_[s.M, b.m]; s.b = b; s.bop = b.stress_op('edge'); s.off = N
            s.N = s.KK.shape[0]
        r = np.hypot(*s.xy.T); s.lead = (r > 30) & (r < 90); s.farmask = np.hypot(*s.C.mean(1).T) > s.a + 6
def static(s):
    U = s.pad(np.asarray(s.points(rim(50.0)).sum(1)).ravel() / 48 * 1000); u = P.spl.splu(s.KK).solve(U)[:, 0]
    e = principal(s.edge @ u[:s.nd])[0].max(); m = principal(s.mid @ u[:s.nd])[0][s.farmask].max(); b = principal(s.bop @ u[s.off:])[0].max() if hasattr(s, 'bop') else 0; return e, m, b
CASES = [("as drawn", {})] + [(f"ring at r 21 held up with {k} N/mm from the deck's frame", dict(sup=(21.0, k))) for k in (50, 120, 300, 1000)]
AL = (370e3, 3.9e-9); GC = (93e3, 2.6e-9); ZR = (205e3, 6.0e-9)
for n, (E2, rh) in (("alumina", AL), ("glass-ceramic", GC)):
    for t2 in ((3, 5) if n == "alumina" else (4,)):
        for R2 in (22, 30):
            for kn, b in ((20.0, "0.5 silicone"), (1000.0, "thin hard cement")): CASES.append((f"{n} ring to r {R2}, {t2} thick, {b}", dict(dbl=(R2, t2, E2, kn, rh))))
def one(c):
    s = Ringed(nth=64, n1=22, n2=14, **c[1]); a = static(s); g = s
    A = drop(g, 1.8e-3, 150.0, 50.0, dt=2e-5); B = drop(g, 1.8e-3, 150.0, 60.0, xc=72.0, tilt=10.0, kc=2e5, dt=2e-5); return a, A["rim"], A["away"], B["rim"], A["sink"]
if __name__ == "__main__":
    D_ = 17e3 * 3.2 ** 3 / 12 / (1 - 0.14 ** 2); print(f"jet plate, G10 3.2 thick, held at its edges 285 apart, pushed in the middle: {D_ / 0.0116 / 285 ** 2:.0f} N/mm; four ribs 3.2 x 14 under it add {4 * 48 * 17e3 * 3.2 * 14 ** 3 / 12 / 285 ** 3:.0f}")
    # a ring stuck on with no stiffness must change nothing; one with the glass's own stiffness, hard bond, must take half
    a0 = static(Ringed()); a1 = static(Ringed(dbl=(22, 4, 1.0, 20.0, 1e-12))); print("PASS" if abs(a1[0] / a0[0] - 1) < 0.01 else "FAIL", f"a ring as soft as nothing changes nothing: {a1[0]:.1f} / {a0[0]:.1f}")
    a2 = static(Ringed(dbl=(60, 4, 93e3, 1e4, 1e-12))); print("PASS" if abs(a2[0] / a2[2] - 1) < 0.06 else "FAIL", f"a big equal ring, hard bond, shares evenly: {a2[0]:.1f} and {a2[2]:.1f}")
    with Pool(2) as p: R = p.map(one, CASES, chunksize=1)
    print(f"{'':66s} 1 kN on 100 ring: hole, away, ring | dropped flat 1.8 kg 150: hole, away | on its edge at 12: hole")
    for c, (a, x, y, z, w) in zip(CASES, R): print(f"{c[0]:66s} {a[0]:12.0f} {a[1]:7.0f} {a[2]:7.0f} {x:18.0f} {y:6.0f} {z:18.0f}")
