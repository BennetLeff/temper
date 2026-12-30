#!/usr/bin/env python3
"""Hottest copper on the power board s59 in this box's own air: its copper's heat, every part's heat, the transistors' and the bridge's leads. Heat of the copper, layer by layer, comes from
../power-s59/copper.py (board_heat.npz holds it, with the board file's SHA-256); the air from air.py. The four copper layers are solved apart, with the laminate between them, because the two hot
ones lie inside. The air under the board is solved as a flow in its 10 mm gap (air.py), so relay K1's corner gets its own h. Nothing here is measured.
Until 2026-12-29 all layers were one sheet, parts and leads were left out and copper.py gave each transistor half the current all the time: 14 to 20 C too kind (../heat-1800/README.md).
Run: ~/.local/share/temper/cadenv/bin/python -B board.py > board.txt    (layout.py reads the last lines; corners.py uses peak())"""
import hashlib, os, re, sys
import numpy as np, scipy.sparse as sp
from scipy.sparse.linalg import LinearOperator, cg, splu
import air
HERE = os.path.dirname(os.path.abspath(__file__))
M = np.load(os.environ.get("BOARD_HEAT") or os.path.join(HERE, "board_heat.npz"))      # the other map: ../heat-1800/cures.py, for the board before
SLOW, CUT = 0.9, 26.5                                   # asked of the firmware (OPEN.md, H35): a fan under this share of its order, so many A in the coil at most
LIMIT, CONTACT = float(M["limit"]), 1e3 * float(M["contact_ohm"])          # C; mohm, assumed for K1
BOARD_W = 45.0                                          # as layout.py, at 28 A
G = float(M["grid"])                                    # m
ON, CU, WHO, NAME = M["board"], M["cu"], M["who"], {str(n): i for i, n in enumerate(M["pads"], 1)}
NY, NX = ON.shape
X, Y = np.meshgrid(float(M["x0"]) + (np.arange(NX) + 0.5) * G * 1e3, float(M["y0"]) + (np.arange(NY) + 0.5) * G * 1e3)
ID = -np.ones((NY, NX), int); ID[ON] = np.arange(ON.sum()); N = int(ON.sum())
LANE = (X > 0) & (X < 1e3 * air.LANE_L) & (Y > 1.2) & (Y < 24.6)
PAST = (X >= 1e3 * air.LANE_L) & (Y < 27.5)             # behind the lane, and the rear strip: its air is the lane's, warmer
GUIDE = (X > 0) & (X < air.GUIDE_X[1]) & (Y > air.GUIDE_Y[0]) & (Y < air.GUIDE_Y[1])         # under the printed guide on the board's top
RELAY = (X > 226) & (X < 253) & (Y > -34) & (Y < -3)    # K1 stands on it: nothing leaves by the top there
CORNER = (X > 215) & (Y < 20)                           # K1, F1 and what is round them
RAD = 5.0                                               # W/m2K by radiation from each open face: solder mask 0.9 to the lining and the base, which warm up; 7 to a cold wall
ROUGH = 0.8                                             # off the h of the solved flow: pins and parts in the way
KZ, LAM, HOT = 0.3, 0.7, 0.00393                        # laminate W/mK through (assumed; 0.4 makes the hottest place 1.5 C cooler) and along; copper's resistance per C over 20
CLEAR, SKIN = (0.4355e-3, 0.5e-3, 0.4355e-3), (0.32e-3, 0.47e-3, 0.47e-3, 0.32e-3)         # m of laminate between the layers; m of laminate that goes with each layer

# What the parts give off. "older list": ../../../zapote/power-stage-120v, round 5, b3/inputs/native21-board-heat-sources-c28.json, at 29.4 A and 60 kHz, by its own word estimates and data sheet figures.
GATE = 50 / 60                                          # our highest frequency by its 60 kHz
ALWAYS = {**{r: .6 * .217 * GATE for r in ("R10", "R12", "R18", "R20")}, **{r: .063 * GATE for r in ("R53", "R54", "R57", "R58")},     # gate resistors: older list, by frequency. Its 0.217 W is the whole of 234 nC x 15.5 V x 60 kHz; the resistor that turns on has half of that, 0.6 taken, since the turn-off is counted apart (all of it until R3). Still counted with the 4.7 nF that are empty now: 0.1 to 0.3 W too much for all four, the safe side
          "U41": 1.029 * (.4 + .6 * GATE), "U42": 1.029 * (.4 + .6 * GATE), "U26": .903 * (.4 + .6 * GATE),                     # gate supplies and their regulator: older list; 40 % taken as not falling with frequency, a guess
          "U1": .103, "U2": .103, "U3": .16, **{r: .055 for r in ("R67", "R68", "R69", "R70")}}                                 # drivers, regulator, bleeders: older list; the bleeders at 120 V instead of 140
