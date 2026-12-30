#!/usr/bin/env python3
"""Current and heat in the power copper of s59, from its own pours. Two steps in one file:
  KiCad's python:  copper.py --dump BOARD OUT.json
  python3 (numpy, scipy, matplotlib):  copper.py OUT.json            resistances and heat of every current path
                                       copper.py --map OUT.json MAP.npz BOARD   the same on its own cells, layer by layer, for ../enclosure/board.py, which works out temperatures
                                       copper.py --bars OUT.json   millivolts along each long copper bar at 10 A direct current, for the first check of a new board
Each net is a resistive sheet on each of the four layers (0.5 mm grid), vias as plated barrels, a soldered lead tying the layers. Figures at 20 C; board.py lets the resistance rise with the copper's own warmth.
How the currents run (until 2026-12-29 this was wrong, up to half the heat too little near the transistors: ../heat-1800/README.md):
- Each transistor carries the WHOLE coil current half the time, not half of it all the time. Q2 and Q3 take turns, Q5 and Q6 too; so each path is solved alone and counts for half the time.
- The bus current is the bridge's, harmonic by harmonic (../tank/bus_caps.py): C5 with C6, C38 with C39, C40 with C41 each bring their share, ringing included, and all three meet in the same copper.
- The rectifier's current is the wall's, taken as direct; the two do not mix over a period.
Assumed: AC_FACTOR for what high frequency adds in the coil's paths; EDGE for the bus, worked out with bus_planes/peec.py at 7 frequencies on 4 mm cells. Not measured."""
import json, math, os, sys

WALL, COIL = 16.5, 29.4             # A rms the figures are for: 15 A limit + 10 %; 28 A x 1.05 trip
LAG, KHZ = 59.1, 43.2               # the coil's lag and frequency under cast iron, for the bus harmonics (bus_caps.py). The worst accepted pan, 67.5 degrees and 48.2 kHz, makes the copper 3 C hotter
AC_FACTOR = 1.35                    # extra coil-frequency loss of a wide flat pour over the planes: the current crowds to its edges, and the planes carry its image. 1.42 for 6 mm and 1.6 for 16 mm of bare pour alone
                                    # (../heat-1800/section.py); 1.34 to 1.37 over whole paths by a second model with all four layers. 1.2 was assumed until R3
bar_hf = lambda part: (0.04 + 0.10 * part) * 1e-3      # m of plain copper that a soldered 1 mm copper bar is worth to the coil's current, on the width it covers; part: its share of the pour's width there. From the same
                                    # sum: 0.142 mm at 1, 0.099 at 0.6, 0.073 at 0.375. For mains current, and for heat, its full thickness counts
MAINS = ("ac_l_in", "ac_n_in", "l_sw", "l_f", "l_filt", "n_filt", "v24_raw", "k1_coil")
EDGE = ((100, 9.57), (1e4, 9.87), (4e4, 10.97), (8e4, 11.78), (1.6e5, 12.56), (3.2e5, 13.25), (1.6e6, 14.23 * 1.15))      # Hz, mohm from C5 and C6 to the bridge; 1.15: skin effect in 70 um at the ringing
LIMIT = 105.0                       # C, copper: 25 C under the 130 C laminate rating
COIL_W, R152_W = 1.25, 0.9          # K1's coil and its resistor, warm: 25.2 V, coil 10 % low and at 90 C or more. The 1.1 W of circuit.txt is with a cold coil, for its first minutes
R153_W = 0.65 * 2.3                 # R153 at 100 V mains (circuit.txt), the share that enters the board through its leads; the rest leaves its body
CONTACT = 0.005                     # ohm, K1. Not printed. Its curve: 15 A warms the coil 12 K more, the coil's own 0.9 W 43 K, so 1 mohm if all the
                                    # contact's heat reached the coil, 3 if a third did. The maker allows 50 to 100 mohm new, measured at a small load
