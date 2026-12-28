"""Air through the box with two fans, San Ace 9GA0812P1G61, 80 x 38 mm. Plain sums; layout.py and corners.py use them. Nothing here is measured.
Left fan: the heatsink (sink.py has its heat). Right fan: one pressurised space at the front that feeds four ways:
  lane    under the transistors' copper, between the dam and one rail: fast. It ends in the gap under the board
  under   the rest of the gap under the board, let in by low slots in the baffle; free at the rear
  over    the board's top, through high slots in the baffle
  coil    the top slice of the fan's own outlet, and a scoop in the lining's front edge below it, over the shield, into the closed space under the jet plate
The slots are where the air is shared out, so what the gap leaks further on does not matter much.
Both fans get one speed signal from J15 and each has its own speed input (J10, J15)."""
import math
RHO, CP, MU, KA, NU, PR, CFM = 1.09, 1005.0, 1.95e-5, 0.0285, 1.8e-5, 0.71, 4.719e-4
FAN = dict(name="San Ace 9GA0812P1G61", pa=480.0, cfm=100.6, amps=1.2, dba=60.0, rpm=10500)     # maker's page, read 2026-12-24
SHARE = 0.7                                             # of a straight line between those two figures
SPEED = 1.0                                             # at full power, always: the board needs it and has no sensor to ask for it
WIDE, LONG, GAP = 0.226, 0.290, 0.010                   # the board across and along the air; the gap under it
LANE_W, LANE_L = 0.0262, 0.095                          # dam's face to the rail's; its length
SLIT = 0.0006                                          # open over the rail and over the dam's lip, all along the lane
LANE_HOLD = 0.88                                       # h over the lane's rear half against its mouth, after those leaks; lane_leak() works it out, layout.py checks
SLOTS = 7.6e-4                                           # m2 open in the baffle to the board's top, fit gaps and the clamp bar's hole included; boxcheck.py measures the drawn one
LOW_SLOTS = 9.0e-4                                     # m2 open in the baffle to the gap under the board
VANE_LOSS = 2.0                                        # velocity heads lost in the vanes before the right fan, on the speed between them. A guess, 1.5 to 3; the sample print measures it (README.md, order of work)
GAP_END = 2.1                                          # heads lost where the gap under the board ends: its ways out are narrower than the gap (_gap_flow; layout.py compares)
LEFT_OPEN, REAR_DAM, DAM_LEAK = (210, 261), (100, 186), 0.04      # along the board, mm: where the gap's left edge has a grille before it; where a printed strip closes the rear edge, so that more goes past relay K1; what still gets over it
ROOF = 0.050                                            # board to lining


def head(speed, q, share=SHARE):
    """Pressure left at flow q (m3/s) and that share of full speed, Pa."""
    return share * FAN["pa"] * speed ** 2 - share * FAN["pa"] * speed * q / (share * FAN["cfm"] * CFM)


def noise(speed, fans=2):
    return FAN["dba"] + 50 * math.log10(speed) + 10 * math.log10(fans)


def flow_at(loss, p, top=0.1):
    lo, hi = 0.0, top
    for _ in range(50):
        q = (lo + hi) / 2
        lo, hi = (q, hi) if loss(q) < p else (lo, q)
    return lo


def tube(v, d, length, still=7.54):
    """Friction factor and h in a duct, better near its mouth (Gnielinski over Re 3000; laminar below).
    still: Nusselt number of a long flat duct with both walls hot; 4.86 with one."""
    re = v * d / NU
    f = (0.79 * math.log(max(re, 3000)) - 1.64) ** -2
    turb = f / 8 * (re - 1000) * PR / (1 + 12.7 * math.sqrt(f / 8) * (PR ** (2 / 3) - 1)) * (1 + (d / length) ** (2 / 3)) if re > 3000 else 0
    gz = re * PR * d / length
    return max(f, 96 / max(re, 1)), max(turb, still + 0.03 * gz / (1 + 0.016 * gz ** (2 / 3))) * KA / d


dyn = lambda q, a, k: k * RHO / 2 * (q / a) ** 2


