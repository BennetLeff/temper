"""Shear-flexible (Reissner-Mindlin, MITC4) plate finite elements on a ring mesh round a hole, plus a time-stepping impact solver.
Units N, mm, s, tonne (so MPa). Unknowns a node: w (down +), bx, by with u = z bx, v = z by; z down, so + moment stretches the underside.
Used by check_plate.py, static.py, drop.py. Nothing here is measured."""
import numpy as np, scipy.sparse as sp, scipy.sparse.linalg as spl

E, NU, RHO = 93e3, 0.25, 2.6e-9            # SCHOTT CERAN page: E 95e3, nu 0.25, 2.6 g/cm3; NeoCeram N-0 94, N-11 86, KeraSpectrum 92
LX, LY = 279.4, 274.3                      # the glass
SEAT = 127.0                               # half width of the seat opening (enclosure/layout.py)
P1 = 1 / np.sqrt(3)
XN, EN = np.array([-1, 1, 1, -1.0]), np.array([-1, -1, 1, 1.0])


def shp(xi, et):
    return 0.25 * (1 + xi * XN) * (1 + et * EN), 0.25 * XN * (1 + et * EN), 0.25 * EN * (1 + xi * XN)


def ring_mesh(a, lx, ly, nth=96, n1=26, n2=16, r1=60.0, first=0.35):
    """Rings from the hole (radius a) to r1, finest at the hole, then blended into the rectangle. nth divisible by 8."""
    th = []
    c = np.arctan2(ly, lx)
    corners = [-c, c, np.pi - c, np.pi + c, 2 * np.pi - c]
    q = nth // 4
    for i in range(4):
        th += list(np.linspace(corners[i], corners[i + 1], q + 1)[:-1])
    th = np.array(th); th_c = np.array([np.linspace(-np.pi / 4 + i * np.pi / 2, np.pi / 4 + i * np.pi / 2, q + 1)[:-1] for i in range(4)]).ravel()
    f = 1.0
    lo, hi = 1.0001, 2.0
    for _ in range(80):
        g = (lo + hi) / 2
        if first * (g ** n1 - 1) / (g - 1) > r1 - a: hi = g
        else: lo = g
    rr = a + first * (g ** np.arange(n1 + 1) - 1) / (g - 1); rr[-1] = r1
    X = [np.c_[r * np.cos(th_c), r * np.sin(th_c)] for r in rr]
    out = np.array([[np.cos(t), np.sin(t)] for t in th]); s = np.minimum(lx / 2 / np.maximum(abs(out[:, 0]), 1e-12), ly / 2 / np.maximum(abs(out[:, 1]), 1e-12))
    edge = out * s[:, None]
    for k in range(1, n2 + 1):
        t = k / n2
        X.append((1 - t) * X[n1] + t * edge)
    nr = n1 + n2
    xy = np.vstack(X); el = []
    for k in range(nr):
        for j in range(nth):
            j2 = (j + 1) % nth
            el.append([k * nth + j, (k + 1) * nth + j, (k + 1) * nth + j2, k * nth + j2])
    return xy, np.array(el), nth


def disc_mesh(a, b, nth=96, n=40, first=0.35):
    xy, el, _ = ring_mesh(a, 2 * b, 2 * b, nth, n, 0, b, first)
    return xy, el, nth


def grid_mesh(lx, ly, nx, ny):
    x, y = np.linspace(-lx / 2, lx / 2, nx + 1), np.linspace(-ly / 2, ly / 2, ny + 1)
    xy = np.array([[u, v] for v in y for u in x]); n = lambda i, j: j * (nx + 1) + i
    return xy, np.array([[n(i, j), n(i + 1, j), n(i + 1, j + 1), n(i, j + 1)] for j in range(ny) for i in range(nx)]), 0


