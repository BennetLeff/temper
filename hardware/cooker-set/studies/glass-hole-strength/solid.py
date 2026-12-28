"""The hole's edge as a solid ring (axisymmetric, 8-node), to see what a chamfer or a rounded edge does to the plate theory's 2 x.
Bending all round, moment on a rim at r = 60. Check: straight edge against the exact ring value 2 b2/(b2-a2) and plate line sigma = E-linear through the thickness."""
import numpy as np, scipy.sparse as sp, scipy.sparse.linalg as spl
from plate import E, NU
G3 = np.sqrt(0.6); GP = [(-G3, 5 / 9), (0, 8 / 9), (G3, 5 / 9)]
XI = np.array([-1, 1, 1, -1, 0, 1, 0, -1.0]); ET = np.array([-1, -1, 1, 1, -1, 0, 1, 0.0])
def sh(x, e):
    N, dx, de = np.zeros(8), np.zeros(8), np.zeros(8)
    for i in range(4):
        X, Y = XI[i], ET[i]; N[i] = (1 + x * X) * (1 + e * Y) * (x * X + e * Y - 1) / 4
        dx[i] = X * (1 + e * Y) * (2 * x * X + e * Y) / 4; de[i] = Y * (1 + x * X) * (x * X + 2 * e * Y) / 4
    for i in (4, 6): N[i] = (1 - x * x) * (1 + e * ET[i]) / 2; dx[i] = -x * (1 + e * ET[i]); de[i] = (1 - x * x) * ET[i] / 2
    for i in (5, 7): N[i] = (1 - e * e) * (1 + x * XI[i]) / 2; de[i] = -e * (1 + x * XI[i]); dx[i] = (1 - e * e) * XI[i] / 2
    return N, dx, de