def lane(q):
    v, d = q / (LANE_W * GAP), 2 * LANE_W * GAP / (LANE_W + GAP)
    f, h = tube(v, d, LANE_L)
    return (f * LANE_L / d + 1.5) * RHO / 2 * v * v, LANE_HOLD * h, v


def lane_leak(p, gap, steps=40):
    """The lane in short steps with both slits leaking, p before it and `gap` Pa where it ends: flow in, flow out, h over the rear half / h at the mouth."""
    a, d, dx = LANE_W * GAP, 2 * LANE_W * GAP / (LANE_W + GAP), LANE_L / steps

    def march(q):
        at, h = p - 1.5 * RHO / 2 * (q / a) ** 2, []
        for _ in range(steps):
            if q <= 0:
                return 1e9, 0.0, [1.0]                     # all lost on the way: more must come in
            f, x = tube(q / a, d, LANE_L)
            h.append(x)
            at -= f * dx / d * RHO / 2 * (q / a) ** 2
            for back in (0.0, gap):                        # over the lip to the board's top, over the rail to the gap
                q -= math.copysign(0.65 * SLIT * dx * math.sqrt(2 * abs(at - back) / RHO), at - back)
        return at, q, h
    lo, hi = 1e-6, 0.01
    for _ in range(50):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if march(m)[0] > gap else (lo, m)
    _, out, h = march(lo)
    return lo, out, sum(h[steps // 2:]) / (steps - steps // 2) / h[0]


def under(q):
    """Loss with the slots, h, speed, and what the gap itself takes from the lane's end on."""
    v, d = q / ((WIDE - LANE_W) * GAP), 2 * GAP
    f, h = tube(v, d, LONG)
    gap = (f * (LONG - LANE_L) / d + GAP_END) * RHO / 2 * v * v
    return gap + f * LANE_L / d * RHO / 2 * v * v + dyn(q, 0.65 * LOW_SLOTS, 1.0), h, v, gap


GAPS = {}


def gap_flow(q_under, q_lane, d=2.5):
    """Speed in the gap under the board, on cells of d mm: x, y, speed. Friction and the turn out at the rear edge beside its dam and at the left edge before the grille; walls: the lane's rail,
    the dam, the heatsink's corner. No inertia: a jet spreads at once here, so near the lane's end and at the strip's front corner this is a guess. The pattern hardly
    changes with the flow, so it is solved once and scaled."""
    global np
    import numpy as np
    if d not in GAPS:
        GAPS[d] = _gap_flow(0.0075, 0.0026, d)
    x, y, v = GAPS[d]
    return x, y, v * (q_under + q_lane) / 0.0101


def _gap_flow(q_under, q_lane, d):
    import scipy.sparse as sp
    from scipy.sparse.linalg import spsolve
    x, y = np.meshgrid(np.arange(-10 + d / 2, 290, d), np.arange(-36.5 + d / 2, 190, d))
    on = ~((x < 130) & (y < 0)); n = on.sum(); ids = -np.ones(on.shape, int); ids[on] = np.arange(n)
    wall = np.ones(on[:-1].shape, bool); wall[np.searchsorted(y[:, 0], 25) - 1, x[0] < 95] = False
    ex, ey = on[:, :-1] & on[:, 1:], on[:-1] & on[1:] & wall
    vx, vy, src = np.full(ex.shape, 3.0), np.full(ey.shape, 3.0), np.zeros(on.shape)
    for m, q in (((x < d - 10) & (y > 25), q_under), ((x < d - 10) & (y > 0) & (y < 25), q_lane)): src[m] = q / m.sum()
    edges = (np.where(x > 290 - d, np.where((y > REAR_DAM[0]) & (y < REAR_DAM[1]), DAM_LEAK, 1.0), 0.0), ((y < d - 36.5) & (x > LEFT_OPEN[0]) & (x < LEFT_OPEN[1])).astype(float)); ways = edges[0] + edges[1]
    out, D, dh = np.full(on.shape, 3.0), d * 1e-3, 2 * GAP

    def ease(v):                                       # speed per Pa/m
        v = np.maximum(abs(v), 0.05); re = v * dh / NU
        return dh / (np.maximum((0.79 * np.log(np.maximum(re, 3000)) - 1.64) ** -2, 96 / re) * RHO / 2 * v)
    for _ in range(60):
        kx, ky = ease(vx), ease(vy)
        i, j = np.r_[ids[:, :-1][ex], ids[:-1][ey]], np.r_[ids[:, 1:][ex], ids[1:][ey]]; w = np.r_[kx[ex], ky[ey]] * GAP
        go = ways * GAP * D / (RHO / 2 * np.maximum(out, 0.05))
        net = sp.coo_matrix((np.r_[w, w, -w, -w], (np.r_[i, j, i, j], np.r_[i, j, j, i])), (n, n)).tocsr()
        p = np.zeros(on.shape); p[on] = spsolve((net + sp.diags(go[on])).tocsc(), src[on])
        vx = (vx + np.where(ex, kx * (p[:, :-1] - p[:, 1:]) / D, 0)) / 2; vy = (vy + np.where(ey, ky * (p[:-1] - p[1:]) / D, 0)) / 2
        out = np.where(ways > 0, np.sqrt(np.maximum(out * p / (RHO / 2 * np.maximum(out, 0.05)), 0)), 3.0)
    left = (p * go)[ways > 0].sum() - src.sum()
    assert abs(left) < 0.01 * src.sum(), "the gap's flow does not balance"
    GAPS['pa'] = p[(x < d - 10) & (y > 25)].mean()      # Pa at the front, for 10.1 l/s
    a, b = np.zeros(on.shape), np.zeros(on.shape); a[:, :-1] += vx / 2; a[:, 1:] += vx / 2; b[:-1] += vy / 2; b[1:] += vy / 2
    return x, y, np.where(on, np.hypot(a, b), 0)


def over(q):
    v = q / (WIDE * ROOF * 0.55)
    f, h = tube(v, 2 * ROOF, LONG)
    return dyn(q, 0.65 * SLOTS, 1.0), h, v


def coil_path(q, g):
    """From the fan to the outside: the slice of its outlet the duct takes, the opening in the skirt, across to the jets, the jets, under the winding, out. q goes through the jets;
    what the shield's drains lose from the closed space comes on top, up to there. Pa."""
    ch = q / (0.312 * 0.005)
    rim = 2 * math.pi * 0.122 * (g["GLASS_Z"] - g["MICA"] - g["RIM_TOP"]) * 1e-3
    after = (RHO / 2 * (q / g["a_jet"] / 0.65) ** 2
            + 12 * MU * 0.047 * ch / 0.005 ** 2 + RHO / 2 * ch ** 2 + dyn(q, rim, 1.5) + dyn(q, g["a_out"], 1.5))
    t = q + drained(after, g)
    return after + dyn(t, g["a_slice"], 1.0) + dyn(t, g["a_skirt"], 1.5) + dyn(t, 0.110 * g["PLENUM"] * 1e-3, 1.5), t - q


def drained(pa, g):
    """Air lost through the shield's open drains (before 2026-12-26 left out)."""
    return 0.6 * g["a_drain"] * math.sqrt(2 * pa / RHO)


def winding(q, watts, factor, air, g):
    """Coil copper, C: Martin 1977 jet array, as R43's coil_thermal.py."""
    hd0, pitch = g["HD"], g["PITCH"]
    f = math.pi * hd0 ** 2 / (4 * pitch ** 2)
    hd, sf = 6.0 / hd0, math.sqrt(f)
    k = (1 + (hd / (0.6 / sf)) ** 6) ** -0.05
    gg = 2 * sf * (1 - 2.2 * sf) / (1 + 0.2 * (hd - 6) * sf)
    h = factor * k * gg * (q / g["a_jet"] * hd0 * 1e-3 / NU) ** (2 / 3) * PR ** 0.42 * KA / (hd0 * 1e-3)
    rise = watts / (RHO * CP * q)
    return air + rise / 2 + watts / (h * g["a_open"]), rise, h


def right_fan(g, speed=SPEED, share=SHARE, openings=1.0):
    """The space's pressure and the four flows, and what the drains lose."""
    lo, hi = 0.0, FAN["pa"]
    for _ in range(40):
        p = (lo + hi) / 2
        low = flow_at(lambda x: under(x)[0], p)
        q = dict(lane=flow_at(lambda x: lane(x)[0], p - under(low)[3]), under=low, over=flow_at(lambda x: over(x)[0], p),
                 coil=flow_at(lambda x: coil_path(x, {**g, "a_out": g["a_out"] * openings})[0], p))
        q["drains"] = coil_path(q["coil"], {**g, "a_out": g["a_out"] * openings})[1]
        board = q["lane"] + q["under"] + q["over"]
        outside = dyn(board, g["A_OUT"] * openings, 1.0)     # the board's three ways share its outlet; taken off below
        total = board + q["coil"] + q["drains"]
        lo, hi = (p, hi) if head(speed, total, share) - dyn(total, g["A_IN"] * openings, VANE_LOSS) - outside > p else (lo, p)
    return p, q


def left_fan(sink_flow, speed=SPEED, share=SHARE, openings=1.0):
    return sink_flow(FAN["pa"] * speed ** 2, FAN["cfm"] * speed, derate=share, grille=0.65 * openings)


def board_h(q):
    """h all over (mean of both faces), under the lane, and on the board's top."""
    top = over(q["over"])[1]
    return (under(q["under"])[1] + top) / 2, lane(q["lane"])[1], top


# Solved with the board's own heat model, ../heat-1800/lane.txt: air C, h of the rest (both faces), h under the lane, h on top of the lane, C to spare at the tightest spot
SOLVED = [(41, 16, 55, 8, 8.0), (41, 15, 53, 8, 6.0), (41, 14, 51, 8, 3.9), (41, 13, 46, 8, -0.2), (41, 14, 48, 7, 1.6),
          (41, 13, 46, 7, -0.9), (41, 12, 44, 7, -3.7), (41, 11, 40, 7, -8.2), (45, 14, 50, 5, -2.7), (45, 14, 42, 5, -7.4),
          (45, 14, 35, 5, -12.2), (45, 12, 50, 5, -5.6), (45, 12, 42, 5, -10.6), (40, 12, 42, 5, -5.8), (45, 12, 35, 5, -15.8),
          (45, 10, 50, 5, -9.1), (45, 10, 42, 5, -14.5), (45, 10, 35, 5, -20.1), (45, 10, 28, 5, -26.7), (45, 8, 42, 5, -19.5),
          (45, 8, 35, 5, -25.8), (45, 8, 28, 5, -33.1)]


FIT = []


def spare(air, rest, lane_h, top):
    """C to spare at the board: a least-squares fit through all solved cases in 1/h, taken worse by its largest error; 1 C lost per C of hotter air. h past the strongest solved
    case counts as that case; past the weakest: None. (Until 2026-12-27 it was the nearest weaker case, in steps of 2 C and more.)"""
    row = lambda r, l, o: [1, 1 / r, 1 / l, 1 / o]
    of = lambda c, q: sum(u * v for u, v in zip(c, q))
    if not FIT:                                        # normal equations by hand: KiCad's Python has no numpy
        a, b = [row(*q[1:4]) for q in SOLVED], [q[4] + q[0] - 41 for q in SOLVED]
        m = [[sum(r[i] * r[j] for r in a) for j in range(4)] + [sum(r[i] * y for r, y in zip(a, b))] for i in range(4)]
        for i in range(4):
            m[i] = [v / m[i][i] for v in m[i]]
            m = [r if k == i else [u - r[i] * v for u, v in zip(r, m[i])] for k, r in enumerate(m)]
        c = [r[4] for r in m]; FIT.extend((c, max(abs(of(c, q) - y) for q, y in zip(a, b))))
    if rest < 8 or lane_h < 28 or top < 5:
        return None
    return of(FIT[0], row(min(rest, 16), min(lane_h, 55), min(top, 8))) - FIT[1] - (air - 41)
