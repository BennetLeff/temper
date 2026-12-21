# Independent DC sheet solve plus steady-state board thermal grid, from geo.json (extract.py).
# usage: electrothermal.py geo.json solve OUT.npz [h_mm]  (temperature cases: copper_cases.py)
import os, sys, json, numpy as np, scipy.sparse as sp, scipy.sparse.linalg as sl, shapely
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from common import *

RHO20 = 1.72e-5            # ohm mm, annealed copper at 20 C
ALPHA = 0.00393
PLATING = 0.020            # mm, via and hole wall (assumed)
Z = [0.035, 0.5005, 1.0625, 1.618]
CAPS = ["C21", "C22", "C23", "C151", "C152"]
BULK = ["C5", "C6"]
FILM = ["C38", "C39", "C40", "C41"]

def pads(G, net, ref, num=None):
    r = [p for p in G["nets"][net]["pad"] if p["ref"] == ref and (num is None or p["num"] == num)]
    if not r: raise SystemExit(f"no pad {ref}.{num} on {net}")
    return r

def T(ref, num, amps):          # terminal: (ref, pad number or None, current into the copper)
    return (ref, num, amps)

def paths(G):
    """name -> (net, terminals, group). Current 1.0 means one unit of that group's RMS current."""
    five = lambda s: [T(c, None, s / 5) for c in CAPS]
    out = {
        "coil_feed": ("coil_feed", [T("T1", "2", 1), T("J2", "1", -1)], "coil"),
        "res_a":     ("res_a", five(1) + [T("J5", "1", -1)], "coil"),
        "sw_a_S1":   ("sw_a", [T("Q2", "3", 1), T("T1", "1", -1)], "S1"),
        "sw_a_S2":   ("sw_a", [T("T1", "1", 1), T("Q3", "2", -1)], "S2"),
        "sw_b_S1":   ("sw_b", five(1) + [T("Q6", "2", -1)], "S1"),
        "sw_b_S2":   ("sw_b", [T("Q5", "3", 1)] + five(-1), "S2"),
        "leg_S1":    ("leg_ret", [T("Q6", "3", 1), T("R5", "1", -1)], "S1"),
        "leg_S2":    ("leg_ret", [T("Q3", "3", 1), T("R5", "1", -1)], "S2"),
    }
    for tag, caps in (("bulk", BULK), ("film", FILM)):
        n = len(caps)
        out[f"busp_S1_{tag}"] = ("bus_p", [T(c, None, 1 / n) for c in caps] + [T("Q2", "2", -1)], "bus_" + tag)
        out[f"busp_S2_{tag}"] = ("bus_p", [T(c, None, 1 / n) for c in caps] + [T("Q5", "2", -1)], "bus_" + tag)
        out[f"hvret_{tag}"] = ("hv_ret", [T("R5", "4", 1)] + [T(c, None, -1 / n) for c in caps], "hv_" + tag)
    # line-frequency (average) part of the bus current arrives from the rectifier links J8 / J10
    out["busp_S1_dc"] = ("bus_p", [T("J8", "1", 1), T("Q2", "2", -1)], "bus_dc")
    out["busp_S2_dc"] = ("bus_p", [T("J8", "1", 1), T("Q5", "2", -1)], "bus_dc")
    out["hvret_dc"] = ("hv_ret", [T("R5", "4", 1), T("J10", "1", -1)], "hv_dc")
    for name, net, a, b in (("ac_l_in", "ac_l_in", ("J1", "1"), ("F1", "1")), ("l_f", "l_f", ("F1", "2"), ("L1", "1")),
                            ("ac_n_in", "ac_n_in", ("J1", "2"), ("L1", "2")), ("l_filt", "l_filt", ("L1", "4"), ("J14", "1")),
                            ("n_filt", "n_filt", ("L1", "3"), ("BR1", "3")), ("bridge_feed", "bridge_feed", ("J13", "1"), ("BR1", "2")),
                            ("rect_p", "rect_p", ("BR1", "1"), ("J7", "1")), ("rect_n", "rect_n", ("BR1", "4"), ("J9", "1"))):
        out[name] = (net, [T(*a, 1), T(*b, -1)], "input")
    return out