def ring(a, t, c, form="flat", b=60.0, nz=(6, 16, 6), nr=44, grow=1.12, m=(10,)):
    """c: chamfer (flat, 45 deg) or radius (form='round') on both faces. Returns peak over plate stress 6M/t2 far value, where, and Weibull areas."""
    z = np.r_[np.linspace(-t / 2, -t / 2 + c, nz[0] + 1)[:-1], np.linspace(-t / 2 + c, t / 2 - c, nz[1] + 1), np.linspace(t / 2 - c, t / 2, nz[2] + 1)[1:]] if c else np.linspace(-t / 2, t / 2, 29)
    if c and form == "round":                                   # even steps of angle on the round
        q = np.linspace(0, np.pi / 2, nz[0] + 1); lo = -t / 2 + c - c * np.cos(q); z = np.r_[lo[:-1], np.linspace(-t / 2 + c, t / 2 - c, nz[1] + 1), -lo[::-1][1:]]
    def left(zz):
        d = np.maximum(abs(zz) - (t / 2 - c), 0) if c else 0 * zz
        return a + (d if form == "flat" else c - np.sqrt(np.maximum(c * c - d * d, 0)))
    s = np.r_[0, np.cumsum(grow ** np.arange(nr))]; s /= s[-1]
    Z, S = [], []
    zz = np.empty(2 * len(z) - 1); zz[::2] = z; zz[1::2] = (z[1:] + z[:-1]) / 2; ss = np.empty(2 * nr + 1); ss[::2] = s; ss[1::2] = (s[1:] + s[:-1]) / 2
    if c and form == "round":                                   # middle nodes on the round itself
        for k in range(1, len(zz), 2):
            if abs(zz[k]) > t / 2 - c:
                g = lambda v: np.arccos(np.clip((v - (t / 2 - c)) / c, -1, 1)); u = (g(abs(z[k // 2])) + g(abs(z[k // 2 + 1]))) / 2; zz[k] = np.sign(zz[k]) * (t / 2 - c + c * np.cos(u))
    R = left(zz)[:, None] + (b - left(zz))[:, None] * ss[None]; Zg = np.repeat(zz[:, None], len(ss), 1); nid = np.arange(R.size).reshape(R.shape)
    xy = np.c_[R.ravel(), Zg.ravel()]; el = []
    for k in range(0, len(zz) - 1, 2):
        for j in range(0, len(ss) - 1, 2): el.append([nid[k, j], nid[k, j + 2], nid[k + 2, j + 2], nid[k + 2, j], nid[k, j + 1], nid[k + 1, j + 2], nid[k + 2, j + 1], nid[k + 1, j]])
    el = np.array(el); C = xy[el]; ne = len(el); f = E / (1 + NU) / (1 - 2 * NU)
    Dm = f * np.array([[1 - NU, NU, NU, 0], [NU, 1 - NU, NU, 0], [NU, NU, 1 - NU, 0], [0, 0, 0, (1 - 2 * NU) / 2]])
    def Bm(x, e):
        N, dx, de = sh(x, e); J = np.stack([np.einsum('k,ekc->ec', dx, C), np.einsum('k,ekc->ec', de, C)], 1); det = np.linalg.det(J); g = np.einsum('eij,jk->eik', np.linalg.inv(J), np.stack([dx, de])); r = C[:, :, 0] @ N
        B = np.zeros((ne, 4, 16)); B[:, 0, ::2] = g[:, 0]; B[:, 1, 1::2] = g[:, 1]; B[:, 2, ::2] = N / r[:, None]; B[:, 3, ::2] = g[:, 1]; B[:, 3, 1::2] = g[:, 0]; return B, det, r
    K = np.zeros((ne, 16, 16))
    for x, wx in GP:
        for e, we in GP: B, det, r = Bm(x, e); K += np.einsum('eji,jk,ekl,e->eil', B, Dm, B, det * r * wx * we)
    d = (2 * el[:, :, None] + np.arange(2)).reshape(ne, 16); nd = 2 * len(xy)
    K = sp.csc_matrix((K.ravel(), (np.repeat(d, 16, 1).ravel(), np.tile(d, 16).ravel())), shape=(nd, nd)); F = np.zeros(nd)
    for k in range(0, len(zz) - 1, 2):                          # traction sr = z / (t/2) on the outer rim: 6M/t2 = 1
        for x, w in GP:
            N = np.array([x * (x - 1) / 2, 1 - x * x, x * (x + 1) / 2]); n = nid[k:k + 3, -1]; h = (zz[k + 2] - zz[k]) / 2; zq = N @ zz[k:k + 3]; F[2 * n] += N * zq / (t / 2) * b * h * w
    fix = [2 * nid[len(zz) // 2, -1] + 1]; free = np.setdiff1d(np.unique(d), fix); U = np.zeros(nd); U[free] = spl.spsolve(K[free][:, free], F[free])
    pk = (0,); surf = []
    left_e = np.arange(0, ne, nr)
    for e in np.linspace(-1, 1, 5):
        B, _, r = Bm(-1.0, e); s_ = np.einsum('ij,ejk,ek->ei', Dm, B, U[d])[left_e]; N, _, de = sh(-1.0, e); p = np.einsum('k,ekc->ec', N, C[left_e]); T = np.einsum('k,ekc->ec', de, C[left_e])
        surf.append((s_[:, 2], p, 2 * np.pi * p[:, 0] * np.hypot(*T.T)))
        i = s_[:, 2].argmax()
        if s_[i, 2] > pk[0]: pk = (s_[i, 2], *p[i])
    B, _, _ = Bm(0.0, 1.0); bot = np.arange(ne - nr, ne); s_ = np.einsum('ij,ejk,ek->ei', Dm, B, U[d])[bot]; p = np.einsum('k,ekc->ec', sh(0.0, 1.0)[0], C[bot]); w = np.diff(ss[::2]) * (b - left(np.array([t / 2]))[0]) * 2 * np.pi * p[:, 0]
    top = max(pk[0], s_[:, 2].max()); near = p[:, 0] < a + 6
    wt = np.array([1, 4, 2, 4, 1]) / 12 * 2                      # Simpson over xi
    out = {}
    for mm in m:
        A = sum(wt[i] * (np.clip(q[0] / top, 0, None) ** mm * q[2]).sum() for i, q in enumerate(surf)); A2 = ((np.clip(s_[near, 2] / top, 0, None) ** mm) * w[near]).sum(); out[mm] = (A, A2)
    return top, pk[1:], out
if __name__ == "__main__":
    import sys
    bad = 0; ex = 2 * 3600 / (3600 - 81)
    for g in (22, 44, 88):
        v = ring(9, 4, 0, nr=g, grow=1.12 if g < 80 else 1.06)[0]; print(f"straight edge, {g} rings: {v:.4f}; plate value {ex:.4f}")
    ok = abs(v / ex - 1) < 0.02; print("PASS" if ok else "FAIL", f"solid against plate {100 * (v / ex - 1):+.1f} %"); bad += not ok
    print("diameter thick chamfer form   peak/plain  (against no chamfer)  at r, z     area for m=10: hole wall, underside, mm2")
    for D_, t in ((18, 4), (12, 4), (25, 4), (18, 6)):
        base = ring(D_ / 2, t, 0)[0]
        for c, fo in ((0, "flat"), (0.3, "flat"), (0.5, "flat"), (1.0, "flat"), (0.5, "round"), (1.0, "round"), (1.9, "round")):
            v, w, A = ring(D_ / 2, t, c, fo); print(f"{D_:5d} {t:5d} {c:6.1f}   {fo:6s} {v:7.3f}   {v / base:6.3f}      {w[0]:.2f} {w[1]:+.2f}   {A[10][0]:6.1f} {A[10][1]:6.1f}")
    sys.exit(bad)
