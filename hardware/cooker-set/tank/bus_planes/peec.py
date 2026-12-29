"""Inductance matrix of the bus copper between the bridge, C5, C6 and C38-C41 (partial elements on the grid of copper.py).  peec.py copper.json out.json"""
import json, sys, math
import numpy as np
from scipy.linalg import cho_factor, cho_solve
d = json.load(open(sys.argv[1])); h = d["h"] * 1e-3
Z = {"F.Cu": 0, "In1.Cu": .501e-3, "In2.Cu": 1.062e-3, "B.Cu": 1.563e-3}            # layer centres, off the board's stackup
T = {"F.Cu": 70e-6, "In1.Cu": 61e-6, "In2.Cu": 61e-6, "B.Cu": 70e-6}
MU = 4e-7 * math.pi; RHO = 2.1e-8                                                   # copper at about 75 C
node = {}; cells = {}
for k, c in d["cov"].items():
    n, l, i, j = k.split("|"); cells[(n, l, int(i), int(j))] = c; node[(n, l, int(i), int(j))] = len(node)
br = []                                                                              # (a, b, dir, x, y, z, R)
for (n, l, i, j), c in cells.items():
    for dr, (di, dj) in enumerate(((1, 0), (0, 1))):
        q = (n, l, i + di, j + dj)
        if q in cells: br.append((node[(n, l, i, j)], node[q], dr, i + di / 2, j + dj / 2, Z[l], RHO / T[l] / min(c, cells[q])))
print(len(node), "nodes", len(br), "branches")


def F(x, y, z):                                                                       # Hoer and Love 1965, two parallel tapes
    r = np.sqrt(x * x + y * y + z * z) + 1e-30; ln = lambda a: np.log(np.maximum(a + r, 1e-30))
    t = np.where(z > 0, x * y * z * np.arctan(x * y / (np.maximum(z, 1e-30) * r)), 0)
    return (y * y - z * z) / 2 * x * ln(x) + (x * x - z * z) / 2 * y * ln(y) - (x * x - 2 * z * z + y * y) * r / 6 - t


def pair(dx, dy, z):                                                                   # two h x h squares, centres dx, dy, z apart: integral of 1/r over both
    s = 0
    for a, wa in ((-h, 1), (0, -2), (h, 1)):
        for b, wb in ((-h, 1), (0, -2), (h, 1)): s = s + wa * wb * F(dx + a, dy + b, z)
    return s


# check against a plain sum, and the self term of a square against the known 2.973 h^3
g = (np.arange(6) + .5) / 6 * h
A, B, C_, D = np.meshgrid(g, g, g, g); chk = (1 / np.sqrt((A - B + 3 * h) ** 2 + (C_ - D + h) ** 2 + .25e-6)).mean() * h ** 4
v = float(pair(np.array(3 * h), np.array(h), .5e-3)); assert abs(v / chk - 1) < .01, (v, chk)
v0 = float(pair(np.array(0.), np.array(0.), 1e-9)); assert abs(v0 / h ** 3 - 2.9732) < .003, v0 / h ** 3
v1 = float(pair(np.array(0.), np.array(h), .5e-3)); print('self', v0 / h ** 3, 'next', v1 / h ** 3)
x = np.array([b[3] for b in br]); y = np.array([b[4] for b in br]); z = np.array([b[5] for b in br]); dr = np.array([b[2] for b in br]); R = np.array([b[6] for b in br])
N = len(br); L = np.zeros((N, N))
for q in (0, 1):
    I = np.where(dr == q)[0]
    dx, dy, dz = np.rint((x[I, None] - x[I]) * 2).astype(int), np.rint((y[I, None] - y[I]) * 2).astype(int), np.abs(z[I, None] - z[I])
    M = np.zeros(dx.shape)
    for zz in np.unique(np.round(dz, 7)):
        m = np.abs(dz - zz) < 1e-7; u, inv = np.unique(np.stack([np.abs(dx[m]), np.abs(dy[m])]), axis=1, return_inverse=True)
        M[m] = (MU / 4 / math.pi / h ** 2 * pair(u[0] * h / 2, u[1] * h / 2, zz))[inv.ravel()]      # width h of each branch, both ways
    L[np.ix_(I, I)] = M
