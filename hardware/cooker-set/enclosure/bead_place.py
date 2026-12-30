#!/usr/bin/env python3
"""What the air bead reads where dims.py puts it (AIR_BEAD): 12 mm outside the power board's left edge, in the air that leaves the gap under relay K1. board.py takes the air past K1 as the inlet's plus twice the board's
whole rise, everywhere behind the lane. Here the heat is carried along the solved flow of the gap instead (air.py), with board.py's copper and h, so the air has its own temperature at each place of the edge.
The openings are closed step by step, the fan keeps its speed. Nothing here is measured. Not in it: K1's body warming the air over the board; what air of the box the jet draws in on its last 12 mm (a jet 10 thick keeps its middle for about 50); the fan blowing backwards.
LIMITS are the program's (firmware/components/control/board_watch.h, R2). Run: ~/.local/share/temper/cadenv/bin/python -B bead_place.py > bead_place.txt"""
import json, math, os
import numpy as np, scipy.sparse as sp
from scipy.sparse.linalg import spsolve
import air, board as B, dims as D
WARN, FULL, NONE, STOP = 52.0, 52.0, 62.0, 65.0
g = json.load(open(os.path.join(B.HERE, "cut/frame.json")))["AIR"]
RC = air.RHO * air.CP


def solve(inlet, q, wall, coil, mohm):
    """Copper, and the gap's air: heat goes in from the copper over it by h, and on with the flow."""
    x, y, v = air.gap_flow(q["under"], q["lane"]); x, y, vx, vy, out, ways, src, on = air.GAPS["field"]
    k, d = (q["under"] + q["lane"]) / 0.0101, (x[0, 1] - x[0, 0]) * 1e-3
    fx, fy, inn = vx * k * air.GAP * d * RC, vy * k * air.GAP * d * RC, src * k * RC
    warm = B.BOARD_W * (0.15 + 0.85 * (coil / 28) ** 2) / (RC * (q["lane"] + q["under"] + q["over"])) / 2
    hu = B.under_h(q); hu[B.LANE] = air.lane(q["lane"])[1]        # h for the gap's air; radiation goes to the base
    ho = np.where(B.RELAY, 0, air.over(q["over"])[1] + B.RAD); far = np.full(ho.shape, inlet + 2 * warm)
    ids = -np.ones(on.shape, int); ids[on] = np.arange(on.sum()); n = on.sum()
    cell = lambda a, a0, b, top: np.clip(((a - a0) / b).round().astype(int), 0, top)
    bi, bj = cell(x[0], B.X[0, 0], 1e3 * B.G, B.NX - 1), cell(y[:, 0], B.Y[0, 0], 1e3 * B.G, B.NY - 1)
    ai, aj = cell(B.X[0], x[0, 0], 1e3 * d, on.shape[1] - 1), cell(B.Y[:, 0], y[0, 0], 1e3 * d, on.shape[0] - 1)
    under = np.full(B.X.shape, inlet + warm); under[B.PAST] = inlet + 4 * warm
    for _ in range(4):
        t = B.solve((hu + B.RAD, ho), ((hu * under + B.RAD * far) / (hu + B.RAD), far), B.heat_map(wall, coil, mohm, room=inlet + warm))
        tb = np.where(np.isnan(t), inlet + 2 * warm, t)[np.ix_(bj, bi)]; w = hu[np.ix_(bj, bi)] * d * d
        I, J, V, dia = [], [], [], inn + w
        for a, b, f, m in ((ids[:, :-1], ids[:, 1:], fx, on[:, :-1] & on[:, 1:]), (ids[:-1], ids[1:], fy, on[:-1] & on[1:])):
            p, r, f = a[m], b[m], f[m]; I += [r, p]; J += [p, r]; V += [-np.maximum(f, 0), -np.maximum(-f, 0)]
            np.add.at(dia.ravel(), np.flatnonzero(on)[r], np.maximum(f, 0)); np.add.at(dia.ravel(), np.flatnonzero(on)[p], np.maximum(-f, 0))
        air_ = np.full(on.shape, np.nan)
        air_[on] = spsolve((sp.coo_matrix((np.concatenate(V), (np.concatenate(I), np.concatenate(J))), (n, n)) + sp.diags(dia[on])).tocsc(), (inn * inlet + w * tb)[on])
        under = air_[np.ix_(aj, ai)]; under = np.where(np.isnan(under), inlet + 2 * warm, under)
    return t, air_, x, y, out * k, ways, inlet + 4 * warm