def solve_path(G, net, terms, h):
    U = [layer_union(G, net, l) for l in range(4)]
    bx = [u.bounds for u in U if not u.is_empty]
    x0 = min(b[0] for b in bx); y0 = min(b[1] for b in bx); x1 = max(b[2] for b in bx); y1 = max(b[3] for b in bx)
    xs = np.arange(x0 + h / 2, x1, h); ys = np.arange(y0 + h / 2, y1, h)
    X, Y = np.meshgrid(xs, ys)
    M = np.zeros((4,) + X.shape, bool)
    for l, u in enumerate(U):
        if not u.is_empty:
            shapely.prepare(u); M[l] = shapely.contains_xy(u, X, Y)
    idx = -np.ones(M.shape, int); n = int(M.sum()); idx[M] = np.arange(n)
    R, C, V, edges = [], [], [], []
    def add(i, j, g):
        R.extend([i, j, i, j]); C.extend([i, j, j, i]); V.extend([g, g, -g, -g])
    for l in range(4):
        gs = TH[l] / RHO20
        for ax in (0, 1):
            a = [slice(None), slice(None)]; b = [slice(None), slice(None)]
            a[ax] = slice(None, -1); b[ax] = slice(1, None); a, b = tuple(a), tuple(b)
            m = M[l][a] & M[l][b]
            i, j = idx[l][a][m], idx[l][b][m]
            add(i, j, np.full(len(i), gs))
            edges.append((l, i, j, gs, (X[a][m] + X[b][m]) / 2, (Y[a][m] + Y[b][m]) / 2, ax))
    extra = n
    def cells(px, py, l, rad=None, box=None):
        if box: s = M[l] & (abs(X - px) <= max(box[0] / 2, h / 2)) & (abs(Y - py) <= max(box[1] / 2, h / 2))
        else:   s = M[l] & ((X - px) ** 2 + (Y - py) ** 2 <= rad ** 2)
        return idx[l][s]
    # barrels: vias and plated holes join the layers that have copper at that spot
    barrels = [(v[0], v[1], v[2]) for v in G["nets"][net]["via"]]
    barrels += [(p["x"], p["y"], p["drill"]) for p in G["nets"][net]["pad"] if p["pth"] and p["drill"] > 0]
    for px, py, d in barrels:
        ring = [cells(px, py, l, rad=d / 2 + max(0.25, h)) for l in range(4)]
        hub = []
        for l in range(4):
            if len(ring[l]):
                hub.append((l, extra)); add(ring[l], np.full(len(ring[l]), extra), np.full(len(ring[l]), 2000.0)); extra += 1
        for (l0, a0), (l1, a1) in zip(hub, hub[1:]):
            g = np.pi * d * PLATING / (RHO20 * (Z[l1] - Z[l0]))
            add(np.array([a0]), np.array([a1]), np.array([g]))
    # terminals: each component pin group is one equipotential node with a prescribed current
    inj = {}
    for ref, num, amps in terms:
        node = extra; extra += 1
        tied = 0
        for p in pads(G, net, ref, num):
            for l in p["layers"]:
                c = cells(p["x"], p["y"], l, box=(p["w"], p["h"]))
                if len(c): add(c, np.full(len(c), node), np.full(len(c), 2000.0)); tied += len(c)
        if not tied: raise SystemExit(f"terminal {ref}.{num} on {net} touches no copper cell")
        inj[node] = amps
    R = np.concatenate([np.atleast_1d(v) for v in R]); C = np.concatenate([np.atleast_1d(v) for v in C]); V = np.concatenate([np.atleast_1d(v) for v in V])
    A = sp.csr_matrix((V, (R, C)), shape=(extra, extra))
    _, lab = sp.csgraph.connected_components(A, directed=False)
    main = lab[next(iter(inj))]
    if any(lab[k] != main for k in inj): raise SystemExit(f"{net}: terminals not connected")
    ground = next(iter(inj))
    keep = np.where((lab == main) & (np.arange(extra) != ground))[0]
    b = np.zeros(extra)
    for k, a in inj.items(): b[k] += a
    v = np.zeros(extra); v[keep] = sl.spsolve(A[keep][:, keep].tocsc(), b[keep])
    Rsum = float(v @ b)                              # ohm at 20 C, total P for 1 unit current
    assert abs(sum(inj.values())) < 1e-9
    heat = np.zeros((190, 290)); peak = []
    J = np.zeros(M.shape)
    for l, i, j, g, ex, ey, ax in edges:
        p = g * (v[i] - v[j]) ** 2
        np.add.at(heat, (np.clip(ey.astype(int), 0, 189), np.clip(ex.astype(int), 0, 289)), p)
    return Rsum, heat, float(heat.sum())

def do_solve(G, out, h):
    res = {}
    for name, (net, terms, grp) in paths(G).items():
        R, heat, tot = solve_path(G, net, terms, h)
        res[name] = heat; res["R_" + name] = R
        print(f"{name}\t{net}\tR20_mOhm={R*1e3:.4f}\tsheet_fraction={tot/R:.3f}", flush=True)
    np.savez_compressed(out, **res)

# ---------------- thermal ----------------
# AC/DC resistance multipliers (acfactor.py): tank conductors at 35-60 kHz, bus ripple at 2f
F_TANK, F_RIPPLE = 1.30, 1.80
# line frequency conductors and the average bus current: 1.0.
PARTS = {  # watts into the board, bounds, assumed (see README)
    "R5": 1.0, "L1": 2.0, "F1": 1.2, "T1": 0.8, "J2": 0.3, "J5": 0.3, "J7": 0.15, "J8": 0.15, "J9": 0.15, "J10": 0.15,
    "J13": 0.15, "J14": 0.15, "C21": 0.15, "C22": 0.15, "C23": 0.15, "C151": 0.15, "C152": 0.15, "C5": 0.2, "C6": 0.2,
    "C12": 0.1, "C13": 0.1, "C19": 0.1, "C20": 0.1, "R10": 0.15, "R12": 0.15, "R18": 0.15, "R20": 0.15,
    "PS1": 1.0, "PS2": 1.5, "U26": 0.6, "U41": 0.5, "U42": 0.5, "U1": 0.4, "U2": 0.4,
    "R22": .02, "R26": .02, "R159": .02,
}

