"""DC resistance, narrowest passage and winding-to-winding gap of the choke output paths.
argv: json from power_dump.py. Needs numpy, scipy, shapely (system python).
Adapted from the audit's sheet solve: 0.2 mm grid, four layers joined by plated barrels.
Copper 70/61/61/70 um and 100 C resistivity as there. The absolute values are estimates; compare
boards with them. "passage" is the widest disc that can travel through copper from one terminal to
the other; "at L1" is the same from the choke pad to anywhere left of x = 215 mm, where each path
leaves the choke."""

import json
import sys

import numpy as np
import scipy.ndimage as nd
import scipy.sparse as sp
import scipy.sparse.linalg as sl
import shapely
from shapely.geometry import Polygon
from shapely.ops import unary_union

G = json.load(open(sys.argv[1]))
PATHS = [("l_filt", "L1.4", "J14.1"), ("n_filt", "L1.3", "BR1.3")]
T = [0.070, 0.061, 0.061, 0.070]
RHO = 1.72e-5 * 1.31  # ohm mm at about 100 C
H = 0.2


def union(net, layer):
    return unary_union([Polygon(o, hs).buffer(0) for o, hs in G[net]["poly"][layer]])


def solve(net, a, b):
    g = G[net]
    shapes = [union(net, layer) for layer in range(4)]
    box = unary_union(shapes).bounds
    xs = np.arange(box[0] + H / 2, box[2], H)
    ys = np.arange(box[1] + H / 2, box[3], H)
    X, Y = np.meshgrid(xs, ys)
    M = []
    for s in shapes:
        shapely.prepare(s)
        M.append(shapely.contains_xy(s, X, Y))
    M = np.array(M)
    idx = -np.ones(M.shape, int)
    idx[M] = np.arange(M.sum())
    n = M.sum()
    rows, cols, vals, barrels = [], [], [], []

    def add(i, j, conductance):
        rows.append(np.concatenate([i, j, i, j]))
        cols.append(np.concatenate([i, j, j, i]))
        vals.append(np.concatenate([conductance, conductance, -conductance, -conductance]))

    for layer in range(4):
        for s0, s1 in (
            ((slice(None), slice(None, -1)), (slice(None), slice(1, None))),
            ((slice(None, -1), slice(None)), (slice(1, None), slice(None))),
        ):
            m = M[layer][s0] & M[layer][s1]
            add(idx[layer][s0][m], idx[layer][s1][m], np.full(m.sum(), T[layer] / RHO))

    def barrel(x, y, d):
        r = max(d / 2, 0.15) + 0.1
        cells = [idx[layer][M[layer] & ((X - x) ** 2 + (Y - y) ** 2 <= r * r)] for layer in range(4)]
        barrels.append((x, y, r))
        area = np.pi * d * 0.02
        dz = [0.4355, 0.5, 0.4355]
        for layer in range(3):
            u, v = cells[layer], cells[layer + 1]
            if len(u) and len(v):
                m = max(len(u), len(v))
                add(np.resize(u, m), np.resize(v, m), np.full(m, area / (RHO * dz[layer]) / m))

    for x, y, d in g["via"]:
        barrel(x, y, d)
    for pads in g["pad"].values():
        for x, y, d, _, _ in pads:
            if d > 0:
                barrel(x, y, d)

    def terminal(key):
        masks = np.zeros(M.shape, bool)
        for x, y, d, w, h in g["pad"][key]:
            if d > 0:
                # Capped so that a change of hole size cannot move the terminal, and so the result.
                masks |= M & ((X - x) ** 2 + (Y - y) ** 2 <= min(d / 2 + 0.2, 1.45) ** 2)
            else:
                masks[0] |= M[0] & (abs(X - x) <= w / 2) & (abs(Y - y) <= h / 2)
        return masks

    ta, tb = terminal(a), terminal(b)
    A, B = idx[ta], idx[tb]
    L = sp.csr_matrix((np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))), shape=(n, n))
    _, label = sp.csgraph.connected_components(L, directed=False)
    assert label[A[0]] == label[B[0]], f"{net}: not connected"
    v = np.zeros(n)
    v[A] = 1
    fixed = np.zeros(n, bool)
    fixed[A] = fixed[B] = True
    free = np.where((label == label[A[0]]) & ~fixed)[0]
    v[free] = sl.spsolve(L[free][:, free].tocsc(), -L[free] @ v)
    resistance = 1 / (L @ v)[A].sum()

    # Narrowest passage: shrink the copper by r and ask whether the terminals stay joined.
    distance = [nd.distance_transform_edt(np.pad(m, 1))[1:-1, 1:-1] * H for m in M]

    def joined(r, tb):
        keep = [(distance[k] > r) | ta[k] | tb[k] for k in range(4)]
        labels, offset = [], 0
        for k in range(4):
            lab, count = nd.label(keep[k])
            labels.append(np.where(lab > 0, lab + offset, 0))
            offset += count
        parent = list(range(offset + 1))

        def find(i):
            while parent[i] != i:
                parent[i] = parent[parent[i]]
                i = parent[i]
            return i

        for x, y, br in barrels:
            disc = (X - x) ** 2 + (Y - y) ** 2 <= br * br
            here = [int(i) for k in range(4) for i in np.unique(labels[k][disc]) if i]
            for i in here[1:]:
                parent[find(i)] = find(here[0])
        roots = lambda t: {find(int(i)) for k in range(4) for i in np.unique(labels[k][t[k]]) if i}
        return bool(roots(ta) & roots(tb))

    def widest(target):
        low, high = 0.0, 30.0
        while high - low > 0.05:
            mid = (low + high) / 2
            low, high = (mid, high) if joined(mid, target) else (low, mid)
        return 2 * low

    return resistance * 1e3, widest(tb), widest(M & (X < 215))


for net, a, b in PATHS:
    r, width, local = solve(net, a, b)
    print(f"{net}\t{a}->{b}\tR {r:.3f} mohm\tpassage {width:.1f} mm\tat L1 {local:.1f} mm")
gap = min(
    union(one, layer).distance(union(two, layer))
    for one in ("l_f", "l_filt")
    for two in ("ac_n_in", "n_filt")
    for layer in range(4)
    if G[one]["poly"][layer] and G[two]["poly"][layer]
)
print(f"windings\tsmallest same-layer copper gap, {{l_f,l_filt}} to {{ac_n_in,n_filt}}, whole board: {gap:.3f} mm")
