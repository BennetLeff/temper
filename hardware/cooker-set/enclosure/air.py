"""Air through the box with two fans, San Ace 9GA0812P1G61, 80 x 38 mm. Plain sums; layout.py and corners.py use them. Nothing here is measured.
Left fan: the heatsink (sink.py has its heat). Right fan: one pressurised space at the front that feeds five ways:
  lane    under the transistors' copper, between the dam and one rail: fast. It ends in the gap under the board
  under   the rest of the gap under the board, let in by low slots in the baffle; free at the rear
  over    the board's top, through high slots in the baffle
  guide   on the board's top along the transistors' pins, under a printed lid below the clamp bar (box.py, top_guide): fast, since R3 of the board. Open at its end
  coil    the top slice of the fan's own outlet, and a scoop in the lining's front edge below it, over the shield, into the closed space under the jet plate
The slots are where the air is shared out, so what the gap leaks further on does not matter much.
Both fans get one speed signal from J15 and each has its own speed input (J10, J15)."""
import math
RHO, CP, MU, KA, NU, PR, CFM = 1.09, 1005.0, 1.95e-5, 0.0285, 1.8e-5, 0.71, 4.719e-4
FAN = dict(name="San Ace 9GA0812P1G61", pa=480.0, cfm=100.6, amps=1.2, dba=60.0, rpm=10500)     # maker's page, read 2026-12-24
SHARE = 0.7                                             # of a straight line between those two figures
SPEED = 1.0                                             # at full power, always: the board needs it and has no sensor to ask for it
WIDE, LONG, GAP = 0.226, 0.290, 0.010                   # the board across and along the air; the gap under it
LANE_W, LANE_L = 0.0266, 0.095                          # dam's face to the rail's; its length
SLIT = 0.0006                                          # open over the rail and over the dam's lip, all along the lane
LANE_HOLD = 0.88                                       # h over the lane's rear half against its mouth, after those leaks; lane_leak() works it out, layout.py checks
GUIDE_X, GUIDE_Y, GUIDE_H = (-12.0, 113.0), (7.9, 22.3), 0.0044       # the printed guide on the board: its length, between its walls, mm; from the board to its lid, m
GUIDE_SLIT, GUIDE_ROUGH = 0.0003, 0.8                  # m, open under both of its walls, all along; share of a smooth duct's h that is believed: parts up to 1.5 high stand in it
SLOTS = 7.6e-4                                           # m2 open in the baffle to the board's top, fit gaps and the clamp bar's hole included; boxcheck.py measures the drawn one
LOW_SLOTS = 9.0e-4                                     # m2 open in the baffle to the gap under the board
VANE_LOSS = 2.0                                        # velocity heads lost in the vanes before the right fan, on the speed between them. A guess, 1.5 to 3; the sample print measures it (README.md, order of work)
JET_CD = 0.65                                          # flow through the jet holes against the ideal, a cautious figure: NASA CR-3373 (Florschuetz, Metzger, Truman 1981), table 2.1, measured 0.73 to 0.85, at three times our speed or more
MOUTH_LOSS = 1.5                                       # velocity heads lost in the opening from the coil's duct into the space under the jet plate
WIRE_D, TURN_STEP = 2.35, dict(inner=3.815, outer=3.31)      # the winding, mm: wire, and from turn to turn (../coil/cad.py)
WOUND = dict(inner=(32.0, 81.5), outer=(94.5, 119.3))        # copper from, to, mm
MISS = 0.2                                             # share of the jets' air that rises past the turns. The former's web closes the ring between the sections; 4 % of the open ways are left (../coil/check.py), the rest is for the edges, a guess
MICA_U = 50.0                                          # W/m2K from the glass to the mica that lies against it: a guess, for 1 mm of poor contact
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


def guide(p, n=60, slit=None):
    """The guide on the board's top, p Pa before it and the box's own pressure round it: flow in and out, m3/s, h over its length by x, mm: (x, h). Marched like lane_leak(); air is lost under both walls."""
    a = (GUIDE_Y[1] - GUIDE_Y[0]) * 1e-3 * GUIDE_H; long = (GUIDE_X[1] - GUIDE_X[0]) * 1e-3; d, dx = 4 * a / (2 * (a / GUIDE_H + GUIDE_H)), long / n; slit = GUIDE_SLIT if slit is None else slit

    def march(q):
        at, h = p - 1.5 * RHO / 2 * (q / a) ** 2, []
        for _ in range(n):
            if q <= 0: return 1e9, 0.0, [1.0]
            f, x = tube(q / a, d, long); h.append(GUIDE_ROUGH * x)
            at -= f * dx / d * RHO / 2 * (q / a) ** 2
            q -= math.copysign(0.65 * 2 * slit * dx * math.sqrt(2 * abs(at) / RHO), at)
        return at, q, h
    lo, hi = 1e-7, 0.01
    for _ in range(50): m = (lo + hi) / 2; lo, hi = (m, hi) if march(m)[0] > 0 else (lo, m)
    _, out, h = march(lo)
    return lo, out, ([GUIDE_X[0] + (i + 0.5) * dx * 1e3 for i in range(len(h))], h)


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
    GAPS['field'] = (x, y, vx, vy, out, ways, src, on)   # for bead_place.py
    a, b = np.zeros(on.shape), np.zeros(on.shape); a[:, :-1] += vx / 2; a[:, 1:] += vx / 2; b[:-1] += vy / 2; b[1:] += vy / 2
    return x, y, np.where(on, np.hypot(a, b), 0)


