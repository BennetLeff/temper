# Shortest copper path length (any layer, through vias and plated holes) and DC resistance between two pads.
import os, sys, math, heapq, numpy as np, shapely
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from common import *
from electrothermal import solve_path, T

def geodesic(G, net, a, b, h=0.1):
    U = [layer_union(G, net, l) for l in range(4)]
    bx = [u.bounds for u in U if not u.is_empty]
    x0, y0 = min(v[0] for v in bx), min(v[1] for v in bx); x1, y1 = max(v[2] for v in bx), max(v[3] for v in bx)
    X, Y = np.meshgrid(np.arange(x0 + h / 2, x1, h), np.arange(y0 + h / 2, y1, h))
    M = np.zeros((4,) + X.shape, bool)
    for l, u in enumerate(U):
        if not u.is_empty: shapely.prepare(u); M[l] = shapely.contains_xy(u, X, Y)
    d = G["nets"][net]
    jumps = {}
    for px, py, dia in [(v[0], v[1], v[2]) for v in d["via"]] + [(p["x"], p["y"], p["drill"]) for p in d["pad"] if p["pth"] and p["drill"] > 0]:
        i, j = int((py - y0) / h), int((px - x0) / h)
        r = max(int((dia / 2 + .15) / h), 1)
        cells = [(l, ii, jj) for l in range(4) for ii in range(i - r, i + r + 1) for jj in range(j - r, j + r + 1)
                 if 0 <= ii < X.shape[0] and 0 <= jj < X.shape[1] and M[l, ii, jj]]
        for c in cells: jumps.setdefault(c, []).extend((o, max(abs(o[1] - c[1]), abs(o[2] - c[2])) * h) for o in cells if o[0] != c[0])
    def cells(ref, num):
        out = []
        for p in d["pad"]:
            if p["ref"] == ref and p["num"] == num:
                for l in p["layers"]:
                    s = M[l] & (abs(X - p["x"]) <= p["w"] / 2) & (abs(Y - p["y"]) <= p["h"] / 2)
                    out += [(l, i, j) for i, j in np.argwhere(s)]
        return out
    dst = set(cells(*b)); q = [(0.0, c) for c in cells(*a)]; best = {c: 0.0 for _, c in q}
    while q:
        L, c = heapq.heappop(q)
        if L > best[c]: continue
        if c in dst: return L
        l, i, j = c
        nxt = [((l, i + di, j + dj), h * math.hypot(di, dj)) for di in (-1, 0, 1) for dj in (-1, 0, 1) if (di or dj)] + jumps.get(c, [])
        for n, dl in nxt:
            if 0 <= n[1] < X.shape[0] and 0 <= n[2] < X.shape[1] and M[n] and L + dl < best.get(n, 1e9):
                best[n] = L + dl; heapq.heappush(q, (L + dl, n))
    return None

PAIRS = [("v24_raw", ("U26", "15"), ("C98", "1")), ("v15_ls", ("U26", "1"), ("C99", "1")),
         ("v15_ls", ("U26", "1"), ("C24", "1")), ("v15_ls", ("U26", "1"), ("C100", "1")),
         ("g_ha", ("U62", "4"), ("U1", "1")), ("g_la", ("U63", "4"), ("U1", "2")),
         ("g_hb", ("U64", "4"), ("U2", "1")), ("g_lb", ("U65", "4"), ("U2", "2")),
         ("leg_a-driver_dis", ("U22", "4"), ("U1", "5")), ("leg_b-driver_dis", ("U23", "4"), ("U2", "5"))]
if __name__ == "__main__":
    G = load(sys.argv[1])
    print("net\tfrom\tto\tpath_mm\tR_mohm_20C")
    for net, a, b in PAIRS:
        L = geodesic(G, net, a, b)
        R = solve_path(G, net, [T(*a, 1), T(*b, -1)], 0.1)[0]
        print(net, ".".join(a), ".".join(b), f"{L:.1f}", f"{R*1e3:.0f}", sep="\t")