class Plate:
    def __init__(s, mesh, t, E=E, nu=NU, rho=RHO):
        s.xy, s.el, s.nth = mesh; s.t, s.E, s.nu = t, E, nu
        s.nn = len(s.xy); s.nd = 3 * s.nn
        s.Db = E * t ** 3 / 12 / (1 - nu ** 2) * np.array([[1, nu, 0], [nu, 1, 0], [0, 0, (1 - nu) / 2]])
        Gs = 5 / 6 * E / 2 / (1 + nu) * t
        C = s.xy[s.el]                                         # ne,4,2
        ne = len(s.el); K = np.zeros((ne, 12, 12)); area = np.zeros(ne); s.nodeA = np.zeros(s.nn); s.lumpA = np.zeros((ne, 4))
        def cov(xi, et, d):                                     # covariant shear at a tying point, d = 0 (xi) or 1 (eta)
            N, dx, dy = shp(xi, et); dd = dx if d == 0 else dy
            xd = np.einsum('k,ekc->ec', dd, C); B = np.zeros((ne, 12))
            for k in range(4):
                B[:, 3 * k] = dd[k]; B[:, 3 * k + 1] = N[k] * xd[:, 0]; B[:, 3 * k + 2] = N[k] * xd[:, 1]
            return B
        A_, C_, B_, D_ = cov(0, 1, 0), cov(0, -1, 0), cov(-1, 0, 1), cov(1, 0, 1)
        for xi in (-P1, P1):
            for et in (-P1, P1):
                Bb, det, Ji = s._Bb(C, xi, et)
                g = np.stack([(1 + et) / 2 * A_ + (1 - et) / 2 * C_, (1 - xi) / 2 * B_ + (1 + xi) / 2 * D_], 1)
                Bs = np.einsum('eij,ejk->eik', Ji, g)
                K += np.einsum('eji,jk,ekl,e->eil', Bb, s.Db, Bb, det) + Gs * np.einsum('eji,ejl,e->eil', Bs, Bs, det)
                s.lumpA += shp(xi, et)[0][None] * det[:, None]
        assert (s.lumpA > 0).all(), "an element is folded"
        np.add.at(s.nodeA, s.el, s.lumpA)
        d = (3 * s.el[:, :, None] + np.arange(3)).reshape(ne, 12)
        s.K = sp.csc_matrix((K.ravel(), (np.repeat(d, 12, 1).ravel(), np.tile(d, 12).ravel())), shape=(s.nd, s.nd)); s.C = C; s.d = d
        m = np.zeros(s.nd); m[::3] = rho * t * s.nodeA; m[1::3] = m[2::3] = rho * t ** 3 / 12 * s.nodeA; s.m = m

    def _Bb(s, C, xi, et):
        N, dx, dy = shp(xi, et)
        J = np.stack([np.einsum('k,ekc->ec', dx, C), np.einsum('k,ekc->ec', dy, C)], 1)      # rows d/dxi, d/deta
        det = J[:, 0, 0] * J[:, 1, 1] - J[:, 0, 1] * J[:, 1, 0]
        Ji = np.stack([np.stack([J[:, 1, 1], -J[:, 0, 1]], 1), np.stack([-J[:, 1, 0], J[:, 0, 0]], 1)], 1) / det[:, None, None]
        g = np.einsum('eij,jk->eik', Ji, np.stack([dx, dy])); B = np.zeros((len(C), 3, 12))
        B[:, 0, 1::3] = g[:, 0]; B[:, 1, 2::3] = g[:, 1]; B[:, 2, 1::3] = g[:, 1]; B[:, 2, 2::3] = g[:, 0]
        return B, det, Ji

    def seat_area(s, inside, sub=6):
        """Each node's share of the seated area; inside(x, y) says whether a point is seated."""
        a = np.zeros(s.nn); g = (np.arange(sub) + 0.5) / sub * 2 - 1
        for xi in g:
            for et in g:
                N = shp(xi, et)[0]; p = np.einsum('k,ekc->ec', N, s.C); _, det, _ = s._Bb(s.C, xi, et)
                np.add.at(a, s.el, N[None] * (det * inside(p[:, 0], p[:, 1]))[:, None] * (2 / sub) ** 2)
        return a

    def spread(s, x, y):
        """Nodes and shape weights for a point load."""
        c = s.C.mean(1); order = np.argsort(np.hypot(c[:, 0] - x, c[:, 1] - y))[:60]
        for e in order:
            q = np.zeros(2)
            for _ in range(20):
                N, dx, dy = shp(*q); r = np.array([x, y]) - N @ s.C[e]; J = np.array([dx @ s.C[e], dy @ s.C[e]]).T
                q = q + np.linalg.solve(J, r)
                if abs(q).max() > 5: break
            if abs(q).max() <= 1 + 1e-6: return s.el[e], shp(*q)[0]
        raise ValueError(f"({x}, {y}) is not on the plate")

    def pressure(s, inside, sub=4):
        """Unit force spread evenly over a region."""
        a = s.seat_area(inside, sub); f = np.zeros(s.nd); f[::3] = a / a.sum(); return f

    def points(s, pts):
        G = sp.lil_matrix((s.nd, len(pts)))
        for k, (x, y) in enumerate(pts):
            n, N = s.spread(x, y)
            for i, v in zip(n, N): G[3 * i, k] += v
        return G.tocsc()

    def stress_op(s, where):
        """Rows giving underside stresses sx, sy, txy per element: 'edge' = on the hole's rim (first ring), 'mid' = element centres."""
        if where == 'edge':
            e = np.arange(s.nth); B, _, _ = s._Bb(s.C[e], -1.0, 0.0)
        else:
            e = np.arange(len(s.el)); B, _, _ = s._Bb(s.C, 0.0, 0.0)
        S = np.einsum('ij,ejk->eik', s.Db * 6 / s.t ** 2, B); d = s.d[e]
        r = np.repeat(np.arange(3 * len(e)), 12); return sp.csr_matrix((S.ravel(), (r, np.repeat(d, 3, 0).ravel())), shape=(3 * len(e), s.nd))