COIL2 = {"R5": 28 ** 2 * 1e-3, "R39": .06, **{f"Q{n}.{p}": .02 for n in (2, 3, 5, 6) for p in (2, 3)}}                         # W at 28 A, by the square: 1 mohm; the current transformer's burden (older list); 7 mm of each lead of a transistor, half of it to the board
WALL2 = {"L1": 1.35, "F1": .5, **{f"BR1.{p}": .025 for p in "1234"}}    # W at 15 A: L1 (B82726S2203A020) 4.5 mohm a winding, two of them, 2.0 W cold, 2.7 hot, half by its four pads; F1's two clips; 17 mm of the bridge's leads, half of it. All guesses
# Parts that stand off the board: W at 28 A, K/W from body to pads, W/K from body to air. C5, C6: 4.7 mohm at 17 A, warm, and 0.1 W/K (../tank/bus_caps.txt, TDK). Films: the same paper; 50 K/W is the older model's
BODY = {"C5": (1.55, 15., .1), "C6": (1.55, 15., .1), **{f"C{n}": (.34, 50., .0204) for n in range(38, 42)},
        **{f"C{n}": (.175, 50., .05) for n in (*range(201, 208), *range(211, 218)) if f"C{n}.1" in NAME}}                    # resonant capacitors: tan delta 0.0003 at 45 kHz, 4 A each. Assumed
PS2 = (1.6, 15., .08)                                   # W, all the time: 10.8 W out at 87 %; the older list says 1.35
LEADS = {**{f"Q{n}.2": (.0845, 0.) for n in (2, 3, 5, 6)}, **{f"BR1.{p}": (.015, 20.) for p in "1234"}}          # W/K from pad to case (the older model's drain_lead_conductance(); a bridge lead: 1 mm2 of copper, 17 mm), C the case is over a transistor's
SINK_W, SINK_R, ONTOP = 88.0, 0.31, 9.5                 # heatsink's heat and C/W (sink.txt), a transistor's case over it: 15 W through 0.63 K/W of insulator
GAIN = 1.0                                              # share believed of what the guide brings over the board's bare top


def pads(ref):
    """The cells of a part's pads, or of one pad"""
    m = np.isin(WHO, [i for n, i in NAME.items() if n == ref or n.split(".")[0] == ref])
    return m if m.any() else sys.exit(f"board.py: {ref} is not on the board")


def _load():
    m = {}
    for r in (*ALWAYS, *COIL2, *WALL2, *BODY, "PS2", *LEADS): m[r] = pads("R5.1") | pads("R5.4") if r == "R5" else pads(r)
    return m


PAD = _load()
on_pads = lambda table: sum(w * PAD[r] / PAD[r].sum() for r, w in table.items())
W_ALWAYS, W_COIL2, W_WALL2 = map(on_pads, (ALWAYS, COIL2, WALL2))
SWITCH, WAIT = 1.0, 0.45                                # ALWAYS while the gates run, and while they rest: gate resistors nothing, supplies their 40 %


def matrix():
    """Conduction in the four layers and between them, W/K"""
    blocks, up = [], []
    for k in range(4):
        kt = 390 * (CU[k] * float(M["thick"][k]) + M["bar"][k]) + LAM * SKIN[k]; I, J, W = [], [], []
        for a, c, u, w in ((ID[:, :-1], ID[:, 1:], kt[:, :-1], kt[:, 1:]), (ID[:-1], ID[1:], kt[:-1], kt[1:])):
            ok = (a >= 0) & (c >= 0); I.append(a[ok]); J.append(c[ok]); W.append((2 * u * w / (u + w))[ok])
        a, c, w = map(np.concatenate, (I, J, W)); blocks.append(sp.coo_matrix((np.r_[w, w, -w, -w], (np.r_[a, c, a, c], np.r_[a, c, c, a])), (N, N)).tocsr())
    up = [(KZ * G * G / CLEAR[k] + M["tie"][k])[ON].astype(float) for k in range(3)]
    dia = [(up[k] if k < 3 else 0) + (up[k - 1] if k else 0) for k in range(4)]
    return sp.bmat([[blocks[k] + sp.diags(dia[k]) if k == n else sp.diags(-up[min(k, n)]) if abs(k - n) == 1 else None for n in range(4)] for k in range(4)], format="csr"), blocks, dia