memo = {}


def case(room, o, p, mohm):
    if (room, o, p, mohm) not in memo:
        q = air.right_fan(g, 0.35 + 0.65 * p, openings=o)[1]
        t, a, x, y, out, ways, taken = solve(room + 5, q, 15 * p ** 0.5, 28 * p ** 0.5, mohm)
        i = np.argmin(abs(x[0] - D.AIR_BEAD["tip"][0]))
        memo[room, o, p, mohm] = dict(bead=float(a[0, i]), v=float(out[0, i]), taken=taken, top=float(np.nanmax(t)), k18=float(np.nanmean(t[B.UNDER])), filed=B.peak(room + 5, q, wall=15 * p ** 0.5, coil=28 * p ** 0.5, mohm=mohm), a=a, x=x, y=y, ways=ways)
    return memo[room, o, p, mohm]


if __name__ == "__main__":
    tip = D.AIR_BEAD["tip"]
    c = case(35.0, 1.0, 1.0, 5.0)
    print(f"Bead at x {tip[0]:.1f}, y {tip[1]:.1f}, {tip[2]:.0f} over the base: {-36.5 - tip[1]:.0f} mm outside the board's left edge, middle of the 10 mm gap. 35 C kitchen, 5 more for air coming round, 15 A and 28 A")
    print("Air leaving the gap, C: left edge " + ", ".join(f"x {c['x'][0, i]:.0f}: {c['a'][0, i]:.1f}" for i in range(c["x"].shape[1]) if c["ways"][0, i] and i % 4 == 0))
    print("                         rear edge " + ", ".join(f"y {c['y'][j, 0]:.0f}: {c['a'][j, -1]:.1f}" for j in range(0, 60, 6)))
    r, k_, nu = 2 * D.AIR_BEAD["r"] * 1e-3, 0.027, 1.7e-5
    h = 0.683 * (c["v"] * r / nu) ** 0.466 * 0.7 ** (1 / 3) * k_ / r
    print(f"The air passes it at {c['v']:.1f} m/s. In its double sleeve, {1e3 * r:.0f} across, it follows in about {1100 * 2000 * r / 4 / h:.0f} s (63 %; plastic taken as 1100 kg/m3 and 2000 J/kgK)")
    cap = lambda t: min(1.0, max(0.0, (NONE - t) / (NONE - FULL)))
    print(f"\nLimits: warning {WARN:.0f}, less power from {FULL:.0f}, none at {NONE:.0f}, stop {STOP:.0f} C. taken: what board.py and air_bead.py take. Copper: hottest, this sum and board.py's; K18: under the relay's thermostat, which opens at 95 to 105")
    print("kitchen openings |  K1's contact 5 mohm: bead taken  copper  K18 | 10 mohm: bead  copper  K18 | 10 mohm with the program's limit: power, bead, copper")
    for room in (35.0, 40.0):
        for o in (1.0, 0.5, 0.35, 0.25, 0.18, 0.13, 0.09, 0.06, 0.04):
            a, b = case(room, o, 1.0, 5.0), case(room, o, 1.0, 10.0)
            lo, hi = 0.0, 1.0
            if cap(b["bead"]) < 1:
                for _ in range(6):
                    m = (lo + hi) / 2; lo, hi = (m, hi) if cap(case(room, o, m, 10.0)["bead"]) >= m else (lo, m)
            e = case(room, o, hi, 10.0)
            print(f"   {room:.0f}     {o:4.2f}   | {a['bead']:12.1f} {a['taken']:5.1f} {a['top']:4.0f} {a['filed']:4.0f} {a['k18']:4.0f}      | {b['bead']:9.1f} {b['top']:4.0f} {b['filed']:4.0f} {b['k18']:4.0f} | {100 * hi:3.0f} % {e['bead']:5.1f} {e['top']:4.0f} {e['filed']:4.0f}", flush=True)
