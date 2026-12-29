#!/usr/bin/env python3
"""Current and heat in the power copper of a board, from its own pours. Two steps in one file:
  KiCad's python:  copper.py --dump BOARD OUT.json
  python3 (numpy, scipy, matplotlib):  copper.py OUT.json            the check, one h on both faces
                                       copper.py --map OUT.json MAP.npz BOARD   heat and copper on its own cells, for ../enclosure/board.py's real air
Each power net is solved as a resistive sheet on every layer (0.5 mm grid, vias as plated barrels, soldered leads tying the
layers), then all the heat goes into one sheet cooled from both faces. Copper at 105 C resistance.
Left out: heat from parts except the relay, its resistor, the fuse and R153, the crowding of high-frequency current (AC_FACTOR stands in for it), contact resistance."""
import json, sys

WALL, COIL = 16.5, 29.4             # A rms: 15 A limit + 10 %; 28 A x 1.05 trip
BUS = 0.97 * COIL                   # between C5, C6 and the bridge. Its alternating part is 0.83 of the coil's (the root of 1 - (16.5 / 29.4)^2; 0.71 until 2026-12-29 was wrong). 0.97 gives
                                    # the same heat with the 1.5 MHz resonance against C38 to C41 counted: 0.94 to 1.01 by an independent review's sum over 60 harmonics (../tank/bus_caps.py names
                                    # it). Until that is measured (BENCH-S57.md F2a); without it, 0.83
AIR, H = 50.0, 29.0                 # C, W/m2K on each face (../heat-1800, the design point)
AC_FACTOR = 1.2                     # assumption: extra coil-frequency loss in 61 to 70 um copper (skin depth 0.3 mm), edge crowding
LIMIT = 105.0                       # C, copper: 25 C under the 130 C laminate rating
COIL_W, R152_W = 1.25, 0.9          # K1's coil and its resistor, warm: 25.2 V, coil 10 % low and at 90 C or more. The 1.1 W of circuit.txt is with a cold coil, for its first minutes
R153_W = 0.65 * 2.3                 # what the board gets of the 82 ohm's heat in the 24 V supply's feed: 2.3 W at 100 V, the worst (circuit.txt), 1.6 at 120. Its body sheds the
                                    # rest: Vishay's curve makes 63 K per W by the air alone; a lead (0.8 mm, 7.5 long, taken as copper: 26 mW/K) and its joint (27 to 30 K/W here) make 67
                                    # each, two of them, so 60 % goes into the board. 65 taken. Measure it
CONTACT = 0.005                     # ohm, K1. Not printed. Its curve: 15 A warms the coil 12 K more, the coil's own 0.9 W 43 K, so 1 mohm if all the
                                    # contact's heat reached the coil, 3 if a third did. The maker allows 50 to 100 mohm new, measured at a small load
FUSE_W = 2.75 * (16.5 / 25) ** 2    # Littelfuse prints 2.3 W for the 20 A and 2.75 W for the 30 A KLDR at full current; 25 A is not listed


def dump(board, out):
    import pcbnew as p
    b = p.LoadBoard(board)
    layers = [p.F_Cu, p.In1_Cu, p.In2_Cu, p.B_Cu]
    mm = lambda v: round(v / 1e6, 3)
    ring = lambda c: [(mm(c.CPoint(i).x), mm(c.CPoint(i).y)) for i in range(c.PointCount())]
    d = {"poly": [], "vias": [], "pads": []}
    for k, l in enumerate(layers):
        for z in b.Zones():
            if z.GetIsRuleArea() or not z.IsOnLayer(l): continue
            f = z.GetFilledPolysList(l)
            for i in range(f.OutlineCount()):
                d["poly"].append([z.GetNetname(), k, ring(f.Outline(i)), [ring(f.Hole(i, j)) for j in range(f.HoleCount(i))]])
        for t in list(b.GetTracks()) + list(b.GetPads()):
            if t.IsOnLayer(l) and (t.GetClass() != "PCB_VIA"):
                s = p.SHAPE_POLY_SET(); t.TransformShapeToPolygon(s, l, 0, 5000, p.ERROR_INSIDE)
                for i in range(s.OutlineCount()): d["poly"].append([t.GetNetname(), k, ring(s.Outline(i)), []])
    for t in b.GetTracks():
        if t.GetClass() == "PCB_VIA": d["vias"].append([t.GetNetname(), mm(t.GetPosition().x), mm(t.GetPosition().y), mm(t.GetDrillValue())])
    for q in b.GetPads():
        c, r = q.GetPosition(), q.GetBoundingRadius()
        d["pads"].append([q.GetParentFootprint().GetReference(), q.GetNumber(), q.GetNetname(), mm(c.x), mm(c.y), mm(q.GetDrillSizeX()), mm(q.GetSize().x) / 2, mm(q.GetSize().y) / 2, q.GetOrientationDegrees()])
    bb = b.GetBoardEdgesBoundingBox()
    d["box"] = [mm(bb.GetLeft()), mm(bb.GetTop()), mm(bb.GetRight()), mm(bb.GetBottom())]
    json.dump(d, open(out, "w"))