FUSE_W = 2.75 * (16.5 / 25) ** 2    # Littelfuse prints 2.3 W for the 20 A and 2.75 W for the 30 A KLDR at full current; 25 A is not listed
G, T, PLATING, RHO = 0.5, (70e-6, 61e-6, 61e-6, 70e-6), 20e-6, 1.724e-8      # mm; m of copper on F, In1, In2, B (JLC's 2 oz stack); m in a hole; ohm m at 20 C
STEP = (0.50e-3, 0.561e-3, 0.501e-3)                                       # m between the middles of the layers
BANK = [f"C{n}" for n in range(201, 208)], [f"C{n}" for n in range(211, 218)]


def dump(board, out):
    import pcbnew as p
    b = p.LoadBoard(board); L = [p.F_Cu, p.In1_Cu, p.In2_Cu, p.B_Cu]; mm = lambda v: round(v / 1e6, 3)
    ring = lambda c: [(mm(c.CPoint(i).x), mm(c.CPoint(i).y)) for i in range(c.PointCount())]
    d = {"poly": [], "vias": [], "pads": [], "bars": []}

    def shape(t, l):
        s = p.SHAPE_POLY_SET(); t.TransformShapeToPolygon(s, l, 0, 5000, p.ERROR_INSIDE)
        return [ring(s.Outline(i)) for i in range(s.OutlineCount())]
    for k, l in enumerate(L):
        for z in b.Zones():
            if z.GetIsRuleArea() or not z.IsOnLayer(l): continue
            f = z.GetFilledPolysList(l)
            for i in range(f.OutlineCount()): d["poly"].append([z.GetNetname(), k, ring(f.Outline(i)), [ring(f.Hole(i, j)) for j in range(f.HoleCount(i))]])
        for t in b.GetTracks():
            if t.IsOnLayer(l) and t.GetClass() != "PCB_VIA": d["poly"] += [[t.GetNetname(), k, o, []] for o in shape(t, l)]
    for t in b.GetTracks():
        if t.GetClass() == "PCB_VIA": d["vias"].append([t.GetNetname(), mm(t.GetPosition().x), mm(t.GetPosition().y), mm(t.GetDrillValue())])
    for q in b.GetPads():
        if not q.GetNetname(): continue
        for k, l in enumerate(L):
            if q.IsOnLayer(l): d["pads"] += [[q.GetParentFootprint().GetReference() + "." + q.GetNumber(), q.GetNetname(), k, o, mm(q.GetDrillSizeX())] for o in shape(q, l)]
    for f in b.GetFootprints():                                             # copper bars, value HoT-thickness-width-length-..., mm
        if not (f.GetReference()[0] == "W" and f.GetValue().startswith("HoT-")): continue
        t, w, l = map(float, f.GetValue().split("-")[1:4]); x, y = mm(f.GetPosition().x), mm(f.GetPosition().y); w, l = (w, l) if f.GetOrientationDegrees() % 180 else (l, w)
        d["bars"].append([f.FindPadByNumber("1").GetNetname(), 3 if f.IsFlipped() else 0, x - w / 2, y - l / 2, x + w / 2, y + l / 2, t, f.GetReference()])
    bb = b.GetBoardEdgesBoundingBox()
    d["box"] = [mm(bb.GetLeft()), mm(bb.GetTop()), mm(bb.GetRight()), mm(bb.GetBottom())]
    d["pads"].sort(); d["bars"].sort(); d["vias"].sort(); d["poly"].sort()                    # KiCad's own order is not always the same
    json.dump(d, open(out, "w"))