def board(q):
    """All the air that passes the board, m3/s"""
    return q["lane"] + q["under"] + q["over"] + q["guide"]


def over(q):
    v = q / (WIDE * ROOF * 0.55)
    f, h = tube(v, 2 * ROOF, LONG)
    return dyn(q, 0.65 * SLOTS, 1.0), h, v


def coil_path(q, g):
    """From the fan to the outside: the slice of its outlet the duct takes, the opening in the skirt, across to the jets, the jets, under the winding, out. q goes through the jets;
    what the shield's drains lose from the closed space comes on top, up to there. Pa."""
    ch = q / (0.312 * 0.005)
    rim = 2 * math.pi * 0.122 * (g["GLASS_Z"] - g["MICA"] - g["RIM_TOP"]) * 1e-3
    after = (RHO / 2 * (q / g["a_jet"] / JET_CD) ** 2
            + 12 * MU * 0.047 * ch / 0.005 ** 2 + RHO / 2 * ch ** 2 + dyn(q, rim, 1.5) + dyn(q, g["a_out"], 1.5))
    t = q + drained(after, g)
    return after + dyn(t, g["a_slice"], 1.0) + dyn(t, g["a_skirt"], MOUTH_LOSS) + dyn(t, 0.110 * g["PLENUM"] * 1e-3, 1.5), t - q


def drained(pa, g):
    """Air lost through the shield's open drains (before 2026-12-26 left out)."""
    return 0.6 * g["a_drain"] * math.sqrt(2 * pa / RHO)


def martin(v, d, f, cd):
    """h under an array of round jets, Martin 1977, as printed by Zuckerman and Lior 2006 (Advances in Heat Transfer 39, appendix), with their change for sharp-edged holes. For Re 2000 to 100 000, hole share f
    0.004 to 0.04, distance 2 to 12 holes; ours is at Re 900, so outside. Until 2026-12-29 its factor 0.5 was missing here (and in R32's coil_thermal.py, where this came from): twice the true h."""
    c = math.sqrt(cd); d, f, re = d * c, f * cd, v * d / NU / c
    hd, sf = 6.0e-3 / d, math.sqrt(f)
    k = (1 + (hd / (0.6 / sf)) ** 6) ** -0.05
    return k * 2 * sf * (1 - 2.2 * sf) / (1 + 0.2 * (hd - 6) * sf) * 0.5 * re ** (2 / 3) * PR ** 0.42 * KA / d


def florschuetz(v, d, f, cross=0.05):
    """The same from measurements of sharp-edged holes: NASA CR-3373, eq. 5.1 and table 5.1, staggered holes. For Re 2500 to 70 000, 5 to 10 holes apart, 1 to 3 away. cross: speed of the used air across the jets, of theirs."""
    x, z = math.sqrt(math.pi / 4 / f), min(max(6.0e-3 / d, 1), 3)
    a, m, b, n = (c * x ** (i + j) * z ** k for c, i, j, k in ((1.87, -0.771, -0.999, -0.257), (0.571, 0.028, 0.092, 0.039), (1.03, -0.243, -0.307, 0.059), (0.442, 0.098, -0.003, 0.304)))
    return a * (v * d / NU) ** m * (1 - b * (z * cross) ** n) * PR ** (1 / 3) * KA / d


def jet_h(q, g):
    """Each section's h by both formulas."""
    d, v = g["HD"] * 1e-3, q / g["a_jet"]
    share = {k: n * math.pi / 4 * g["HD"] ** 2 / a for k, (n, a, _) in g["SECTIONS"].items()}
    return {k: (martin(v, d, f, JET_CD), florschuetz(v, d, f)) for k, f in share.items()}


