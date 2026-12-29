#!/usr/bin/env python3
"""Hottest copper on the power board s59 in this box's own air. Heat and copper come from ../power-s59/copper.py (board_heat.npz holds them, with the board file's
SHA-256); the air from air.py. The air under the board is solved as a flow in
its 10 mm gap (air.py), so relay K1's corner gets its own h. Nothing here is measured.
Run: ~/.local/share/temper/cadenv/bin/python -B board.py > board.txt    (layout.py reads the last lines; corners.py uses peak())"""
import hashlib, os, re, sys
import numpy as np, scipy.sparse as sp
from scipy.sparse.linalg import LinearOperator, cg, splu
import air
HERE = os.path.dirname(os.path.abspath(__file__))
M = np.load(os.path.join(HERE, "board_heat.npz"))
SLOW, CUT = 0.9, 26.5                                   # asked of the firmware (OPEN.md, H35): a fan under this share of its order, so many A in the coil at most
LIMIT, CONTACT = float(M["limit"]), 1e3 * float(M["contact_ohm"])          # C; mohm, assumed for K1
EVEN_H, EVEN_AIR = 29.0, 50.0                           # copper.py's
BOARD_W = 45.0                                          # as layout.py, at 28 A
CHOKE_W = 1.35                                          # L1 (B82726S2203A020) at 15 A: 4.5 mohm a winding, two of them, 2.0 W cold and 2.7 hot; half taken to leave by its four pads. A guess
G = float(M["grid"])                                    # m
KT, ON = M["kt"].astype(float), M["board"]
NY, NX = ON.shape
X, Y = np.meshgrid(float(M["x0"]) + (np.arange(NX) + 0.5) * G * 1e3, float(M["y0"]) + (np.arange(NY) + 0.5) * G * 1e3)
ID = -np.ones((NY, NX), int); ID[ON] = np.arange(ON.sum())
LANE = (X > 0) & (X < 1e3 * air.LANE_L) & (Y > 1.2) & (Y < 24.2)
PAST = (X >= 1e3 * air.LANE_L) & (Y < 27.5)             # behind the lane, and the rear strip: its air is the lane's, warmer
RELAY = (X > 226) & (X < 253) & (Y > -34) & (Y < -3)    # K1 stands on it: nothing leaves by the top there
RAD = 5.0                                               # W/m2K by radiation from each open face: solder mask 0.9 to the lining and the base, which warm up; 7 to a cold wall
CLIPS_W = 0.5                                           # F1's two clips at 15 A, by their four pins. A guess
ROUGH = 0.8                                             # off the h of the solved flow: pins and parts in the way
near = lambda spots: sum((np.hypot(X - x, Y - y) < 2.0).astype(float) for x, y in spots)
EXTRA = sum(w * m / m.sum() for w, m in ((CHOKE_W, near([(232, 31), (242, 31), (232, 50.5), (242, 50.5)])), (CLIPS_W, near([(225.5, 7.25), (236.3, 7.25), (256.4, 7.25), (267.2, 7.25)]))))


def sheet():
    I, J, W = [], [], []
    for a, c, u, w in ((ID[:, :-1], ID[:, 1:], KT[:, :-1], KT[:, 1:]), (ID[:-1], ID[1:], KT[:-1], KT[1:])):
        ok = (a >= 0) & (c >= 0); I.append(a[ok]); J.append(c[ok]); W.append((2 * u * w / (u + w))[ok])
    a, c, w = map(np.concatenate, (I, J, W))
    return sp.coo_matrix((np.r_[w, w, -w, -w], (np.r_[a, c, a, c], np.r_[a, c, c, a])), (ON.sum(),) * 2).tocsc()


L = sheet()
LU = []