K4, LAYER, UP = matrix()
LU = []
_o = dict(permc_spec="MMD_AT_PLUS_A", options=dict(SymmetricMode=True), diag_pivot_thresh=0.0)


def system(h, t, p, hold=0.0):
    """Diagonal and right side for one case. h, t: (under, top) W/m2K and air C on every cell; p: what heat_map() gives; hold: W/K on every cell of every layer for a step in time"""
    dia, b = np.zeros((4, N)), np.zeros((4, N))
    for k, n in ((3, 0), (0, 1)): dia[k] += (h[n] * G * G)[ON]; b[k] += (h[n] * t[n] * G * G)[ON]
    q = p["q"][:, ON]; b += q * (1 - 20 * HOT); dia -= q * HOT                    # copper's resistance follows its own temperature
    b[0] += p["top"][ON]
    for r, w, rpad, gair in p["body"]:                                              # a body gives its heat to the air and to its pads
        m = PAD[r][ON] / PAD[r].sum(); warm = p["air"]; u = 1 / (rpad + 1 / gair); into = w / (1 + rpad * gair)
        dia[0] += m * u; b[0] += m * (into + u * warm)
    for r, (g, over) in LEADS.items(): m = PAD[r][ON] / PAD[r].sum(); dia[0] += m * g; b[0] += m * g * (p["case"] + over)
    return dia + hold, b


def cgsolve(dia, b, x0=None):
    """Four layers by conjugate gradients. The preconditioner, one sheet for all four and each layer alone, is factored once for the first case of a run"""
    if not LU: LU.extend([splu((sum(LAYER) + sp.diags(dia.sum(0))).tocsc(), **_o)] + [splu((LAYER[k] + sp.diags(dia[k] + UP[k])).tocsc(), **_o) for k in range(4)])
    def pre(r): r = r.reshape(4, N); return (np.array([LU[k + 1].solve(r[k]) for k in range(4)]) + LU[0].solve(r.sum(0))).ravel()
    a = K4 + sp.diags(dia.ravel()); x, bad = cg(a, b.ravel(), x0=np.tile(LU[0].solve(b.sum(0)), 4) if x0 is None else x0.ravel(), M=LinearOperator(a.shape, pre), rtol=1e-8, atol=0, maxiter=400)
    if bad: raise SystemExit("board.py: no solution")
    return x.reshape(4, N)


def solve(h, t, p):
    """Hottest layer's temperature on every cell, C"""
    out = np.full((NY, NX), np.nan); out[ON] = cgsolve(*system(h, t, p)).max(0); return out


FEED = {100: 1.0, 120: 0.7, 0: 0.2}                     # R153's heat as a share of copper.py's: 2.3 W at 100 V, 1.6 at 120 (circuit.txt); 0: idle at 120 V, the gates still: 4 W drawn instead of 10.8, 0.4 W


def heat_map(wall, coil, mohm=CONTACT, volts=120, room=45.0, share=1.0, heat=1.0):
    """All the heat of one case. room: air at the bodies and the fans, C; share: the heatsink's air, of what sink.txt has; heat: times all of it"""
    w, c, s = (wall / float(M["wall"])) ** 2, (coil / float(M["coil"])) ** 2, (coil / 28) ** 2
    q = M["q_wall"] * w + (M["q_bus"] + M["q_leg"] + M["q_sw_a"] + M["q_sw_b"] + M["q_tank"]) * c
    top = M["w_fuse"] * w + M["w_fixed"] + M["w_relay"] + M["w_feed"] * FEED[volts if coil else 0] + M["w_contact"] * w * mohm / CONTACT + W_ALWAYS * (SWITCH if coil else WAIT) + W_COIL2 * s + W_WALL2 * (wall / 15) ** 2
    body = [(r, a * s * heat, b, g) for r, (a, b, g) in BODY.items()] + [("PS2", PS2[0] * heat * (1 if coil else .4), *PS2[1:])]
    case = room + heat * (SINK_W * (.1 + .9 * s) * SINK_R * max(share, .05) ** -.55 + ONTOP * s)
    return dict(q=q * heat, top=top * heat, body=body, case=case, air=room)