def coil_heat(q, watts, jets, tin, g, rest=1.0, pan=100.0, miss=None):
    """The wound coil's heat balance: dict of the two sections' copper, C, the mica's, and the air's as it leaves. watts: with all copper at 100 C; it grows with the copper's temperature.
    Takes the air as it goes: from the jets onto the underside (the lower of the two formulas, times `jets`), up between the turns, over the winding under the mica, the inner section's over the outer.
    rest: how much of the sums for the turns' sides and for the winding's top is believed. The glass is 5 C under the pan and heats the mica, which heats the air and shines on the coil.
    Left out: heat into bars and former, heat along the wire from one section to the other."""
    mc, total, hs = RHO * CP * q, sum(n for n, _, _ in g["SECTIONS"].values()), jet_h(q, g)
    room, S = (g["GLASS_Z"] - g["MICA"] - g["RIM_TOP"]) * 1e-3 - 1.0e-3, []          # over the winding, which stands 1 mm over the former's rim
    inside = 0.0
    for k, (n, area, u) in g["SECTIONS"].items():
        a, m, (r0, r1) = area * 1e-6, mc * n / total, WOUND[k]
        past, step = m * (1 - (MISS if miss is None else miss)), TURN_STEP[k]
        re = past / (RHO * CP) / (a * (1 - WIRE_D / step)) * WIRE_D * 1e-3 / NU
        side = (0.3 + 0.62 * re ** 0.5 * PR ** (1 / 3) / (1 + (0.4 / PR) ** (2 / 3)) ** 0.25) * KA / (WIRE_D * 1e-3)      # round wire across the air (Churchill and Bernstein), at its speed between the turns
        plan = math.pi * (r1 ** 2 - r0 ** 2) * 1e-6
        over = inside + past / 2                              # what flows over this section: all that came from within, and half of its own that rose between its turns
        inside += m
        ht = tube(over / (RHO * CP) / (2 * math.pi * (r0 + r1) / 2e3 * room), 2 * room, (r1 - r0) * 1e-3, 4.86)[1]
        top, lid = rest * (plan - a) * ht, plan * ht          # the winding's top only where bars close it from below: elsewhere `side` has the wire's whole upper half already. The mica: all of it
        S.append((k, u, min(hs[k]) * jets * a, m, past * (1 - math.exp(-rest * side * a * (math.pi * WIRE_D / step - 1) / past)), top, lid, inside, 0.8 * 4 * 5.67e-8 * plan))
    T, mica, ug = {k: 100.0 for k in g["SECTIONS"]}, 85.0, MICA_U * sum(math.pi * (b * b - a * a) * 1e-6 for a, b in WOUND.values())
    for _ in range(300):
        came, gain, off = None, ug * (pan - 5 - mica), 0.0
        for k, u, jet, m, side, top, lid, flow, shine in S:
            t = T[k]
            qj = jet * (t - tin) / (1 + jet / 2 / m)
            t1 = tin + qj / m; qs = side * (t - t1); t2 = t1 + qs / m
            mix = t2 if came is None else (m * t2 + (flow - m) * came) / flow
            cut = flow / (flow + (top + lid) / 2)
            qt, qm, qr = top * cut * (t - mix), lid * cut * (mica - mix), shine * ((t + mica) / 2 + 273) ** 3 * (t - mica)
            came, gain = mix + (qt + qm) / flow, gain + qr - qm
            d = (watts * u * (1 + 0.00393 * (t - 25)) / (1 + 0.00393 * 75) - qj - qs - qt - qr) / (jet + side + top + 0.3)
            T[k] += 0.5 * d; off = max(off, abs(d))
        mica += 0.5 * gain / (ug + 1); off = max(off, abs(gain / ug))
        if off < 0.005: break
    return dict(T, mica=mica, air=came)


def winding(q, watts, factor, air, g, rest=1.0, pan=100.0):
    """Coil copper, C, of the hotter section; the air's rise from `air` to where it leaves the coil."""
    r = coil_heat(q, watts, factor, air, g, rest, pan)
    return max(r[k] for k in g["SECTIONS"]), r["air"] - air


def right_fan(g, speed=SPEED, share=SHARE, openings=1.0):
    """The space's pressure and the five flows, and what the drains lose."""
    lo, hi = 0.0, FAN["pa"]
    for _ in range(40):
        p = (lo + hi) / 2
        low = flow_at(lambda x: under(x)[0], p)
        q = dict(lane=flow_at(lambda x: lane(x)[0], p - under(low)[3]), under=low, over=flow_at(lambda x: over(x)[0], p), guide=guide(p)[0],
                 coil=flow_at(lambda x: coil_path(x, {**g, "a_out": g["a_out"] * openings})[0], p))
        q["drains"] = coil_path(q["coil"], {**g, "a_out": g["a_out"] * openings})[1]
        outside = dyn(board(q), g["A_OUT"] * openings, 1.0)     # the board's four ways share its outlet; taken off below
        total = board(q) + q["coil"] + q["drains"]
        lo, hi = (p, hi) if head(speed, total, share) - dyn(total, g["A_IN"] * openings, VANE_LOSS) - outside > p else (lo, p)
    return p, q


def left_fan(sink_flow, speed=SPEED, share=SHARE, openings=1.0):
    return sink_flow(FAN["pa"] * speed ** 2, FAN["cfm"] * speed, derate=share, grille=0.65 * openings)


def board_h(q):
    """h all over (mean of both faces), under the lane, and on the board's top."""
    top = over(q["over"])[1]
    return (under(q["under"])[1] + top) / 2, lane(q["lane"])[1], top
