"""A pan dropped on the glass, step by step in time: glass plate with its own mass, silicone, deck with its mass, pan as a stiff body that can tilt, contact only where it touches."""
import numpy as np, sys, scipy.sparse as sp, scipy.sparse.linalg as spl
sys.dont_write_bytecode = True
from plate import *
G = 9810.0
def rim(R, xc=0.0, n=48):
    q = (np.arange(n) + 0.5) * 2 * np.pi / n; return [(xc + R * np.cos(v), R * np.sin(v)) for v in q]
def drop(g, m, h, R, xc=0.0, tilt=0.0, kc=2e4, height=80.0, pts=None, inertia=None, T=0.014, dt=1e-5, hertz=None, damp=0.0, stop=True, far=True, fill=None):
    """m tonne, h fall of the lowest point in mm, tilt in degrees (lowest edge toward the middle of the glass, -x side of the pan when xc > 0). kc: N/mm of all contact points together, or hertz K in N/mm^1.5 for one point.
    fill (tonne, N/mm, N s/mm): loose contents that press on the pan's base from above through a spring and a damper; m is then the bare pan. Returns peaks: hole rim, elsewhere (6 mm off the hole), force, glass under the hole against the deck, rise time ms."""
    pts = pts or [q for q in rim(R, xc) if abs(q[0]) < LX / 2 - 1 and abs(q[1]) < LY / 2 - 1]; n = len(pts); B = g.points(pts); Bp = g.pad(B); arm = np.array([x - xc for x, _ in pts])
    I = inertia or m * (R ** 2 / 4 + height ** 2 / 3)           # about the base's middle would be /3; taken about the centre of mass below
    I = inertia or m * (R ** 2 / 4 + height ** 2 / 12)
    be, ga = 0.3025, 0.6                                        # Newmark, a little numerical damping
    A = sp.diags(g.M / (be * dt * dt)) + g.KK * (1 + damp * ga / (be * dt)); lu = spl.splu(A.tocsc())
    X = lu.solve(Bp); C = Bp.T @ X + be * dt * dt * (1 / m + np.outer(arm, arm) / I)
    N = g.N; u = np.zeros(N); v = np.zeros(N); a = np.zeros(N); th = np.radians(tilt)
    z = -(-arm.min() * abs(np.sin(th))) if tilt else 0.0         # lowest rim point just touching
    vz, az, vt, at = np.sqrt(2 * G * h), G, 0.0, 0.0
    s0 = -abs(np.sin(th)); q = s0                                # pan surface depth: z + q (x - xc); q < 0 puts the -x side lowest
    z = -(arm * q).max()
    z2, v2 = z, vz; Gp = G; act = np.zeros(n, bool); out = []; E0 = 0.5 * m * vz ** 2; W = 0.0; seen = 0.0; tend = None
    for k in range(int(T / dt)):
        if fill:
            ff = max(fill[1] * (z2 - z) + fill[2] * (v2 - vz), 0.0); v2 += dt * (G - ff / fill[0]); z2 += dt * v2; Gp = G + ff / m
        up = u + dt * v + dt * dt * (0.5 - be) * a; vp = v + dt * (1 - ga) * a
        zp = z + dt * vz + dt * dt * (0.5 - be) * az + be * dt * dt * Gp; qp = q + dt * vt + dt * dt * (0.5 - be) * at
        uf = lu.solve(g.M * up / (be * dt * dt) + (damp * (g.KK @ (ga / (be * dt) * up - vp)) if damp else 0)); p0 = zp + arm * qp - Bp.T @ uf
        if hertz:
            f = np.zeros(n); p = max(p0[0], 0.0)
            for _ in range(60 if p > 0 else 0):
                r = p + C[0, 0] * hertz * p ** 1.5 - p0[0]; p = max(p - r / (1 + 1.5 * C[0, 0] * hertz * p ** 0.5), 0.0)
            f[0] = hertz * p ** 1.5
        else:
            act = p0 > 0; f = np.zeros(n)
            for _ in range(40):
                f = np.zeros(n); i = np.nonzero(act)[0]
                if len(i): f[i] = np.linalg.solve(C[np.ix_(i, i)] + np.eye(len(i)) * n / kc, p0[i])
                new = (f > 0) | (~act & (p0 - C @ f > 0))
                if (new == act).all(): break
                act = new
        un = uf + X @ f; an = (un - up) / (be * dt * dt); v = vp + dt * ga * an; u, a = un, an
        azn = Gp - f.sum() / m; z = zp - be * dt * dt * f.sum() / m; vz = vz + dt * ((1 - ga) * az + ga * azn); az = azn
        atn = -(arm @ f) / I; q = qp + be * dt * dt * atn; vt = vt + dt * ((1 - ga) * at + ga * atn); at = atn
        U = u[:g.nd]; deck = u[g.nd:].mean() if len(u) > g.nd else 0.0; e = principal(g.edge @ U)[0].max() if g.edge is not None else 0; md = principal(g.mid @ U)[0][g.farmask].max() if far and k % 4 == 0 else 0
        out.append((k * dt, e, md, f.sum(), (U[::3][g.lead] if hasattr(g, 'lead') else U[::3]).max() - deck, 0.5 * v @ (g.M * v) + 0.5 * u @ (g.KK @ u) + 0.5 * m * vz ** 2 + 0.5 * I * vt ** 2 - m * G * z, (act.sum() if not hertz else f[0] > 0)))
        if f.sum() > 0: seen = k * dt
        if stop and k * dt > seen + 0.004 and seen > 0: break
    o = np.array(out); i = o[:, 1].argmax() if g.edge is not None else o[:, 2].argmax()
    rel = 0
    return dict(rim=o[:, 1].max(), away=o[:, 2].max(), F=o[:, 3].max(), sink=o[:, 4].max(), t=1e3 * o[i, 0], tF=1e3 * o[o[:, 3].argmax(), 0], hist=o, E0=E0)
def setup(**k):
    g = Seated(**k); r = np.hypot(*g.xy.T); g.lead = (r > 30) & (r < 90); g.farmask = np.hypot(*g.C.mean(1).T) > (g.a + 6 if g.a else 0); return g