def under_h(q, strip=1.0):
    """h under the board on every cell, from the solved flow in the gap. strip: share of the solved speed that really reaches the rear strip and what is behind the lane."""
    x, y, v = air.gap_flow(q["under"], q["lane"])
    table = np.linspace(0.05, 20, 400); h = np.array([air.tube(a, 2 * air.GAP, air.LONG, still=4.86)[1] for a in table])
    j = np.clip(np.searchsorted(y[:, 0] + 1.25, Y[:, 0]), 0, y.shape[0] - 1); i = np.clip(np.searchsorted(x[0] + 1.25, X[0]), 0, x.shape[1] - 1)
    return ROUGH * np.interp(v[np.ix_(j, i)] * np.where(PAST, strip, 1.0), table, h)


def faces(inlet, q, coil=28.0, heat=1.0, strip=1.0):
    """h and air under the board and on top of it"""
    b = air.board(q)
    warm = BOARD_W * heat * (0.15 + 0.85 * (coil / 28) ** 2) / (air.RHO * air.CP * b) / 2       # half the rise; 7 W do not depend on the current
    under = under_h(q, strip); under[LANE] = air.lane(q["lane"])[1]
    t = np.full((NY, NX), inlet + warm); t[PAST] = inlet + 4 * warm                           # twice the whole rise
    bare = air.over(q["over"])[1]; top, over = np.where(RELAY, 0, bare + RAD), t.copy()
    if q["guide"] > 0:                                    # its air comes straight from the fan and warms on its way over copper that is taken as 50 C above it. Its lid stops the radiation
        x, h = air.guide(air.dyn(q["over"], 0.65 * air.SLOTS, 1.0))[2]; h = bare + GAIN * (np.interp(X, x, h) - bare)
        top[GUIDE] = h[GUIDE]; over[GUIDE] = (inlet + 50 * heat * (coil / 28) ** 2 * (1 - np.exp(-h * (air.GUIDE_Y[1] - air.GUIDE_Y[0]) * X * 1e-6 / (air.RHO * air.CP * q["guide"]))))[GUIDE]
    return (under + RAD, top), (t, over), inlet + warm


def temps(inlet, q, wall=15.0, coil=28.0, mohm=CONTACT, heat=1.0, strip=1.0, volts=120, share=1.0):
    """Board temperatures. inlet: air at the fans, C; q: right_fan's flows; share: the left fan's speed, for the heatsink."""
    h, t, near = faces(inlet, q, coil, heat, strip)
    return solve(h, t, heat_map(wall, coil, mohm, volts, near, share, heat))


def spots(t, n=4):
    t, o = np.where(ON, t, -1), []
    for _ in range(n):
        j, i = np.unravel_index(t.argmax(), t.shape); o.append((float(t[j, i]), X[j, i], Y[j, i])); t[np.hypot(X - X[j, i], Y - Y[j, i]) < 20] = -1
    return o


corner = lambda t: float(np.nanmax(np.where(CORNER, t, np.nan)))              # K1 and F1
peak = lambda *a, **k: float(np.nanmax(temps(*a, **k)))
UNDER = (X > 214.8) & (X < 225.8) & (Y > -9.2) & (Y < -1)       # the relay thermostat's housing, over K1's live copper (layout.py part 8); its tab, at x 208 to 214, is off that copper