def solve(path, map_file=None, board_file=None):
    import numpy as np, scipy.sparse as sp
    from scipy.sparse.linalg import spsolve
    from matplotlib.path import Path as P
    d = json.load(open(path)); g = 0.5e-3; G = 0.5
    x0, y0, x1, y1 = d["box"]; nx, ny = int(round((x1 - x0) / G)), int(round((y1 - y0) / G))
    T = [70e-6, 61e-6, 61e-6, 70e-6]; gap = [0.45e-3, 0.5e-3, 0.45e-3]; rho = 1.72e-8 * (1 + 0.00393 * 80)
    any_cu = np.zeros((4, ny, nx), bool); masks = {}

    def fill(m, pts, on):
        a = np.array(pts); i0, j0 = max(0, int((a[:, 0].min() - x0) / G) - 1), max(0, int((a[:, 1].min() - y0) / G) - 1)
        i1, j1 = min(nx, int((a[:, 0].max() - x0) / G) + 2), min(ny, int((a[:, 1].max() - y0) / G) + 2)
        X, Y = np.meshgrid(x0 + (np.arange(i0, i1) + .5) * G, y0 + (np.arange(j0, j1) + .5) * G)
        if X.size: m[j0:j1, i0:i1][P(a).contains_points(np.c_[X.ravel(), Y.ravel()]).reshape(X.shape)] = on

    for net, k, out, holes in d["poly"]:
        m = np.zeros((ny, nx), bool); fill(m, out, True)
        for h in holes: fill(m, h, False)
        masks.setdefault(net, np.zeros((4, ny, nx), bool))[k] |= m; any_cu[k] |= m
    pads = {}
    for ref, num, net, x, y, drill, rx, ry, rot in d["pads"]: pads.setdefault(f"{ref}.{num}", []).append((net, x, y, drill, rx, ry, rot))
    here = lambda *names: [n for n in names if n in pads]
    A7, B7 = [f"C{n}" for n in range(201, 208)], [f"C{n}" for n in range(211, 218)]
    old = "C201.1" not in pads
    net_of = lambda n: pads[n][0][0]
    pad_on = lambda net, *refs: [n for n in pads if n.split(".")[0] in refs and net_of(n) == net]
    jobs = [("ac_l_in", WALL, pad_on("ac_l_in", "J1"), pad_on("ac_l_in", "F1")), ("ac_n_in", WALL, pad_on("ac_n_in", "J1"), pad_on("ac_n_in", "L1")),
            ("l_filt", WALL, pad_on("l_filt", "L1"), pad_on("l_filt", "BR1")), ("n_filt", WALL, pad_on("n_filt", "L1"), pad_on("n_filt", "BR1")),
            ("hv_ret", WALL, pad_on("hv_ret", "BR1"), pad_on("hv_ret", "R5")), ("hv_ret", BUS, pad_on("hv_ret", "C5", "C6"), pad_on("hv_ret", "R5")),
            ("leg_ret", (WALL ** 2 + (BUS) ** 2) ** .5, pad_on("leg_ret", "R5"), pad_on("leg_ret", "Q3", "Q6")),
            ("sw_a", COIL, pad_on("sw_a", "Q2", "Q3"), pad_on("sw_a", "T1")),
            ("bus_p", WALL, pad_on("bus_p", "BR1"), pad_on("bus_p", "Q2", "Q5", "Q3", "Q6")),
            ("bus_p", BUS, pad_on("bus_p", "C5", "C6"), pad_on("bus_p", "Q2", "Q5", "Q3", "Q6"))]
    if old: jobs += [("l_f", WALL, pad_on("l_f", "F1"), pad_on("l_f", "L1")), ("coil_feed", COIL, pad_on("coil_feed", "T1"), pad_on("coil_feed", "J2")),
                     ("res_a", COIL, pad_on("res_a", "J5"), pad_on("res_a", "C21", "C22", "C23", "C151", "C152")),
                     ("sw_b", COIL, pad_on("sw_b", "C21", "C22", "C23", "C151", "C152"), pad_on("sw_b", "Q5", "Q6"))]
    else: jobs += [("l_sw", WALL, pad_on("l_sw", "F1"), pad_on("l_sw", "K1")), ("l_f", WALL, pad_on("l_f", "K1"), pad_on("l_f", "L1")),
                   ("coil_feed", COIL, pad_on("coil_feed", "T1"), pad_on("coil_feed", *A7)), ("coil_out", COIL, pad_on("coil_out", *A7), pad_on("coil_out", "J2")),
                   ("coil_ret", COIL, pad_on("coil_ret", "J5"), pad_on("coil_ret", *B7)), ("sw_b", COIL, pad_on("sw_b", *B7), pad_on("sw_b", "Q5", "Q6"))]
    heat = np.zeros((ny, nx)); rows = []; share = {k: np.zeros((ny, nx)) for k in ("wall", "coil", "contact", "fuse", "fixed", "feed")}      # which current each watt follows

    def cells(n, thru):
        o = []
        for _, x, y, drill, rx, ry, rot in pads[n]:
            c, s = np.cos(np.radians(rot)), np.sin(np.radians(rot))
            for j in range(max(0, int((y - y0 - rx - ry) / G)), min(ny, int((y - y0 + rx + ry) / G) + 1)):
                for i in range(max(0, int((x - x0 - rx - ry) / G)), min(nx, int((x - x0 + rx + ry) / G) + 1)):
                    u, v = x0 + (i + .5) * G - x, y0 + (j + .5) * G - y
                    a, b = u * c - v * s, u * s + v * c
                    if abs(a) <= rx and abs(b) <= ry: o += [(k, j, i) for k in (range(4) if drill else (0,))]
        return o

    for net, amps, src, snk in jobs:
        if not src or not snk: raise SystemExit(f"no pads for {net}")
        m = masks[net].copy(); ix = -np.ones(m.shape, int); ix[m] = np.arange(m.sum()); n = int(m.sum())
        I, J, W = [], [], []

        def link(a, c, w):
            I.append(a); J.append(c); W.append(np.full(len(a), w) if np.isscalar(w) else w)

        for k in range(4):
            gs = T[k] / rho
            for a, c in ((ix[k][:, :-1], ix[k][:, 1:]), (ix[k][:-1], ix[k][1:])):
                ok = (a >= 0) & (c >= 0); link(a[ok], c[ok], gs)
        for vn, x, y, dr in d["vias"]:
            if vn != net: continue
            i, j = min(nx - 1, int((x - x0) / G)), min(ny - 1, int((y - y0) / G)); ks = [k for k in range(4) if ix[k, j, i] >= 0]
            for a, c in zip(ks, ks[1:]): link(np.array([ix[a, j, i]]), np.array([ix[c, j, i]]), 3.14 * dr * 1e-3 * 20e-6 / (rho * sum(gap[a:c])))
        extra = []                      # one node per soldered lead
        for name, ps in pads.items():
            if ps[0][0] != net: continue
            cs = [ix[q] for q in cells(name, 1) if ix[q] >= 0]
            if not cs: continue
            link(np.array(cs), np.full(len(cs), n + len(extra)), 2e4); extra.append(name)
        N = n + len(extra); a, c, w = map(np.concatenate, (I, J, W))
        L = sp.coo_matrix((np.r_[w, w, -w, -w], (np.r_[a, c, a, c], np.r_[a, c, c, a])), (N, N)).tocsr()
        q = np.zeros(N)
        for s, names in ((1, src), (-1, snk)):
            for t in names: q[n + extra.index(t)] += s * amps / len(names)
        from scipy.sparse.csgraph import connected_components
        _, lab = connected_components(L); used = {lab[n + extra.index(t)] for t in src + snk}
        if len(used) != 1: raise SystemExit(f"{net}: the current has no copper path")
        keep = np.flatnonzero(lab == used.pop()); ref = keep[0]; k2 = keep[1:]
        v = np.zeros(N); v[k2] = spsolve(L[k2][:, k2].tocsc(), q[k2])
        ac = AC_FACTOR if amps not in (WALL,) else 1.0
        pw = w * (v[a] - v[c]) ** 2 * ac
        node = np.bincount(a, pw / 2, N) + np.bincount(c, pw / 2, N)
        where = np.argwhere(m); np.add.at(heat, (where[:, 1], where[:, 2]), node[:n]); np.add.at(share["wall" if amps == WALL else "coil"], (where[:, 1], where[:, 2]), node[:n])
        rows.append((net, amps, float(q @ v) / amps ** 2 * 1e3, float(pw.sum())))
    if not old:
        for c, w, s in ((cells("K1.3", 1) + cells("K1.4", 1), WALL ** 2 * CONTACT, "contact"), (cells("F1.1", 1) + cells("F1.2", 1), FUSE_W, "fuse"), (cells("R152.1", 1) + cells("R152.2", 1), R152_W, "fixed"),
                        *([(cells("R153.1", 1) + cells("R153.2", 1), R153_W, "feed")] if "R153.1" in pads else [])):
            for k, j, i in c: heat[j, i] += w / len(c); share[s][j, i] += w / len(c)
        c = [(j, i) for j in range(ny) for i in range(nx) if 226 < x0 + i * G < 253 and -34 < y0 + j * G < -3]
        for j, i in c: heat[j, i] += COIL_W / len(c); share["fixed"][j, i] += COIL_W / len(c)
    kt = 390 * sum(any_cu[k] * T[k] for k in range(4)) + 0.4 * 1.5e-3
    board = np.zeros((ny, nx), bool)
    X, Y = np.meshgrid(x0 + (np.arange(nx) + .5) * G, y0 + (np.arange(ny) + .5) * G)
    board[:] = ~((Y < 0) & (X < 130)) if not old else ~((X > 0) & (Y > 140) & (X > 91))
    if map_file:
        import hashlib
        np.savez_compressed(map_file, kt=kt.astype("f4"), board=board, grid=g, x0=x0, y0=y0, wall=WALL, coil=COIL, contact_ohm=CONTACT, limit=LIMIT,
                            sha256=hashlib.sha256(open(board_file, "rb").read()).hexdigest(), **{"w_" + k: v.astype("f4") for k, v in share.items()})
        return 0
    id_ = -np.ones((ny, nx), int); id_[board] = np.arange(board.sum()); N = int(board.sum()); I, J, W = [], [], []
    for sl in (((slice(None), slice(None, -1)), (slice(None), slice(1, None))), ((slice(None, -1), slice(None)), (slice(1, None), slice(None)))):
        a, c = id_[sl[0]], id_[sl[1]]; ok = (a >= 0) & (c >= 0); u, w = kt[sl[0]][ok], kt[sl[1]][ok]
        I.append(a[ok]); J.append(c[ok]); W.append(2 * u * w / (u + w))
    a, c, w = map(np.concatenate, (I, J, W))
    L = sp.coo_matrix((np.r_[w, w, -w, -w], (np.r_[a, c, a, c], np.r_[a, c, c, a])), (N, N)).tocsc() + sp.identity(N, format="csc") * (2 * H * g * g)
    t = np.full((ny, nx), AIR); t[board] = AIR + spsolve(L, heat[board])
    print(f"{WALL} A from the wall, {COIL} A in the coil, {AIR:.0f} C air, {H:.0f} W/m2K on each face")
    for net, amps, r, pw in rows: print(f"  {net:<10}{amps:5.1f} A  {r:6.2f} mohm  {pw:5.2f} W")
    print(f"  heat {heat.sum():.1f} W, relay, its resistor, fuse and R153 included")
    done, bad = np.zeros_like(board), False
    for n in range(5):
        u = np.where(done, 0, t); j, i = np.unravel_index(u.argmax(), u.shape); done |= np.hypot(X - X[j, i], Y - Y[j, i]) < 20
        nets = sorted({net for net, m in masks.items() if m[:, j, i].any()})
        print(f"  hot spot {n + 1}: {t[j, i]:5.1f} C at ({X[j, i]:.0f}, {Y[j, i]:.0f}) {' '.join(nets)}"); bad |= t[j, i] > LIMIT
    print(("FAIL" if bad else "PASS") + f" copper alone, limit {LIMIT:.0f} C" + (". This even air is a guess for the whole board; ../enclosure/board.py has the box's own air at each place, and layout.py judges that" if bad else ""))
    return bad


if sys.argv[1] == "--dump": dump(sys.argv[2], sys.argv[3])
elif sys.argv[1] == "--map": solve(sys.argv[2], sys.argv[3], sys.argv[4])
else: sys.exit(int(solve(sys.argv[1])))