def principal(sig):
    """Largest tension on either face: moment stresses change sign through the plate."""
    a = np.asarray(sig); q = a.reshape(-1, 3, *a.shape[1:]); c, r = (q[:, 0] + q[:, 1]) / 2, np.hypot((q[:, 0] - q[:, 1]) / 2, q[:, 2])
    return np.maximum(abs(c + r), abs(c - r)), c + r


class Seated(Plate):
    """The glass on 1.6 silicone on a deck that sinks. kd: deck, N/mm in all (deck_load.py: 15 kg sinks 0.39, so 377); md: tonnes that move with the deck."""
    def __init__(s, t=4.0, d=18.0, kd=377.0, md=2.3e-3, ks=5.0, extra=None, **m):
        a = d / 2
        super().__init__(ring_mesh(a, LX, LY, **m) if d else grid_mesh(LX, LY, 56, 56), t)
        s.a = a; seat = s.seat_area(lambda x, y: (abs(x) > SEAT) | (abs(y) > SEAT)); s.As = seat.sum()
        n = np.nonzero(seat > 0)[0]; k1 = ks * seat[n]; s.sn = n
        nd = s.nd; q = len(n)
        rows, cols, vals = [], [], []
        rigid = kd is None
        kk = sp.coo_matrix((k1, (3 * n, 3 * n)), shape=(nd, nd))
        if rigid:
            s.KK = (s.K + kk).tocsc(); s.M = s.m.copy()
        else:
            i = np.arange(q); c = sp.coo_matrix((-k1, (3 * n, i)), shape=(nd, q))
            s.KK = sp.bmat([[s.K + kk, c], [c.T, sp.diags(k1 + kd * seat[n] / s.As)]]).tocsc()
            s.M = np.r_[s.m, md * seat[n] / s.As]
        if extra is not None:                                   # springs under given nodes: [(k, F-vector)]
            for k, v in extra:
                v = sp.csc_matrix(np.r_[v, np.zeros(s.KK.shape[0] - nd)]).T; s.KK = (s.KK + k * (v @ v.T)).tocsc()
        s.N = s.KK.shape[0]; s.edge, s.mid = s.stress_op('edge') if d else None, s.stress_op('mid')

    def pad(s, F):
        F = sp.csc_matrix(F if F.ndim == 2 else F[:, None]); return sp.vstack([F, sp.csc_matrix((s.N - s.nd, F.shape[1]))]).toarray()

    def solve(s, F):
        """F: nd or nd x cases. Returns displacements of the plate."""
        if not hasattr(s, 'lu'): s.lu = spl.splu(s.KK)
        return s.lu.solve(s.pad(F))[:s.nd]

    def peak(s, U):
        """Hole-rim and elsewhere peak tension, both faces, per case. Elsewhere leaves out 6 mm round the hole."""
        far = np.hypot(*s.C.mean(1).T) > s.a + 6
        return (principal(s.edge @ U)[0].max(0) if s.edge is not None else None), principal(s.mid @ U)[0][far].max(0)