if __name__ == "__main__":
    import json
    board = os.path.join(HERE, "../power-s59/board/section.kicad_pcb")
    if hashlib.sha256(open(board, "rb").read()).hexdigest() != str(M["sha256"]):
        sys.exit("FAIL board_heat.npz is not from this board: run ../power-s59/copper.py --dump, then --map")
    g = json.load(open(os.path.join(HERE, "cut/frame.json")))["AIR"]
    fans = lambda speed, openings=1.0: air.right_fan(g, speed, openings=openings)[1]
    # first: what goes in must come out, by the faces, the parts' bodies and the leads
    q = fans(air.SPEED); h, at_, near = faces(40, q); p = heat_map(15, 28, room=near); sys_ = system(h, at_, p); x = cgsolve(*sys_); away = float((sys_[0] * x - sys_[1]).sum()); into = float((K4 @ x.ravel()).sum())
    if abs(away) > 0.01 or abs(into) > 1e-6: sys.exit(f"FAIL {away:.3f} W go missing")
    made = float((p["q"] * (1 - 20 * HOT))[:, ON].sum() + (p["q"][:, ON] * HOT * x).sum()); four = [float(x[k].max()) for k in range(4)]
    q = fans(air.SPEED); hu = under_h(q); at = lambda x, y: hu[np.argmin(abs(Y[:, 0] - y)), np.argmin(abs(X[0] - x))]
    print(f"Copper of s59 in the box, 35 C kitchen and 5 more for air coming round, fans at {100 * air.SPEED:.0f} %, K1's contact taken as {CONTACT:.0f} mohm. Limit {LIMIT:.0f} C")
    x_, h_ = air.guide(air.dyn(q["over"], 0.65 * air.SLOTS, 1.0))[2]
    print(f"h under the board: lane {air.lane(q['lane'])[1]:.0f}, at K1 {at(232, -13):.0f}, at R152 {at(203, -31):.0f}, middle {at(150, 90):.0f} W/m2K; on top {air.over(q['over'])[1]:.0f}, none under K1's body; under the guide {1e3 * q['guide']:.2f} l/s, h {np.interp(0, x_, h_):.0f} at the board's edge, {np.interp(50, x_, h_):.0f} at x 50 and {h_[-1]:.0f} at its end")
    print(f"Heat at 15 and 28 A: {made:.1f} W in warm copper, {p['top'].sum():.1f} from parts that lie on it, {sum(r[1] for r in p['body']):.1f} from parts that stand off it. In and out agree. Transistors' cases {p['case']:.0f} C; their middle leads take heat out of the board")
    print("Hottest copper by layer, top to bottom: " + ", ".join(f"{v:.0f}" for v in four) + " C")
    K = {}

    def row(key, name, *a, **k):
        t = temps(*a, **k); o = spots(t); K[key] = o[0][0]; K[key + "_k1"] = corner(t)
        print(f"  {name:58s} " + "  ".join(f"{t:4.0f} ({x:.0f},{y:.0f})" for t, x, y in o) + f" | {K[key + '_k1']:4.0f}")
    print(f"  {'':58s} hottest four places, C (x, y), and round K1 and F1")
    row("peak", "15 A wall, 28 A coil", 40, q)
    row("stress", "16.5 A and 29.4 A: 10 and 5 % over", 40, q, wall=16.5, coil=29.4)
    row("low", "15 and 28 A, 100 V mains: R153 at its worst", 40, q, volts=100)
    row("shut", "15 and 28 A, grilles 45 % open", 40, fans(air.SPEED, 0.45 / 0.65))
    row("hot", "15 and 28 A, 40 C kitchen", 45, q)
    row("worn", "15 and 28 A, K1's contact 8 mohm", 40, q, mohm=8.0)
    row("k10", "15 and 28 A, K1's contact 10 mohm", 40, q, mohm=10.0)
    row("strip", "15 and 28 A, half the solved speed at K1", 40, q, strip=0.5)
    row("strip8", "the same with K1's contact 8 mohm", 40, q, strip=0.5, mohm=8.0)
    for GAIN, name, tag in ((.5, "guide giving half its gain", "half"), (0., "NO guide", "none")):
        row(tag, f"{name}: 15 and 28 A", 40, q)
        row(tag + "_stress", f"{name}: 16.5 A and 29.4 A", 40, q, wall=16.5, coil=29.4)
        row(tag + "_slow", f"{name}: 40 C kitchen, fans at 90 %", 45, fans(SLOW), share=SLOW)
        row(tag + "_far", f"{name}: 40 C kitchen, fans at 80 %", 45, fans(0.8), share=0.8)
        row(tag + "_k10", f"{name}: K1's contact 10 mohm", 40, q, mohm=10.0)
        row(tag + "_strip", f"{name}: half the solved speed at K1", 40, q, strip=0.5)
    GAIN = 1.0
    under = lambda *a, **k: float(np.nanmean(temps(*a, **k)[UNDER]))
    use, slow, ten = under(40, q), under(45, fans(air.SPEED * 0.8), share=0.8), under(40, q, mohm=10.0)
    print(f"Thermostat K18 (100 C, opens at 95 to 105, on K1's copper). Copper under it: {use:.0f} C at 15 and 28 A, {slow:.0f} in a 40 C kitchen with fans at 80 %, {ten:.0f} with K1's contact at 10 mohm. Over 95 it may open: a stop, and no danger")
    late = []
    for name, st in (("all the air", 1.0), ("half the air at K1", 0.5)):
        a, c = temps(40, q, mohm=5.0, strip=st), temps(40, q, mohm=25.0, strip=st); w = (105 - np.nanmean(a[UNDER])) / np.nanmean((c - a)[UNDER])
        late.append(corner(a + w * (c - a))); print(f"  a contact going bad, {name}: copper under it is at 105 with {5 + 20 * w:.0f} mohm, and the hottest copper round K1 then at {late[-1]:.0f} C (settled; the glue's and the housing's lag come on top)")
    keep = air.VANE_LOSS
    for air.VANE_LOSS in (1, 2, 3, 4, 5):
        print(f"loss {air.VANE_LOSS}: K1 {corner(temps(40, fans(air.SPEED), mohm=10.0)):.1f} C with its contact at 10 mohm if the vanes before the fan lose {air.VANE_LOSS} heads ({keep} taken)")
    air.VANE_LOSS = keep
    law = lambda a: 0.35 + 0.65 * (a / 28) ** 2                      # box_fans.c; the wall's share taken as the same
    KNOWN = 0.8                                                      # box_fans.h BOX_FAN_STOPPED: slower than this share of the order ends heating
    for a in (0, 12, 16, 20, 24, 28):
        wall = 15 * (a / 28) ** 2
        for name, room, share, st in (("35 C kitchen", 40, 1, 1), ("40 C, fans at 80 % of that", 45, KNOWN, 1), ("35 C, half the speed at K1", 40, 1, 0.5)):
            row(f"a{a}_{room}_{st}", f"{a} A, fans at {100 * law(a):.0f} %, {name}", room, fans(law(a) * share), wall=wall, coil=a, strip=st, share=law(a) * share)
    print(f"A slow fan at 28 A, 40 C kitchen. The most coil current that keeps the copper at {LIMIT - 1:.0f} C, 1 under the limit:")
    for share in (0.8, 0.85, 0.9):
        def least(full):                                             # box_fans.c goes by the larger of coil / 28 and wall / 15: 15 A from the wall keeps the fans at full speed
            lo, hi = 14.0, 28.0; hot = lambda a: peak(45, fans((1.0 if full else law(a)) * share), wall=15 if full else 15 * a / 28, coil=a, share=(1.0 if full else law(a)) * share) - (LIMIT - 1)
            if hot(hi) <= 0: return hi
            for _ in range(9): mid = (lo + hi) / 2; lo, hi = (mid, hi) if hot(mid) <= 0 else (lo, mid)
            return lo
        a, c = least(True), least(False); most = peak(45, fans(share), share=share); K[f"slow{100 * share:.0f}"] = most
        print(f"  fans at {100 * share:.0f} % of their order: {most:.1f} C at 28 A; {min(a, c):.1f} A, {100 * (1 - min(a, c) / 28):.0f} % less ({a:.1f} with 15 A still from the wall, {c:.1f} if that falls too and the fans are told less)")
    row("cut", f"{CUT} A, 15 A wall, 40 C, fans at 80 % of full", 45, fans(KNOWN), coil=CUT, share=KNOWN)
    row("cut_law", f"{CUT} A, {15 * CUT / 28:.1f} A wall, so told {100 * law(CUT):.0f} %; at 80 % of that", 45, fans(law(CUT) * KNOWN), wall=15 * CUT / 28, coil=CUT, share=law(CUT) * KNOWN)
    row("slow", f"28 A, 15 A wall, 40 C, fans at {100 * SLOW:.0f} %: no cut yet", 45, fans(SLOW), share=SLOW)
    row("both", "28 A, 40 C, fans at 80 %, and K1's contact 10 mohm", 45, fans(0.8), mohm=10.0, share=0.8)
    print("The last row is more than is claimed: two faults at once. How the heat was cured, and what was compared: ../heat-1800/README.md")
    print(f"gap = {air.GAPS['pa'] * ((q['under'] + q['lane']) / 0.0101) ** 2:.1f}")
    for k in ("peak", "stress", "low", "shut", "hot", "worn", "k10", "strip", "cut", "cut_law", "slow", "half", "half_stress", "half_slow", "half_far", "half_k10", "half_strip", "none", "none_far", "both"):
        print(f"{k} = {K[k]:.1f}")
    for k in ("k10", "worn", "strip", "strip8"): print(f"{k}_k1 = {K[k + '_k1']:.1f}")
    print(f"thermostat = {use:.1f}")
    print(f"late = {max(late):.1f}")
    print(f"idle = {max(v for k, v in K.items() if re.fullmatch('a0_.*_1', k)):.1f}")
    print(f"part = {max(v for k, v in K.items() if re.fullmatch('a[1-9].*_1', k) and k != 'a28_45_1'):.1f}")
    print(f"uncut = {K['a28_45_1']:.1f}")