def laminate(G):
    ys, xs = np.mgrid[0:190, 0:290] + 0.5
    kt = np.full((190, 290), 0.35e-3 * 1.55)          # FR4 in plane, W/K (k=0.35 W/mK x 1.55 mm)
    for l in range(4):
        cov = np.zeros((190, 290))
        us = [layer_union(G, n, l) for n in G["nets"]]
        u = shapely.unary_union([x for x in us if not x.is_empty])
        shapely.prepare(u)
        for dx in (-.25, .25):
            for dy in (-.25, .25):
                cov += shapely.contains_xy(u, xs + dx, ys + dy)
        kt += cov / 4 * TH[l] * 1e-3 * 385.0
    return kt

DC_FRAC = 0.9      # line-modulated average bus current as a fraction of line rms current (rectified average)
def currents(name, It, Iin):
    """(amps_rms, loss weight, AC factor) for a path"""
    if name.startswith("sw_a") or name.startswith("sw_b") or name.startswith("leg_"):
        return It, 0.5, F_TANK
    if name in ("coil_feed", "res_a"): return It, 1.0, F_TANK
    if name.startswith(("busp", "hvret")):
        dc = DC_FRAC * min(Iin, It); ac = max(It * It - dc * dc, 0) ** 0.5
        w = 0.5 if name.startswith("busp") else 1.0
        return (dc, w, 1.0) if name.endswith("_dc") else (ac, w, F_RIPPLE)
    return Iin, 1.0, 1.0

class Board:
    def __init__(self, G, maps):
        self.G = G; self.maps = maps; self.kt = laminate(G)
        kt = self.kt; N = 190 * 290; ix = np.arange(N).reshape(190, 290)
        gx = 2 * kt[:, 1:] * kt[:, :-1] / (kt[:, 1:] + kt[:, :-1]); gy = 2 * kt[1:] * kt[:-1] / (kt[1:] + kt[:-1])
        r = np.r_[ix[:, 1:].ravel(), ix[1:].ravel()]; c = np.r_[ix[:, :-1].ravel(), ix[:-1].ravel()]; g = np.r_[gx.ravel(), gy.ravel()]
        self.A = sp.coo_matrix((np.r_[-g, -g, g, g], (np.r_[r, c, r, c], np.r_[c, r, r, c])), (N, N)).tocsc()
        self.F = {f["ref"]: f for f in G["fps"]}

    def parts_map(self, It, Iin, scale):
        q = np.zeros((190, 290))
        for ref, w in PARTS.items():
            if ref == "R5": w = max(It ** 2 * 1e-3 * 1.02, 0)
            if ref in ("L1", "F1"): w = w * (Iin / 15.0) ** 2
            f = self.F[ref]
            x0, y0, x1, y1 = f["court"].get("F", f["bbox"])
            xa, xb = max(int(x0), 0), min(int(x1) + 1, 290); ya, yb = max(int(y0), 0), min(int(y1) + 1, 190)
            q[ya:yb, xa:xb] += scale * w / ((xb - xa) * (yb - ya))
        return q

    def joule(self, It, Iin, supply, ac=True):
        """20 C copper loss map in W for the case. supply: which capacitors source the bus loop"""
        P = np.zeros((190, 290)); parts = {}
        for name in paths(self.G):
            if name.startswith(("busp", "hvret")) and not name.endswith((supply, "_dc")): continue
            I, wt, f = currents(name, It, Iin)
            m = self.maps[name] * (I ** 2) * wt * (f if ac else 1.0)
            P += m; parts[name] = float(m.sum())
        return P, parts

    def solve(self, It, Iin, h, supply="bulk", part_scale=1.0, ac=True, amb=40.0):
        """h: combined convection+radiation W/m2K on each face. Returns board temperature map (C)."""
        P, parts = self.joule(It, Iin, supply, ac)
        hc = 2 * h * 1e-6                     # W/K per 1 mm cell, both faces
        src = P.ravel() * (1 + ALPHA * (amb - 20)) + self.parts_map(It, Iin, part_scale).ravel()
        D = sp.diags(hc - ALPHA * P.ravel())
        T = sl.spsolve((self.A + D).tocsc(), src)
        if T.min() < -1: return None, parts     # thermal runaway
        Tm = T.reshape(190, 290)
        hot = {k: float((self.maps[k] * currents(k, It, Iin)[0] ** 2 * currents(k, It, Iin)[1] * (currents(k, It, Iin)[2] if ac else 1) * (1 + ALPHA * (Tm + amb - 20))).sum()) for k in parts}
        return Tm + amb, hot

if __name__ == "__main__":
    G = load(sys.argv[1])
    if sys.argv[2] == "solve":
        do_solve(G, sys.argv[3], float(sys.argv[4]) if len(sys.argv) > 4 else 0.25)
