#!/usr/bin/env python3
"""How far the deck sinks and how hard it is stressed with a heavy pot: thin-plate finite elements, about 10 s. ~/.local/share/temper/cadenv/bin/python deck_load.py [kg | foam]
foam: no pot; how far the foam under the edge lifts the deck between its screws.
The deck rests on the walls all round, free to tilt there. The pot's weight reaches it through the seat strips, evenly along the four sides of the glass.
G11 across the weave: E 17 GPa taken (sheets give 17 to 21), strength 300 MPa or more cold, half that at 150 C. The strips' own stiffness is left out. Rectangular plate elements with 12 unknowns, 5 mm."""
import math, sys
import numpy as np, scipy.sparse as sp, scipy.sparse.linalg as spl
sys.dont_write_bytecode = True
import dims as D
FOAM = "foam" in sys.argv
KG = float(sys.argv[1]) if len(sys.argv) > 1 and not FOAM else 50.0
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
if FOAM:                                                                    # the walls only push up, the screws only hold down, the foam pushes less the more it opens
    Q = D.SEAL; screw = {3 * nid(round((x - x0) / hx), round((y - y0) / hy)) for x, y in D.DECK_SCREWS}
    def on_wall(d):                                                         # mm of foam that a wall is under
        x, y = x0 + d // 3 // (ny + 1) * hx, y0 + d // 3 % (ny + 1) * hy; a, b = D.NO_LAP["left"], D.NO_LAP["rear"]
        return Q["slim"] - D.DECK_EDGE if (y < y0 + 1 and a[0] < x < a[1]) or (x > x1 - 1 and b[0] < y < b[1]) else Q["to"] - D.LAP_WALL
    rim = sorted(wall); press = {d: on_wall(d) for d in rim}; long_ = 2 * (x1 - x0 + y1 - y0) / len(rim)
    for what, free_t, firm in (("usual", Q["free"], Q["psi"][0]), ("thickest and firmest", Q["free"] + Q["tol"], Q["psi"][1])):
        psi = lambda open_: firm * np.interp(1 - (Q["deep"] + open_) / free_t, (0, 0.10, 0.25, 0.40, 0.55), (0, 0.45, 1.0, 1.65, 3.6))      # as spill.py
        lift, held = np.zeros(N), set(rim)
        for turn in range(60):
            f = np.zeros(N)
            for d in rim:
                f[d] = 6.895e-3 * float(psi(max(lift[d], 0))) * press[d] * long_
            free = np.array([d for d in used if d not in held and d not in screw]); new = np.zeros(N)
            new[free] = spl.spsolve(K[free][:, free].tocsc(), f[free]); react = K @ new - f
            now = {d for d in rim if (d in held and react[d] > 0) or (d not in held and new[d] < 0)}
            done = now == held and np.abs(new - lift).max() < 1e-3
            lift, held = lift + 0.5 * (new - lift) if turn else new, now
            if done:
                break
        top_, pull = lift[[*rim]].max(), max(-(K @ new - f)[d] for d in screw)
        ok = done and top_ <= 0.6 and pull <= 120
        print(("PASS" if ok else "FAIL") + f" the {what} foam lifts the deck's edge {top_:.2f} at most between two screws, and pulls {pull:.0f} N at most on one; 0.6 and 120 wanted. That foam is still squeezed {100 * (1 - (Q['deep'] + top_) / free_t):.0f} % there")
        if not ok:
            sys.exit(1)
    sys.exit(0)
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
