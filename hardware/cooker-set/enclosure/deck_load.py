#!/usr/bin/env python3
"""How far the deck sinks and how hard it is stressed with a heavy pot: thin-plate finite elements, about 10 s. ~/.local/share/temper/cadenv/bin/python deck_load.py [kg]
The deck rests on the walls all round, free to tilt there. The pot's weight reaches it through the seat strips, evenly along the four sides of the glass.
G11 across the weave: E 17 GPa taken (sheets give 17 to 21), strength 300 MPa or more cold, half that at 150 C. The strips' own stiffness is left out. Rectangular plate elements with 12 unknowns, 5 mm."""
import math, sys
import numpy as np, scipy.sparse as sp, scipy.sparse.linalg as spl
sys.dont_write_bytecode = True
import dims as D
KG = float(sys.argv[1]) if len(sys.argv) > 1 else 50.0
E, NU, T, H = 17000.0, 0.14, D.DT, 5.0
x0, x1, y0, y1 = D.OUT
nx, ny = round((x1 - x0) / H), round((y1 - y0) / H)
hx, hy = (x1 - x0) / nx, (y1 - y0) / ny
inside = lambda b, x, y: b[0] < x < b[1] and b[2] < y < b[3]
Db = E * T ** 3 / 12 / (1 - NU ** 2)
DM = Db * np.array([[1, NU, 0], [NU, 1, 0], [0, 0, (1 - NU) / 2]])
P = [(0, 0), (1, 0), (0, 1), (2, 0), (1, 1), (0, 2), (3, 0), (2, 1), (1, 2), (0, 3), (3, 1), (1, 3)]
a, b = hx / 2, hy / 2
mono = lambda x, y, dx, dy: [(math.perm(p, dx) * x ** max(p - dx, 0) if p >= dx else 0) * (math.perm(q, dy) * y ** max(q - dy, 0) if q >= dy else 0) for p, q in P]
A = np.array([r for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)) for r in (mono(sx * a, sy * b, 0, 0), mono(sx * a, sy * b, 1, 0), mono(sx * a, sy * b, 0, 1))], float)
Ai = np.linalg.inv(A)
BB = lambda x, y: -np.array([mono(x, y, 2, 0), mono(x, y, 0, 2), [2 * v for v in mono(x, y, 1, 1)]], float) @ Ai
g = math.sqrt(0.6)
Ke = sum(wx * wy * a * b * BB(gx * a, gy * b).T @ DM @ BB(gx * a, gy * b) for gx, wx in ((-g, 5 / 9), (0, 8 / 9), (g, 5 / 9)) for gy, wy in ((-g, 5 / 9), (0, 8 / 9), (g, 5 / 9)))
nid = lambda i, j: i * (ny + 1) + j
els, thin = [], []
for i in range(nx):
    for j in range(ny):
        x, y = x0 + (i + 0.5) * hx, y0 + (j + 0.5) * hy
        if inside(D.OPENING, x, y) or inside(D.WINDOW, x, y):
            continue
        t = D.WEB if inside(D.TAB_POCKET, x, y) else T - D.LENS_T - 0.2 if inside(D.LENS, x, y) else T
        els.append((i, j)); thin.append((t / T) ** 3)
rows, cols, vals = [], [], []
for (i, j), k in zip(els, thin):
    n = [nid(i, j), nid(i + 1, j), nid(i + 1, j + 1), nid(i, j + 1)]
    d = [3 * q + r for q in n for r in range(3)]
    for p in range(12):
        rows += [d[p]] * 12; cols += d; vals += list(Ke[p] * k)
N = 3 * (nx + 1) * (ny + 1)
K = sp.csr_matrix((vals, (rows, cols)), shape=(N, N))
used = np.unique(rows)
wall = {3 * nid(i, j) for i in range(nx + 1) for j in range(ny + 1) if min(i * hx, (nx - i) * hx, j * hy, (ny - j) * hy) < 4.8 and min(i, nx - i, j, ny - j) == 0}
free = np.array([d for d in used if d not in wall])
f = np.zeros(N)
o = D.OPENING
edge = [(i, j) for i in range(nx + 1) for j in range(ny + 1) for x, y in [(x0 + i * hx, y0 + j * hy)]
        if o[0] - 6 < x < o[1] + 6 and o[2] - 6 < y < o[3] + 6 and not inside((o[0] - 0.5, o[1] + 0.5, o[2] - 0.5, o[3] + 0.5), x, y) and 3 * nid(i, j) in set(free)]
for i, j in edge:
    f[3 * nid(i, j)] = KG * 9.81 / len(edge)
u = np.zeros(N)
u[free] = spl.spsolve(K[free][:, free].tocsc(), f[free])
sag = u[::3].max()
s = 0
for (i, j), k in zip(els, thin):
    n = [nid(i, j), nid(i + 1, j), nid(i + 1, j + 1), nid(i, j + 1)]
    m = DM @ BB(0, 0) @ u[[3 * q + r for q in n for r in range(3)]] * k
    s = max(s, np.abs(m[:2]).max() * 6 / (T * k ** (1 / 3)) ** 2)
print(f"{KG:.0f} kg on the glass: the deck sinks {sag:.2f} mm at most and is stressed {s:.0f} MPa")
ok = sag <= 1.0 * KG / 15 and s <= 50
print(("PASS" if ok else "FAIL") + " sinks no more than 1 mm for 15 kg, 50 MPa at most (a third of what is left at 150 C)")
sys.exit(0 if ok else 1)