if N < 6000: assert np.linalg.eigvalsh(L)[0] > 0
# layers of one net joined at vias and through pads: made one node
par = list(range(len(node)))
def find(a):
    while par[a] != a: a = par[a]
    return a
for k in d["via"]:
    n, i, j = k.split("|"); c = [node[(n, l, int(i), int(j))] for l in Z if (n, l, int(i), int(j)) in node]
    for q in c[1:]: par[find(c[0])] = find(q)
def pad(name, net):
    out = []
    for i, j in d["pads"][name]:
        c = [(abs(a - i) + abs(b - j), node[(n, l, a, b)]) for (n, l, a, b) in node if n == net and abs(a - i) <= 2 and abs(b - j) <= 2]
        out.append(find(min(c)[1]))
    for q in out[1:]: par[find(q)] = find(out[0])                                       # a part's two pins on one side: one node
    return find(out[0])
ports = [("bridge", [("Q2.2", "bus_p"), ("Q5.2", "bus_p")], [("R5.4", "hv_ret")])] + [(c, [(c + ".12", "bus_p")], [(c + ".34", "hv_ret")]) for c in ("C5", "C6")] + [(c, [(c + ".1", "bus_p")], [(c + ".2", "hv_ret")]) for c in ("C38", "C39", "C40", "C41")]
for _ in (0, 1): pt = [(n, find(pad(*a[0])) if len(a) == 1 else [find(pad(*q)) for q in a], find(pad(*b[0]))) for n, a, b in ports]
root = sorted({find(q) for q in range(len(node))}); ix = {r: k for k, r in enumerate(root)}
Ain = np.zeros((N, len(root)))
for k, b in enumerate(br): Ain[k, ix[find(b[0])]] += 1; Ain[k, ix[find(b[1])]] -= 1
J = np.zeros((len(root), len(pt)))
for k, (n, a, b) in enumerate(pt):
    for q in (a if isinstance(a, list) else [a]): J[ix[find(q)], k] += 1 / (len(a) if isinstance(a, list) else 1)
    J[ix[find(b)], k] -= 1
out = {}
for f in (0, 80e3):                                                                      # f = 0 not used; at 80 kHz copper's resistance matters little
    if not f: continue
    ZB = R + 0j; Zm = 1j * 2 * math.pi * f * L; Zm[np.arange(N), np.arange(N)] += R
    Y = Ain.T @ np.linalg.solve(Zm, Ain)
    # the two nets float apart: ground one node of each island
    lab = np.zeros(len(root), int) - 1; adj = np.abs(Y) > 0
    keep = np.ones(len(root), bool); gnd = []
    for (n, l, i, j), q in node.items():
        if n not in [g[0] for g in gnd] and find(q) in (find(pt[0][2]), find(pt[0][1][0])): gnd.append((n, ix[find(q)]))
    for n, g in gnd: keep[g] = False
    # cells cut off from the ports would make it singular
    from scipy.sparse.csgraph import connected_components
    gph = np.zeros((len(root), len(root)), bool)
    for b in br: gph[ix[find(b[0])], ix[find(b[1])]] = True
    _, lab = connected_components(gph, directed=False); live = {lab[g] for _, g in gnd}; keep &= np.array([q in live for q in lab])
    V = np.zeros(J.shape, complex); V[keep] = np.linalg.solve(Y[np.ix_(keep, keep)], J[keep])
    ZP = J.T @ V; out = {"f": f, "ports": [p[0] for p in pt], "L_nH": (ZP.imag / (2 * math.pi * f) * 1e9).round(3).tolist(), "R_mohm": (ZP.real * 1e3).round(4).tolist()}
json.dump(out, open(sys.argv[2], "w")); print(out["ports"]); print(np.array(out["L_nH"])); print(np.array(out["R_mohm"]))