class Board:
    def __init__(s, d):
        import numpy as np
        s.d = d; half = lambda v: round(v * 2) / 2
        s.x0, s.y0, x1, y1 = map(half, d["box"]); s.nx, s.ny = int(round((x1 - s.x0) / G)), int(round((y1 - s.y0) / G))
        s.X, s.Y = np.meshgrid(s.x0 + (np.arange(s.nx) + .5) * G, s.y0 + (np.arange(s.ny) + .5) * G)
        s.masks, s.cu, s.pads, s.done = {}, np.zeros((4, s.ny, s.nx), bool), {}, {}
        s.on = ~((s.Y < 0) & (s.X < 130))
        for net, k, out, holes in d["poly"]:
            f = s.fill(out)
            for h in holes: f &= ~s.fill(h)
            s.masks.setdefault(net, np.zeros((4, s.ny, s.nx), bool))[k] |= f; s.cu[k] |= f
        bars = {q[7] for q in d["bars"]}
        for ref, net, k, o, drill in d["pads"]:
            f = s.fill(o); s.masks.setdefault(net, np.zeros((4, s.ny, s.nx), bool))[k] |= f; s.cu[k] |= f; 
            if ref.split(".")[0] not in bars: s.pads.setdefault(ref, []).append((net, k, f, drill))      # a bar is copper, not an end of a path
        s.bar, s.bar_hf = np.zeros((4, s.ny, s.nx)), np.zeros((4, s.ny, s.nx))      # m of soldered copper on each cell; what it is worth at the coil's frequency
        for net, k, x0, y0, x1, y1, t, ref in d["bars"]:
            f = (s.X > x0) & (s.X < x1) & (s.Y > y0) & (s.Y < y1); s.bar[k][f] = t * 1e-3
            if not (s.masks[net][k][f]).all(): raise SystemExit(f"copper.py: {ref} lies off its own copper")
            j, i = s.at((x0 + x1) / 2, (y0 + y1) / 2); run, n = (s.masks[net][k][:, i], j) if x1 - x0 > y1 - y0 else (s.masks[net][k][j], i)
            off = np.flatnonzero(~run); wide = (off[off > n].min() - off[off < n].max() - 1) * G; s.bar_hf[k][f] = min(t * 1e-3, bar_hf(min(1, min(x1 - x0, y1 - y0) / wide)))

    def fill(s, pts):
        import numpy as np
        from matplotlib.path import Path
        m = np.zeros((s.ny, s.nx), bool); a = np.array(pts); i0, j0 = (max(0, int((v - o) / G) - 1) for v, o in zip(a.min(0), (s.x0, s.y0)))
        i1, j1 = int((a[:, 0].max() - s.x0) / G) + 2, int((a[:, 1].max() - s.y0) / G) + 2; X, Y = s.X[j0:j1, i0:i1], s.Y[j0:j1, i0:i1]
        if X.size: m[j0:j1, i0:i1] = Path(a).contains_points(np.c_[X.ravel(), Y.ravel()]).reshape(X.shape)
        return m

    at = lambda s, x, y: (min(s.ny - 1, int((y - s.y0) / G)), min(s.nx - 1, int((x - s.x0) / G)))
    of = lambda s, net, *refs: [k for k in s.pads if k.split(".")[0] in refs and s.pads[k][0][0] == net] or sys.exit(f"copper.py: {refs} has no pad on {net}")

    def net(s, net):
        """The net's conductances, factored once: links a to c of w siemens, one more node for each part's pad"""
        import numpy as np, scipy.sparse as sp
        from scipy.sparse.csgraph import connected_components
        if net in s.done: return s.done[net]
        m = s.masks[net]; ix = -np.ones(m.shape, int); ix[m] = np.arange(m.sum()); n = int(m.sum()); I, J, V = [], [], []

        def link(a, c, w): I.append(a); J.append(c); V.append(np.broadcast_to(np.asarray(w, float), len(a)))
        for k in range(4):
            t = T[k] + (s.bar[k] if net in MAINS else s.bar_hf[k])
            for a, c, u, v in ((ix[k][:, :-1], ix[k][:, 1:], t[:, :-1], t[:, 1:]), (ix[k][:-1], ix[k][1:], t[:-1], t[1:])): ok = (a >= 0) & (c >= 0); link(a[ok], c[ok], (2 * u * v / (u + v))[ok] / RHO)
        for vn, x, y, dr in s.d["vias"]:
            if vn != net: continue
            j, i = s.at(x, y); ks = [k for k in range(4) if ix[k, j, i] >= 0]
            for a, c in zip(ks, ks[1:]): link(ix[a, j, i:i + 1], ix[c, j, i:i + 1], math.pi * dr * 1e-3 * PLATING / (RHO * sum(STEP[a:c])))
        pads = []
        for name, ps in s.pads.items():
            if ps[0][0] != net: continue
            cs = np.concatenate([ix[k][f] for _, k, f, _ in ps])
            if len(cs): link(cs, np.full(len(cs), n + len(pads)), 2e4); pads.append(name)
        N = n + len(pads); a, c, w = map(np.concatenate, (I, J, V))
        L = sp.coo_matrix((np.r_[w, w, -w, -w], (np.r_[a, c, a, c], np.r_[a, c, c, a])), (N, N)).tocsr()
        s.done[net] = u = dict(m=np.argwhere(m), n=n, N=N, pads={p: n + i for i, p in enumerate(pads)}, a=a, c=c, w=w, L=L, lab=connected_components(L)[1], lu={})
        return u

    def drop(s, net, src, snk):
        """Volts across each link for 1 A shared evenly by the pads src and taken out evenly by snk"""
        import numpy as np
        from scipy.sparse.linalg import splu
        u = s.net(net); q = np.zeros(u["N"])
        for names, v in ((src, 1), (snk, -1)):
            for p in names: q[u["pads"][p]] += v / len(names)
        lab = {u["lab"][u["pads"][p]] for p in src + snk}
        if len(lab) != 1: raise SystemExit(f"{net}: the current has no copper path")
        l = lab.pop(); k = np.flatnonzero(u["lab"] == l)[1:]
        if l not in u["lu"]: u["lu"][l] = splu(u["L"][k][:, k].tocsc(), permc_spec="MMD_AT_PLUS_A", options=dict(SymmetricMode=True), diag_pivot_thresh=0.0)
        v = np.zeros(u["N"]); v[k] = u["lu"][l].solve(q[k]); s.volts = v; return v[u["a"]] - v[u["c"]]

    def heat(s, net, dv, gram):
        """W on each cell of each layer; dv: volts for 1 A of each current, gram: mean products of those currents"""
        import numpy as np
        u = s.net(net); dv = np.atleast_2d(dv); pw = u["w"] * np.einsum("ie,ij,je->e", dv, np.atleast_2d(gram), dv, optimize=True)
        node = np.bincount(u["a"], pw / 2, u["N"]) + np.bincount(u["c"], pw / 2, u["N"]); o = np.zeros((4, s.ny, s.nx)); o[tuple(u["m"].T)] = node[:u["n"]]; return o