def solve(h, t, p):
    """Copper temperature from h and air temperature on every cell. Factored once; other cases start from that and iterate to 0.001 C."""
    a, b = L + sp.diags(h[ON] * G * G, format="csc"), (p + h * t * G * G)[ON].astype(float)
    if not LU: LU.append(splu(a.tocsc()))
    x, bad = cg(a, b, x0=LU[0].solve(b), M=LinearOperator(a.shape, LU[0].solve), rtol=1e-9, atol=0, maxiter=200)
    if bad: raise SystemExit("board.py: no solution")
    out = np.full((NY, NX), np.nan); out[ON] = x
    return out


FEED = {100: 1.0, 120: 0.7, 0: 0.2}                     # R153's heat as a share of copper.py's: 2.3 W at 100 V, 1.6 at 120 (circuit.txt); 0: idle at 120 V, the gates still: 4 W drawn instead of 10.8, 0.4 W


def heat_map(wall, coil, mohm=CONTACT, extra=1.0, volts=120):
    feed = FEED[volts if coil else 0]
    w, c = (wall / float(M["wall"])) ** 2, (coil / float(M["coil"])) ** 2
    return M["w_wall"] * w + M["w_coil"] * c + M["w_fuse"] * w + M["w_fixed"] + M["w_feed"] * feed + M["w_contact"] * w * mohm / CONTACT + extra * EXTRA * (wall / 15) ** 2


def under_h(q, strip=1.0):
    """h under the board on every cell, from the solved flow in the gap. strip: share of the solved speed that really reaches the rear strip and what is behind the lane."""
    x, y, v = air.gap_flow(q["under"], q["lane"])
    table = np.linspace(0.05, 20, 400); h = np.array([air.tube(a, 2 * air.GAP, air.LONG, still=4.86)[1] for a in table])
    j = np.clip(np.searchsorted(y[:, 0] + 1.25, Y[:, 0]), 0, y.shape[0] - 1); i = np.clip(np.searchsorted(x[0] + 1.25, X[0]), 0, x.shape[1] - 1)
    return ROUGH * np.interp(v[np.ix_(j, i)] * np.where(PAST, strip, 1.0), table, h)


def temps(inlet, q, wall=15.0, coil=28.0, mohm=CONTACT, heat=1.0, strip=1.0, volts=120):
    """Board temperatures. inlet: air at the fans, C; q: right_fan's flows."""
    b = q["lane"] + q["under"] + q["over"]
    warm = BOARD_W * heat * (0.15 + 0.85 * (coil / 28) ** 2) / (air.RHO * air.CP * b) / 2       # half the rise; 7 W do not depend on the current
    top = air.over(q["over"])[1]
    h = under_h(q, strip); h[LANE] = air.lane(q["lane"])[1]
    h += RAD + np.where(RELAY, 0, top + RAD)
    t = np.full((NY, NX), inlet + warm); t[PAST] = inlet + 4 * warm                           # twice the whole rise
    return solve(h, t, heat * heat_map(wall, coil, mohm, volts=volts))


def spots(t, n=4):
    t, o = np.where(ON, t, -1), []
    for _ in range(n):
        j, i = np.unravel_index(t.argmax(), t.shape); o.append((float(t[j, i]), X[j, i], Y[j, i])); t[np.hypot(X - X[j, i], Y - Y[j, i]) < 20] = -1
    return o


peak = lambda *a, **k: float(np.nanmax(temps(*a, **k)))
UNDER = (X > 214.8) & (X < 225.8) & (Y > -9.2) & (Y < -1)       # the relay thermostat's housing, over K1's live copper (layout.py part 8); its tab, at x 208 to 214, is off that copper