def bus_currents():
    """Mean products of the currents of C5 with C6, C38 with C39, C40 with C41 at COIL, EDGE counted"""
    import numpy as np
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../tank")); keep, sys.argv = sys.argv, sys.argv[:1]
    import bus_caps as bc
    sys.argv = keep; I = bc.harmonics(COIL, math.radians(LAG)); s = np.zeros((3, 3)); lf, r = [math.log(f) for f, _ in EDGE], [x / EDGE[0][1] for _, x in EDGE]
    for k in range(1, bc.K + 1):
        f = 2e3 * k * KHZ; q = bc.share(f)[0]; v = I[k - 1] * np.array([q[0] + q[1], q[2] + q[3], q[4] + q[5]])
        s += np.interp(math.log(f), lf, r) * np.real(np.outer(v, v.conj())) / 2
    return s


BAR_PATHS = (("Q5.3", "C218.1", "sw_b"), ("Q3.2", "T1.1", "sw_a"), ("L1.3", "BR1.3", "n_filt"), ("L1.4", "BR1.2", "l_filt"))


def bar_volts(path):
    """What a meter reads along each bar's top, probe tips 1 mm from its ends, with 10 A direct current through the path"""
    import numpy as np
    d = json.load(open(path)); b = Board(d); b.bar_hf = b.bar                # direct current: a bar counts with its full thickness
    print("mV along the bar at 10 A direct current, 20 C, probe tips on the bar's top 1 mm from its ends; between the two points named, bars whole. Model: copper.py --bars. Bars of one size in one row of the board should agree with each other.")
    for a, c, net in BAR_PATHS:
        if any(k not in b.pads or b.pads[k][0][0] != net for k in (a, c)): raise SystemExit(f"copper.py: {a} or {c} is not on {net}")
        u = b.net(net); b.drop(net, [a], [c]); v = np.full((4, b.ny, b.nx), np.nan); v[tuple(u["m"].T)] = b.volts[:u["n"]]; out = []
        for n, k, x0, y0, x1, y1, t, ref in d["bars"]:
            if n != net: continue
            x, y = (x0 + x1) / 2, (y0 + y1) / 2; p, q = ((x0 + 1, y), (x1 - 1, y)) if x1 - x0 > y1 - y0 else ((x, y0 + 1), (x, y1 - 1))
            out.append((abs(v[(k, *b.at(*p))] - v[(k, *b.at(*q))]) * 1e4, ref))
        print(f"  {a} to {c} ({net}), {abs(b.volts[u['pads'][a]] - b.volts[u['pads'][c]]) * 1e4:.2f} mV in all: " + ", ".join(f"{r} {m:.2f}" for m, r in sorted(out, reverse=True)))
    return 0