if __name__ == "__main__":
    import json
    board = os.path.join(HERE, "../power-s59/board/section.kicad_pcb")
    if hashlib.sha256(open(board, "rb").read()).hexdigest() != str(M["sha256"]):
        sys.exit("FAIL board_heat.npz is not from this board: run ../power-s59/copper.py --dump, then --map")
    g = json.load(open(os.path.join(HERE, "cut/frame.json")))["AIR"]
    fans = lambda speed, openings=1.0: air.right_fan(g, speed, openings=openings)[1]
    # first: this grid and solver against copper.py's own, in copper.py's even air
    want = [(float(a), float(b), float(c)) for a, b, c in re.findall(r"hot spot \d+: +([\d.]+) C at \((-?\d+), (-?\d+)\)", open(os.path.join(HERE, "../power-s59/copper.txt")).read())]
    even = solve(np.full((NY, NX), 2 * EVEN_H), np.full((NY, NX), EVEN_AIR), heat_map(float(M["wall"]), float(M["coil"]), extra=0, volts=100))
    off = max(abs(o[0] - t) for o, (t, x, y) in zip(spots(even, 5), want))             # picked as copper.py picks them. Until 2026-12-29 this looked within 1 mm of its rounded places: 0.4 C off by that alone
    if len(want) < 5 or off > 0.1:
        sys.exit(f"FAIL this grid is {off:.1f} C off ../power-s59/copper.txt")
    q = fans(air.SPEED); hu = under_h(q); at = lambda x, y: hu[np.argmin(abs(Y[:, 0] - y)), np.argmin(abs(X[0] - x))]
    print(f"Copper of s59 in the box, 35 C kitchen and 5 more for air coming round, fans at {100 * air.SPEED:.0f} %, K1's contact taken as {CONTACT:.0f} mohm. Limit {LIMIT:.0f} C")
    print(f"h under the board: lane {air.lane(q['lane'])[1]:.0f}, at K1 {at(232, -13):.0f}, at R152 {at(203, -31):.0f}, middle {at(150, 90):.0f} W/m2K; on top {air.over(q['over'])[1]:.0f}, none under K1's body")
    print(f"Same grid in ../power-s59/copper.py's even air: within {off:.2f} C of its five hot spots")
    K = {}

    def row(key, name, *a, **k):
        o = spots(temps(*a, **k)); K[key] = o[0][0]
        print(f"  {name:58s} " + "  ".join(f"{t:4.0f} ({x:.0f},{y:.0f})" for t, x, y in o))
    print(f"  {'':58s} hottest four places, C (x, y)")
    row("peak", "15 A wall, 28 A coil", 40, q)
    row("stress", "16.5 A and 29.4 A: 10 and 5 % over", 40, q, wall=16.5, coil=29.4)
    row("low", "15 and 28 A, 100 V mains: R153 at its worst", 40, q, volts=100)
    row("shut", "15 and 28 A, grilles 45 % open", 40, fans(air.SPEED, 0.45 / 0.65))
    row("hot", "15 and 28 A, 40 C kitchen", 45, q)
    row("worn", "15 and 28 A, K1's contact 8 mohm", 40, q, mohm=8.0)
    row("k10", "15 and 28 A, K1's contact 10 mohm", 40, q, mohm=10.0)
    row("strip", "15 and 28 A, half the solved speed at K1", 40, q, strip=0.5)
    row("strip8", "the same with K1's contact 8 mohm", 40, q, strip=0.5, mohm=8.0)
    under = lambda *a, **k: float(np.nanmean(temps(*a, **k)[UNDER]))
    use, slow, ten = under(40, q), under(45, fans(air.SPEED * 0.8)), under(40, q, mohm=10.0)
    print(f"Thermostat K18 (100 C, opens at 95 to 105, on K1's copper). Copper under it: {use:.0f} C at 15 and 28 A, {slow:.0f} in a 40 C kitchen with fans at 80 %, {ten:.0f} with K1's contact at 10 mohm. Over 95 it may open: a stop, and no danger")
    late = []
    for name, st in (("all the air", 1.0), ("half the air at K1", 0.5)):
        a, c = temps(40, q, mohm=5.0, strip=st), temps(40, q, mohm=25.0, strip=st); w = (105 - np.nanmean(a[UNDER])) / np.nanmean((c - a)[UNDER])
        late.append(float(np.nanmax(a + w * (c - a)))); print(f"  a contact going bad, {name}: copper under it is at 105 with {5 + 20 * w:.0f} mohm, and the hottest copper then at {late[-1]:.0f} C (settled; the glue's and the housing's lag come on top)")
    keep = air.VANE_LOSS
    for air.VANE_LOSS in (1, 2, 3, 4, 5):
        print(f"loss {air.VANE_LOSS}: K1 {peak(40, fans(air.SPEED), mohm=10.0):.1f} C with its contact at 10 mohm if the vanes before the fan lose {air.VANE_LOSS} heads ({keep} taken)")
    air.VANE_LOSS = keep
    law = lambda a: 0.35 + 0.65 * (a / 28) ** 2                      # box_fans.c; the wall's share taken as the same
    KNOWN = 0.8                                                      # box_fans.h BOX_FAN_STOPPED: slower than this share of the order ends heating
    for a in (0, 12, 16, 20, 24, 28):
        wall = 15 * (a / 28) ** 2
        for name, room, share, st in (("35 C kitchen", 40, 1, 1), ("40 C, fans at 80 % of that", 45, KNOWN, 1), ("35 C, half the speed at K1", 40, 1, 0.5)):
            row(f"a{a}_{room}_{st}", f"{a} A, fans at {100 * law(a):.0f} %, {name}", room, fans(law(a) * share), wall=wall, coil=a, strip=st)
    print(f"A slow fan at 28 A, 40 C kitchen. The most coil current that keeps the copper at {LIMIT - 1:.0f} C, 1 under the limit:")
    for share in (0.8, 0.85, 0.9):
        def least(full):                                             # box_fans.c goes by the larger of coil / 28 and wall / 15: 15 A from the wall keeps the fans at full speed
            lo, hi = 20.0, 28.0; hot = lambda a: peak(45, fans((1.0 if full else law(a)) * share), wall=15 if full else 15 * a / 28, coil=a) - (LIMIT - 1)
            if hot(hi) <= 0: return hi
            for _ in range(9): mid = (lo + hi) / 2; lo, hi = (mid, hi) if hot(mid) <= 0 else (lo, mid)
            return lo
        a, c = least(True), least(False); most = peak(45, fans(share)); K[f"slow{100 * share:.0f}"] = most
        print(f"  fans at {100 * share:.0f} % of their order: {most:.1f} C at 28 A; {min(a, c):.1f} A, {100 * (1 - min(a, c) / 28):.0f} % less ({a:.1f} with 15 A still from the wall, {c:.1f} if that falls too and the fans are told less)")
    row("cut", f"{CUT} A, 15 A wall, 40 C, fans at 80 % of full", 45, fans(KNOWN), coil=CUT)
    row("cut_law", f"{CUT} A, {15 * CUT / 28:.1f} A wall, so told {100 * law(CUT):.0f} %; at 80 % of that", 45, fans(law(CUT) * KNOWN), wall=15 * CUT / 28, coil=CUT)
    row("slow", f"28 A, 15 A wall, 40 C, fans at {100 * SLOW:.0f} %: no cut yet", 45, fans(SLOW))
    print("The heat of the transistors' and the bridge's leads is not in this model; ../heat-1800/lane.txt has it, on the older stage 55 board. Both must pass.")
    print(f"gap = {air.GAPS['pa'] * ((q['under'] + q['lane']) / 0.0101) ** 2:.1f}")
    for k in ("peak", "stress", "low", "shut", "hot", "worn", "k10", "strip", "cut", "cut_law", "slow"):
        print(f"{k} = {K[k]:.1f}")
    print(f"thermostat = {use:.1f}")
    print(f"late = {max(late):.1f}")
    print(f"idle = {max(v for k, v in K.items() if re.match('a0.*_1$', k)):.1f}")
    print(f"part = {max(v for k, v in K.items() if re.match('a[1-9].*_1$', k) and k != 'a28_45_1'):.1f}")
    print(f"uncut = {K['a28_45_1']:.1f}")