def solve(path, map_file=None, board_file=None):
    import numpy as np
    b = Board(json.load(open(path))); of = b.of; A7, B7 = BANK; rows = []; q = {k: np.zeros((4, b.ny, b.nx)) for k in ("wall", "leg", "sw_a", "sw_b", "tank", "bus")}

    def path_(kind, what, net, amps, src, snk, share=1.0, ac=1.0):
        h = b.heat(net, b.drop(net, src, snk), amps ** 2 * share * ac); q[kind] += h; rows.append((what, amps, share, h.sum() / (amps ** 2 * share * ac) * 1e3, h.sum()))
    for what, net, a, c in (("live, inlet to F1", "ac_l_in", ["J1"], ["F1"]), ("neutral, inlet to L1", "ac_n_in", ["J1"], ["L1"]), ("live, F1 to K1", "l_sw", ["F1"], ["K1"]), ("live, K1 to L1", "l_f", ["K1"], ["L1"]),
                            ("live, L1 to BR1", "l_filt", ["L1"], ["BR1"]), ("neutral, L1 to BR1", "n_filt", ["L1"], ["BR1"])): path_("wall", what, net, WALL, of(net, *a), of(net, *c))
    low, high = ["R5.1"], ["R5.4"]
    for x, y, r in (("Q2", "Q3", "sw_a"), ("Q5", "Q6", "sw_b")):
        path_("leg", f"{y} to R5", "leg_ret", COIL, of("leg_ret", y), low, .5, AC_FACTOR)
        for t in (x, y): path_(r, f"{t} to {'T1' if r == 'sw_a' else 'C211 to C217'}", r, COIL, of(r, t), of(r, "T1") if r == "sw_a" else of(r, *B7), .5, AC_FACTOR)
    for what, net, a, c in (("T1 to C201 to C207", "coil_feed", ["T1"], A7), ("C201 to C207 to the coil", "coil_out", A7, ["J2"]), ("coil to C211 to C217", "coil_ret", ["J5"], B7)): path_("tank", what, net, COIL, of(net, *a), of(net, *c), 1, AC_FACTOR)
    s = bus_currents(); full = np.zeros((4, 4)); full[:3, :3] = s; dc = np.zeros((4, 4)); dc[3, 3] = WALL ** 2
    for what, net, end, share in (("bus to Q2", "bus_p", of("bus_p", "Q2"), .5), ("bus to Q5", "bus_p", of("bus_p", "Q5"), .5), ("R5 to the bus", "hv_ret", high, 1.)):
        dv = np.array([b.drop(net, of(net, *c), end) for c in (("C5", "C6"), ("C38", "C39"), ("C40", "C41"), ("BR1",))])
        ac_, dc_ = b.heat(net, dv, full * share), b.heat(net, dv, dc * share); q["bus"] += ac_; q["wall"] += dc_
        rows += [(f"{what}, C5 and C6 alone", s[0, 0] ** .5, share, b.heat(net, dv[0], 1.).sum() * 1e3, ac_.sum()), (f"{what}, rectifier", WALL, share, dc_.sum() / WALL ** 2 / share * 1e3, dc_.sum())]
    pads = lambda *r: np.any([f for n in r for k in b.pads if k == n or k.split(".")[0] == n for _, _, f, _ in b.pads[k]], 0)
    if map_file:
        import hashlib
        fixed = {"contact": (WALL ** 2 * CONTACT, pads("K1.3", "K1.4")), "fuse": (FUSE_W, pads("F1")), "fixed": (R152_W, pads("R152")), "feed": (R153_W, pads("R153")), "relay": (COIL_W, (b.X > 226) & (b.X < 253) & (b.Y > -34) & (b.Y < -3))}
        tie = np.zeros((3, b.ny, b.nx))                                     # W/K between neighbouring layers: hole walls, and solder in the holes of parts, taken as copper of half the hole
        for _, x, y, dr in b.d["vias"]: j, i = b.at(x, y); tie[:, j, i] += [390 * math.pi * dr * 1e-3 * PLATING / g for g in STEP]
        for ps in b.pads.values():
            if ps[0][3]: m = np.any([f for _, _, f, _ in ps], 0); tie += [390 * .5 * math.pi * (ps[0][3] * .5e-3) ** 2 / g / m.sum() * m for g in STEP]
        names = sorted(k for k in b.pads if not k.startswith(("TP", "FID", "H"))); who = np.zeros((b.ny, b.nx), "i2"); top = lambda k: [f for _, l, f, _ in b.pads[k] if l == 0]
        for n, k in enumerate(names, 1):
            for f in top(k): who[f] = n
        np.savez_compressed(map_file, cu=b.cu, bar=b.bar.astype("f4"), tie=tie.astype("f4"), board=b.on, grid=G * 1e-3, x0=b.x0, y0=b.y0, wall=WALL, coil=COIL, contact_ohm=CONTACT, limit=LIMIT, thick=np.array(T), pads=np.array(names), who=who,
                            sha256=hashlib.sha256(open(board_file, "rb").read()).hexdigest(), **{"q_" + k: v.astype("f4") for k, v in q.items()}, **{"w_" + k: (w * m / m.sum()).astype("f4") for k, (w, m) in fixed.items()})
        return 0
    print(f"Copper of s59 at 20 C: {WALL} A from the wall, {COIL} A in the coil, {KHZ} kHz, {LAG} degrees behind. mohm: that path alone, direct current. W: with its share of the time, {AC_FACTOR} on the coil's paths, and the bus by its harmonics")
    for what, amps, share, r, w in rows: print(f"  {what:36s}{amps:5.1f} A {100 * share:4.0f} % of the time {r:6.2f} mohm {w:5.2f} W")
    print(f"  bus: C5 and C6 bring {s[0, 0] ** .5:.1f} A, C38 and C39 {s[1, 1] ** .5:.1f}, C40 and C41 {s[2, 2] ** .5:.1f}, the added loss of high frequency counted as current; the watts beside 'C5 and C6 alone' are for all three together")
    print(f"  heat {sum(v.sum() for v in q.values()):.1f} W, about a third more once warm. By layer, top to bottom: " + ", ".join(f"{sum(v[k].sum() for v in q.values()):.1f}" for k in range(4)))
    print("Temperatures: ../enclosure/board.txt")
    return 0


if __name__ == "__main__":
    if sys.argv[1] == "--dump": dump(sys.argv[2], sys.argv[3])
    elif sys.argv[1] == "--bars": sys.exit(int(bar_volts(sys.argv[2])))
    elif sys.argv[1] == "--map": solve(sys.argv[2], sys.argv[3], sys.argv[4])
    else: sys.exit(int(solve(sys.argv[1])))
