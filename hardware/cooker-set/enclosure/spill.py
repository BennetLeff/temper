#!/usr/bin/env python3
"""Where spilled water goes: python3 spill.py [--break WHAT] (needs numpy; about 25 s). Weir and orifice formulas only; nothing here is a test or a rating. Every size comes from dims.py and cut/frame.json,
which box.py builds the parts from; wet.py measures the finished parts against them.
1. On the deck: over which edge half a litre leaves, tilted every way, with a pan standing on the glass and without. 0.5 l in 15 s is about what the kitchen-appliance standards pour (read second-hand, not from the standard).
2. In the tray under the coil, if that much water got past the glass: how deep it stands at the coil's air inlet, the one low opening into the box, with every drain open and with any one blocked.
3. If the glass fails while the fans run: air holds the water up on the jet plate, round the live coil, and it leaves by the coil air's two outlets.
4. The louvres: from how flat an angle a drop gets straight through; the upright vanes before the right fan: what they stop, with drops.txt.
5. The three buttons under their sheet: tolerances.
6. The foam under the deck's edge: squeeze and force.
WHAT puts one thing back as it was drawn earlier on 2026-12-26 and must fail: rail, joints, drains, blocked (only the two drains, large ones), outlet, buttons, sill (the coil air inlet's sill 1.2 lower), fence (none round the live posts), trough (the gutter and the channel of 2026-12-26 over the mains inlet), vanes (louvres before the right fan). Exit 1 on any FAIL."""
import math, os, re, sys
import numpy as np
sys.dont_write_bytecode = True
import air, dims as D
from dims import F, OUT

BREAK = sys.argv[sys.argv.index("--break") + 1] if "--break" in sys.argv else ""
assert BREAK in ("", "rail", "joints", "drains", "blocked", "outlet", "buttons", "sill", "fence", "trough", "vanes"), BREAK
fails = 0


def check(ok, text):
    global fails
    fails += not ok
    print(("PASS " if ok else "FAIL ") + text)


STEP, G, WEIR, HOLE = 2.0, 9.81, 1.7, 0.6                               # grid, mm; m/s2; broad edge, m^0.5/s; sharp hole
WAYS = np.arange(0, 360, 2.0 if not BREAK else 8.0)                                    # downhill direction, degrees: 0 to the front, 90 to the left, 180 to the rear, 270 to the right
SX, SY = -np.cos(np.radians(WAYS)), -np.sin(np.radians(WAYS))           # how much deeper per mm toward the rear, toward the right, times tan(tilt)


def way(a):
    k = {0: "forward", 90: "left", 180: "back", 270: "right"}
    n = 90 * round(a / 90) % 360
    d = (a - n + 180) % 360 - 180
    return k[n] if d == 0 else f"{abs(d):.0f} deg off {k[n]} toward {k[(n + (90 if d > 0 else -90)) % 360]}"


TABLE = {}


def volumes(x, y, z, deg):
    """Surface height against the water held, ml, one row for each way."""
    k = (id(z), deg)
    if k not in TABLE:
        t, N = math.tan(math.radians(deg)), 400
        H, V = np.empty((len(WAYS), N)), np.empty((len(WAYS), N))
        for i, (sx, sy) in enumerate(zip(SX * t, SY * t)):
            f = np.sort(z - sx * x - sy * y); c = np.r_[0, np.cumsum(f)]
            H[i] = np.linspace(f[0], f[0] + 24, N); m = np.searchsorted(f, H[i])
            V[i] = (m * H[i] - c[m]) * STEP ** 2 * 1e-3
        TABLE[k] = H, V
    return TABLE[k]


def fill(x, y, z, deg, outlets, ml, seconds, after=20.0, dt=0.1):
    """Water poured at an even rate on a tilted floor of cells (x, y, z), its surface level everywhere. outlets(rel) gives the flow table: from a function for the surface's height above a point (one row for each way),
    an array [way, outlet, level] in ml/s. Returns what left by each outlet, the highest surface, the largest flows, and what stays."""
    t = math.tan(math.radians(deg))
    H, V = volumes(x, y, z, deg); N = H.shape[1]
    Q = outlets(lambda ex, ey, ez: H[:, None, :] - (ez - t * (SX[:, None] * ex + SY[:, None] * ey))[:, :, None])
    r = np.arange(len(WAYS)); v = np.zeros(len(r)); out = np.zeros(Q.shape[:2]); top = np.full(len(r), -99.0); most = np.zeros(Q.shape[:2])
    for n in range(int((seconds + after) / dt)):
        if n * dt < seconds:
            v = v + ml / seconds * dt
        i = np.clip((V < v[:, None]).sum(1), 1, N - 1)
        k = np.clip((v - V[r, i - 1]) / np.maximum(V[r, i] - V[r, i - 1], 1e-9), 0, 1)
        top = np.maximum(top, H[r, i - 1] + k * (H[r, i] - H[r, i - 1]))
        q = Q[r, :, i - 1] * (1 - k[:, None]) + Q[r, :, i] * k[:, None]
        most = np.maximum(most, q)
        q = q * dt * np.minimum(1, v / np.maximum(q.sum(1) * dt, 1e-12))[:, None]
        v = v - q.sum(1); out += q
    return out, top, most, v


cells = lambda a, b: np.arange(a + STEP / 2, b, STEP)
print("1. On the deck. Rail " + f"{D.RAIL:.0f} high; overflows, down to the deck: " + "; ".join(f"{s} " + ", ".join(f"{a:.0f} to {b:.0f}" for a, b in v) for s, v in D.OVERFLOW.items()))
IX = (OUT[0] + D.RAIL_T["front"], OUT[1] - D.RAIL_T["rear"], OUT[2] + D.RAIL_T["left"], OUT[3] - D.RAIL_T["right"])
SINK = D.TOP - D.GZ - D.GT                                             # the glass lies this much lower
OLD = {"left": lambda s: 3.0 if -60 < s < 110 else 7.0, "right": lambda s: 0.0 if 95 < s < 125 else 7.0}      # as in the files sent for prices; the text said 3 for the right side
crest = (lambda side, s: OLD.get(side, lambda s: 7.0)(s)) if BREAK == "rail" else D.rail_top
flow_over = [n for n in ("overflow", "mains inlet", "front", "elsewhere")]
EDGE = [(side, x, y, y) for side, x in (("front", IX[0]), ("rear", IX[1])) for y in cells(IX[2], IX[3])] + [(side, x, y, x) for side, y in (("left", IX[2]), ("right", IX[3])) for x in cells(IX[0], IX[1])]
EX, EY = np.array([e[1] for e in EDGE]) - D.AX, np.array([e[2] for e in EDGE]) - D.AY
EZ = np.array([crest(e[0], e[3]) for e in EDGE])
T_ = D.TROUGH
ga, gb = T_["y"][0], T_["y"][1] - T_["lip"][0]                           # the trough's open and closed end


def lands(side, s):
    o = D.OPENINGS["mains inlet"]
    return "mains inlet" if side == "rear" and o[1] - 3 < s < o[2] + 3 else "front" if side == "front" else "overflow" if crest(side, s) < D.RAIL else "elsewhere"


SIDE = np.array([e[0] for e in EDGE])
KIND = np.array([flow_over.index(lands(e[0], e[3])) for e in EDGE])
gx, gy = np.meshgrid(cells(IX[0], IX[1]) - D.AX, cells(IX[2], IX[3]) - D.AY, indexing="ij")
gz = np.where((abs(gx) < D.GY / 2) & (abs(gy) < D.GX / 2), -SINK, 0.0)
knob = np.hypot(gx + D.AX - D.KNOB[0], gy + D.AY - D.KNOB[1]) < 25                       # it stands on the deck and takes up room there
CLEAR = {p: tuple(q[(np.hypot(gx, gy) >= p) & ~knob] for q in (gx, gy, gz)) for p in (110.0, 0.0)}      # floor left clear by a pan of that radius and the knob


def pour(deg, seconds=15.0, pan=110.0, hold=0.0, share=1.0, ml=500.0, shut=(), corner=False):
    """hold: how far water stands up at an overflow before it runs. share: of the weir formula's flow. Returns ml over each kind of edge, room left under the rail, ml/s over the inlet's stretch, ml that stays. shut: sides whose overflows a cloth closes; corner: only the one at the rear left corner is closed."""
    ez = np.where((EZ < D.RAIL) & (np.isin(SIDE, list(shut)) | (corner & (SIDE == "left") & (EX + D.AX > D.OVERFLOW["left"][-1][0]))), D.RAIL, EZ + hold * (EZ < D.RAIL))

    def outlets(above):
        h = np.maximum(above(EX, EY, ez), 0) * 1e-3
        q = share * WEIR * STEP * 1e-3 * h ** 1.5 * 1e6
        return np.stack([q[:, KIND == k].sum(1) for k in range(len(flow_over))], 1)
    out, top, most, stays = fill(*CLEAR[pan], deg, outlets, ml, seconds)
    t = math.tan(math.radians(deg))
    high = EZ >= D.RAIL
    room = (EZ[high] - t * (SX[:, None] * EX[high] + SY[:, None] * EY[high])).min(1) - top
    e = (SIDE == "rear") & (EY + D.AY > ga) & (EY + D.AY < gb)
    h = np.maximum(top[:, None] - ez[e] + t * (SX[:, None] * EX[e] + SY[:, None] * EY[e]), 0) * 1e-3
    pour.into = EY[e] + D.AY, share * WEIR * STEP * 1e-3 * h ** 1.5 * 1e6          # what falls into the trough at the highest water, along it, ml/s
    return out, room, most[:, 1], stays


def said(deg, **k):
    out, room, rate, stays = pour(deg, **k)
    w = out[:, 1:].sum(1).argmax()
    if out[w, 1:].sum() < 0.05:
        i = room.argmin()
        return f"nothing over the rail; {room[i]:.1f} to spare under its top at the least ({way(WAYS[i])})", out, room
    return "over the rail " + ", ".join(f"{out[:, k].max():.1f} ml {n} ({way(WAYS[out[:, k].argmax()])})" for k, n in ((1, "above the mains inlet"), (2, "over the front"), (3, "elsewhere")) if out[:, k].max() >= 0.05), out, room


for deg in (0.0, 0.5, 1.0):
    for pan, what in ((110.0, "220 mm pan on the glass"), (0.0, "no pan")):
        text, out, room = said(deg, pan=pan)
        check(out[:, 1:].max() < 0.05 and room.min() >= 1.0, f"0.5 l in 15 s, {deg:.1f} deg every way, {what}: {text}; 1.0 wanted")
fast = [s for s in (15, 10, 6, 5, 4, 3) if pour(1.0, s)[0][:, 1:].max() < 0.05]
steep = [d / 10 for d in range(10, 18) if pour(d / 10)[0][:, 1:].max() < 0.05]
check(bool(fast) and min(fast) <= 6 and bool(steep) and max(steep) >= 1.3, "the rail holds 0.5 l at 1 degree " + (f"poured in {min(fast)} s or slower ({500 / min(fast):.0f} ml/s)" if fast else "at no pour rate") + ", and in 15 s up to " + (f"{max(steep):.1f} degrees" if steep else "no tilt of 1 or more") + "; 6 s and 1.3 wanted")
print("Limits, one thing changed at a time from 0.5 l in 15 s at 1 degree with a 220 mm pan (enclosure/README.md has them in a table):")
for what, deg, k in (("1.0 l in 15 s", 1.0, dict(ml=1000)), ("1.5 l in 15 s", 1.0, dict(ml=1500)), ("2 l in 10 s", 1.0, dict(ml=2000, seconds=10)), ("0.5 l in 2 s", 1.0, dict(seconds=2)), ("1.5 degrees", 1.5, {}), ("2 degrees", 2.0, {}),
                     ("a cloth over the left overflows", 1.0, dict(shut=("left",))), ("over the rear one", 1.0, dict(shut=("rear",))), ("over both", 1.0, dict(shut=("left", "rear")))):
    print(f"  -- {what}: {said(deg, **k)[0]}")
q_ = 500 / 15 * 1e-6 / (2 * math.pi)
jump = 0.73 * q_ ** (5 / 8) * 1e-6 ** (-3 / 8) * G ** (-1 / 8) * 1e3      # Bohr, Dimon and Putkaradze 1993: where a falling stream's fast film turns into slow, deep water
print(f"  -- a stream spreads as a fast thin film for about {jump:.0f} mm round where it lands (70 by the outside reviewer's sum): landing nearer than that to the rail it can shoot over. None of the sums above has that")
print(f"  -- overflows passing only 70 % of the formula's flow: {said(1.0, share=0.7)[0]}")
old = BREAK == "trough"
DEEP_W, SHELF_W = T_["out"] - T_["lip"][0], D.RAIL_T["rear"] - T_["inner"]          # widths of its deep part, outside the wall, and of its shelf over the deck's edge
LIP = D.TOP + T_["lip"][1]
if old:                                                                             # its best part: the gutter in the rail's top, 2.7 wide; the channel outside carried about 0.45 more
    DEEP_W, SHELF_W, LIP = 2.7, 1e-6, D.TOP + 5.5
FALL = ((T_["z"][1] - T_["z"][0]) if not old else 2.6) / (T_["y"][1] - T_["y"][0])
bed = lambda y: (T_["z"][0] if not old else D.TOP + 0.8) + FALL * (y - ga)
STEP_UP = D.TOP + sum(T_["shelf"]) / 2                                               # the shelf's middle


def wet_part(h, y):
    """Areas and hydraulic radii, mm, of both parts of the trough with the water h deep over its floor at y."""
    a1, h2 = DEEP_W * h, np.maximum(h + bed(y) - STEP_UP, 0)
    return (a1, a1 / (DEEP_W + 2 * h)), (SHELF_W * h2, SHELF_W * h2 / (SHELF_W + h2))


def carries(h, y, slope):
    """ml/s at that depth, held back by friction alone: a thin film's law or Manning's with n 0.012, whichever is slower."""
    return sum(a * 1e-6 * np.minimum(G * slope * (r * 1e-3) ** 2 / 3e-6, (r * 1e-3) ** (2 / 3) * np.sqrt(slope) / 0.012) for a, r in wet_part(h, y)) * 1e6


DEEP_H = np.linspace(0.02, 16, 800)


def section_(y):
    """At y, for every depth: area, m2; width at the surface, m; the water's push on the section over its weight, m3; what critical flow carries, ml/s."""
    (a1, _), (a2, _) = wet_part(DEEP_H, y)
    h2 = np.maximum(DEEP_H + bed(y) - STEP_UP, 0); a = (a1 + a2) * 1e-6
    b = (DEEP_W + SHELF_W * (h2 > 0)) * 1e-3
    return a, b, (a1 * DEEP_H + a2 * h2) / 2 * 1e-9, np.maximum.accumulate(a * np.sqrt(G * a / b)) * 1e6


def trough(deg, times=1.0):
    """After pour(): least room between the water in the trough and its outer wall's top, over every way and all along, with `times` the water. From the open end, where the flow is critical, up the trough: the balance of push, slope and friction for a gutter fed all along;
    never less deep than friction alone or critical flow wants. The shelf's own way out round the corner is not counted."""
    y, q = pour.into; order = y.argsort(); t = math.tan(math.radians(deg)); room = np.full(len(WAYS), 99.0); total = q.sum(1) * times
    ys = y[order]; S_ = [section_(v) for v in ys]
    for i in np.flatnonzero(total > 0.01):
        slope = FALL - t * SY[i]
        if slope <= 0.002:
            room[i] = -9.0; continue
        run = np.cumsum(q[i][order][::-1])[::-1] * times                                     # ml/s that passes each place: all that fell in further up
        push = None
        for n, (yy, v, (a, b, m, crit)) in enumerate(zip(ys, run, S_)):
            if v < 1e-3:
                break
            force = m + (v * 1e-6) ** 2 / (G * a); c = min(np.searchsorted(crit, v), len(a) - 1)
            fr = carries(DEEP_H, yy, slope); k = max(c, min(np.searchsorted(fr, v), len(a) - 1))
            if push is not None:
                k = max(k, c + min(np.searchsorted(force[c:], push), len(a) - 1 - c))
            room[i] = min(room[i], LIP - bed(yy) - DEEP_H[k] - max(SX[i], 0) * t * (DEEP_W + SHELF_W))
            drag = slope * min((v / max(fr[k], 1e-6)), 1.0) ** (1 if v < fr[k] else 2)
            push = force[k] - a[k] * (slope - drag) * STEP * 1e-3
    return room, total


for deg, times, least, corner in ((2.0, 2.0, 1.0, False), (3.0, 2.0, 0.5, False), (2.0, 1.0, 0.5, True)):
    out = pour(deg, corner=corner)[0]; room, rate = trough(deg, times); i = room.argmin()
    check(room[i] >= least, f"the trough over the inlet with half a litre in 15 s at {deg:.0f} degrees, every way" + (", the overflow at the rear left corner blocked" if corner else "") + f": {out[:, 1].max():.1f} ml come over the rail there" + (f"; with {times:.0f} times the water that then comes" if times > 1 else "") + f", {rate.max():.1f} ml/s, {room[i]:.1f} is left under its outer wall's top at the least ({way(WAYS[i])}); {least} wanted")
most_ = max([k / 10 for k in range(2, 40) if trough(2.0, k / 10)[0].min() >= 0] or [0.0])
print(f"  -- it runs full at 2 degrees with {most_ * pour.into[1].sum(1).max():.1f} ml/s. All of it leaves at the rear left corner, 5.6 or more beside the inlet's flange, and runs down plain wall")
over_ = 1.5 * (pour.into[1].max() / (WEIR * STEP * 1e-3 * 1e6)) ** (2 / 3) * 1e3 / 1.5                          # highest water over the inner wall, mm
drop_ = D.TOP + D.RAIL - STEP_UP
reach = 2 * math.sqrt(2 / 3 * over_ * drop_)                                         # critical speed over the wall, sqrt(2/3 g h), then free fall
check(reach <= DEEP_W + SHELF_W, f"what comes over the inner wall, up to {over_:.1f} high, falls {reach:.1f} out before it meets the trough's floor; the trough is {DEEP_W + SHELF_W:.1f} wide")
for hold in (1.0, 2.0, 3.0):
    out, room, rate, _ = pour(1.0, hold=hold)
    left, r = trough(1.0)
    text = f"water standing {hold:.0f} up at the overflows before it runs, as it can by surface tension, and none of that counted for the rail: {out[:, 1].max():.1f} ml over the inlet's stretch, {rate.max():.1f} ml/s at most; " + (f"the trough has {left.min():.1f} to spare" if left.min() < 90 else "nothing reaches the trough")
    check(left.min() >= 0.5, text)

joints = {"front": 141.0, "rear": 141.0, "left": 110.0, "right": 110.0} if BREAK == "joints" else D.RAIL_JOINT
half = D.RAIL_LAP / 2
for side in ("front", "rear", "left", "right"):
    over = [(n, a, b) for n, (s, a, b, _) in D.OPENINGS.items() if s == side]
    near = min([(max(a - q, p - b), n) for p, q in D.OVERFLOW.get(side, []) for n, a, b in over] + [(99.0, "")])
    seam = min([max(p - s, s - q) for p, q in D.OVERFLOW.get(side, []) for s in D.SEAMS.get(side, ())] + [99.0])
    if side in D.OVERFLOW:
        check(near[0] >= 9 and seam >= 5, f"{side} overflows: " + (f"{near[0]:.0f} beside the nearest opening in that wall, the {near[1]}" if near[1] else "no opening in that wall") + (f"; {seam:.0f} from an upright joint" if seam < 99 else "") + "; 9 and 5 wanted")
    j = joints[side]
    near = min([(max(a - j, j - b) - half, n) for n, a, b in over] + [(99.0, "")]); wet = min([max(p - j, j - q) - half for p, q in D.OVERFLOW.get(side, [])] + [99.0])
    check(near[0] >= 3 and wet >= 3, f"{side} rail's joint, at {j:.0f}: " + (f"{near[0]:.0f} beside the {near[1]}" if near[1] else "no opening under it") + (f", {wet:.0f} from an overflow" if wet < 99 else "") + "; 3 wanted")

print("2. In the tray")
m0, m1, za, zb, zt = F["MOUTH"]
base = F["SHIELD"][5]
P = D.PIPE
if BREAK == "sill":
    za, zb = za - 1.2, zb - 1.2
FENCE = F["FENCE"][0]
drains, bore, wide_open = list(D.DRAINS), P["bore"], (P["flange"][0] - 2, P["flange"][1] - 2)
nozzle, rim, drop, reach = P["nozzle"], F["SHIELD"][4] + P["rim"] - base + 0.3, P["edge"], base - P["end"]      # the flange's face, 0.3 of print tolerance added
if BREAK in ("drains", "blocked"):
    drains = [(26, 197), (219, 280)]
if BREAK == "drains":                                                    # the 9 mm tubes, taken as 7 mm inside, under collars 0.6 high; the sill of that day, and its place
    bore, wide_open, nozzle, rim, drop, reach, m1, za, zb = (7.0, 7.0), (7.0, 7.0), 7.0, 0.6, 0.0, 65.3, 130, 71.2, 71.2
round_ = lambda s: 2 * (s[0] - s[1]) + math.pi * s[1]
area = lambda s: (s[0] - s[1]) * s[1] + math.pi / 4 * s[1] ** 2
sx_, sy_ = np.meshgrid(cells(14.5, 305), cells(19, 287), indexing="ij")
ins = np.array([D.in_skirt(q, 1.2) and all(math.dist(q, p) > FENCE for p in F["PILLARS"].values()) for q in zip(sx_.ravel(), sy_.ravel())])      # the posts' fences take up room
tx, ty = sx_.ravel()[ins], sy_.ravel()[ins]
c = F["COVER"]
tz = np.where((tx > c[0]) & (tx < c[1]) & (ty > c[2]) & (ty < c[3]), 1.6, 0.0)      # the G10 sheet lies there; its two holes hold the posts' fences
MY = np.linspace(m0, m1, 9); MZ = za + (zb - za) * (MY - m0) / (m1 - m0) - base
XM = D.SKIRT[0][0]
DX, DY = np.array([q[0] for q in drains], float), np.array([q[1] for q in drains], float)
FULL = HOLE * math.pi / 4 * nozzle ** 2 * 1e-6 * math.sqrt(2 * G * 0.9 * reach * 1e-3) * 1e6      # one nozzle with its pipe full


RIM = np.array([(x + FENCE * math.cos(a), y + FENCE * math.sin(a)) for x, y in F["PILLARS"].values() for a in np.radians(range(0, 360, 10))])


def tray(deg, seconds=15.0, blocked=None, ml=500.0, hold=0.0):
    """hold: how far water stands up at a drain's rim before it runs. Least room between the water and the coil's air inlet's sill, for each way. A drain passes what its rim, its bore's edge, its bore and its nozzle let through, whichever is least."""
    def outlets(above):
        h = np.maximum(above(DX, DY, np.full(len(DX), rim + hold)), 0) * 1e-3; d = drop * 1e-3
        q = np.minimum.reduce([WEIR * round_(wide_open) * 1e-3 * h ** 1.5, WEIR * round_(bore) * 1e-3 * (h + d) ** 1.5 * (h > 0), HOLE * area(bore) * 1e-6 * np.sqrt(2 * G * (h + d)) * (h > 0), np.full(h.shape, FULL * 1e-6)]) * 1e6 * (h > 0)
        if blocked is not None:
            q[:, blocked] = 0
        return q
    out, top, most, stays = fill(tx, ty, tz, deg, outlets, ml, seconds)
    t = math.tan(math.radians(deg))
    tray.post = (top[:, None] + t * (SX[:, None] * RIM[:, 0] + SY[:, None] * RIM[:, 1])).max()      # water at the posts' fences, over the shield
    return (MZ - t * (SX[:, None] * XM + SY[:, None] * MY)).min(1) - top, most, stays


print(f"  -- three pipes, {bore[0]:.0f} x {bore[1]:.0f} inside, {nozzle:.0f} at the bottom: {FULL:.0f} ml/s each when full; the pour is 33 ml/s. Sill of the coil's air inlet {MZ[0]:.1f} over the shield at its left end, {MZ[-1]:.1f} at its right" if BREAK != "drains" else f"  -- two tubes, 7 inside: {FULL:.0f} ml/s each when full")
room, most, stays = tray(1.0)
i = room.argmin()
check(room[i] >= 1.5, f"0.5 l in 15 s straight into the tray, 1 degree every way: the water stays {room[i]:.1f} under the sill at the least ({way(WAYS[i])}); 1.5 wanted. {most.max():.0f} ml/s at most through one drain, up to {stays.max():.0f} ml left standing")
for k in range(len(drains)):
    room, _, _ = tray(1.0, blocked=k)
    i = room.argmin()
    check(room[i] >= 0.5, f"the same with the drain at x {drains[k][0]:.0f}, y {drains[k][1]:.0f} blocked: {room[i]:.1f} ({way(WAYS[i])}); 0.5 wanted")
for hold in (1.0, 2.0, 3.0):
    a = tray(1.0, hold=hold)[0].min(); b = min(tray(1.0, blocked=k, hold=hold)[0].min() for k in range(len(drains)))
    text = f"water standing {hold:.0f} up at the drains' rims before it runs, as it can by surface tension: {a:.1f} under the sill with every drain open, {b:.1f} with any one blocked"
    if hold <= 2:
        check(a >= 0.5 and b >= 0, text + "; 0.5 and 0 wanted")
    else:
        print("  -- " + text)
for what, deg, k in (("1.0 l in 15 s", 1.0, dict(ml=1000)), ("0.5 l in 5 s", 1.0, dict(seconds=5)), ("2 degrees", 2.0, {})):
    print(f"  -- {what}: {tray(deg, **k)[0].min():.1f}" + (" under the sill" if tray(deg, **k)[0].min() >= 0 else ": it runs over the sill into the coil's air duct, toward the fan"))
deep = []
for deg in (1.0, 2.0):
    for k in (None, *range(len(drains))):
        tray(deg, blocked=k); deep.append((tray.post, deg, k))
tray(1.0, hold=3.0); high = F["LINING"][5] + (F["POST_UP"] if BREAK != "fence" else F["PAD"] + F["BLOCK"]) - base
check(max(deep)[0] <= high - 1.0, f"at the fences round the two live posts the water stands {max(d for d in deep if d[1] == 1)[0]:.1f} over the shield at 1 degree and {max(deep)[0]:.1f} at 2, each with the worst drain blocked, {tray.post:.1f} at 1 with it standing 3 up at the rims; they end {high:.1f} up, 1 more wanted. The blocks inside end {F['LINING'][5] + F['PAD'] + F['BLOCK'] - base:.1f} up")
quick = [s for s in (15, 10, 8, 7, 6, 5) if tray(1.0, s)[0].min() >= 0]
tilts = [d / 10 for d in range(10, 21) if tray(d / 10)[0].min() >= 0]
one = [d / 10 for d in range(10, 16) if min(tray(d / 10, blocked=k)[0].min() for k in range(len(drains))) >= 0]
print("  -- it stays out at 1 degree " + (f"in {min(quick)} s or slower" if quick else "at no pour rate") + ", and in 15 s up to " + (f"{max(tilts):.1f} degrees" if tilts else "under 1 degree") + ", " + (f"{max(one):.1f}" if one else "under 1") + " with any one drain blocked")
end = 0.3 if BREAK == "outlet" else P["end"]
under, table = -D.F["BASE"] - end, end + D.F["BASE"] + D.F["FEET"]
check(under >= 2 and table >= 4 and math.pi * nozzle * table >= 2 * math.pi / 4 * nozzle ** 2, f"the pipes end {under:.1f} under the base and {table:.1f} above the table; 2 and 4 wanted. The way out round the nozzle's rim is {math.pi * nozzle * table / (math.pi / 4 * nozzle ** 2):.1f} times its hole")

print("3. If the glass fails while the fans run")
A_ = F["AIR"]
for sp in (1.0, 0.5):
    q = air.right_fan(A_, sp)[1]["coil"]
    pa = air.RHO / 2 * (q / A_["a_jet"] / air.JET_CD) ** 2
    print(f"  -- fans at {100 * sp:.0f} %: the air loses {pa:.0f} Pa through the jet holes and holds {pa / G:.1f} mm of water up on the plate, more as water covers holes" + (f". The outlets' floor is {F['SILL']} up, so the water leaves there and hardly any falls into the tray" if pa / G > F["SILL"] else "; the outlets' floor is higher, so some of it falls through"))
    if sp == 1.0:
        full = pa
jx, jy = np.meshgrid(cells(21.8, 299.2), cells(14, 275.2), indexing="ij")
bar = np.zeros(jx.shape, bool)
for a in range(10):                                                       # the ten ferrite bars stand in it
    c_, s_ = math.cos(math.radians(-113 + 36 * a)), math.sin(math.radians(-113 + 36 * a))
    X_, Y_ = D.AY - jy, D.AX - jx                                         # the coil's own frame: a quarter turn
    al, ac = X_ * c_ + Y_ * s_, -X_ * s_ + Y_ * c_
    bar |= (al > 29.5) & (al < 119.5) & (abs(ac) < 7.5)
px, py = jx[~bar], jy[~bar]
G_ = F["GRILLES"]
crest_at = [(D.X1, y) for y in G_["rear grille (coil out)"][2:4]] + [(x, D.Y0) for x in G_["left grille (coil out)"][:2]]
stand = []
for deg in (0.0, 1.0):
    t = math.tan(math.radians(deg)); ml_ = []
    for sx, sy in zip(SX * t, SY * t):
        lev = min(F["SILL"] - sx * x - sy * y for x, y in crest_at)
        ml_.append(np.maximum(lev + sx * px + sy * py, 0).sum() * STEP ** 2 * 1e-3)
    stand.append(max(ml_))
check(stand[0] <= 130, f"up to {stand[0]:.0f} ml then stand round the coil with the box level, {stand[1]:.0f} at 1 degree the worst way; ferrite, winding and leads are live, so this water is. 130 level wanted (the floor's lip of before, 3.1 up, gave {stand[0] * 3.1 / F['SILL']:.0f})")
v = math.sqrt(2 * full / air.RHO); wallis = math.sqrt(v * math.sqrt(air.RHO / (1000 * G * 0.008)))
print(f"  -- why no drain pipes hang from the plate: air would blow up a dry 8 mm pipe at {v:.0f} m/s, and water starts down against rising air only while the root of Wallis' number is under about 0.8; here it is {wallis:.1f}")
print("  -- all of it runs over an earthed strip on its way out. Whether that trips a GFCI is not known: OPEN.md, R14")

print("4. The louvres")
BOX = open(os.path.join(D.HERE, "box.py")).read()                     # box.py itself needs the CAD library
SLOT, SLAT, TILT = eval(re.search(r"^SLOT, SLAT, TILT, POST, STEP = (.+)$", BOX, re.M).group(1))[:3]; TILT = math.radians(TILT)
rise = (SLOT / math.cos(TILT) - D.W * math.tan(TILT)) / D.W            # a drop has to fall less than this per mm to pass between two slats without touching
flat = 90 - math.degrees(math.atan(rise))
check(flat >= 60, f"a drop falling steeper than {flat:.0f} degrees from upright hits a slat; IPX3 sprays up to 60. The fans' pull on drops and splashes is not in this. The left fan's grille is such a one: what it draws in meets the earthed heatsink and leaves at the left")
V_ = F["VANES"]
if BREAK == "vanes":
    V_ = {**V_, "ties": (12.0, 1.0), "turn": 0.0, "deep": 4.7, "way": 3.0, "dam": (3.0, 0)}
p_ = (V_["out"][1] - V_["out"][0]) / V_["n"]; see = p_ - V_["thick"] / math.cos(math.radians(V_["turn"])) - V_["deep"] * math.tan(math.radians(V_["turn"]))
q_all = sum(air.right_fan(A_, 1.0)[1].values()); v_ = q_all / (A_["A_IN"] / 0.95); swing = V_["turn"]
sidle = [math.degrees(math.atan(math.tan(math.radians(V_["turn"])) + e * (p_ - V_["thick"] / math.cos(math.radians(V_["turn"]))) / V_["deep"])) for e in (-1, 1)]
check(see <= 0, f"before the right fan: nothing that flies square at the front passes between two vanes, they overlap by {-see:.1f}; a level drop passes if it flies {sidle[0]:.0f} to {sidle[1]:.0f} degrees sideways: a hard splash or a spray from there still gets to the fan" if see <= 0 else f"before the right fan: a gap of {see:.1f} between two vanes, straight through")
gap_ = V_["ties"][0] - V_["ties"][1] / math.cos(TILT); fall_ = math.degrees(math.atan(D.W / (gap_ - D.W * math.tan(TILT)))) if gap_ > D.W * math.tan(TILT) else 0.0
check(fall_ >= 60, f"slats across the vanes: a drop falling steeper than {fall_:.0f} degrees from upright hits one, from any side; 60 wanted, as above")
DROPS = {k: int(v) for k, v in re.findall(r"^(\w+) = (\d+)", open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "drops.txt")).read(), re.M)}
check(DROPS["pass50"] <= 15 and DROPS["pass100"] <= 5 and swing > 0, f"the fan draws {1e3 * q_all:.1f} l/s through them at {v_:.1f} m/s. Of the drops that arrive there, by the paths worked out in drops.py, {DROPS['pass50']} % of 50 um and {DROPS['pass100']} % of 100 um get through; 15 and 5 wanted. Leaning the other way {DROPS['other50']} % of 50 um would. Of 20 um {DROPS['pass20']} % get in: fog and steam are not stopped. The sample print is sprayed before the wall is ordered")
face = q_all / ((V_["in"][1] - V_["in"][0]) * (F["GRILLES"]["front grille (right fan in)"][5] - V_["dam"][0]) * 1e-6)
load = face * math.sqrt(air.RHO / (1000 - air.RHO))
check(load <= 0.15, f"the film on them: load factor {load:.2f} m/s, 0.15 taken as the most before air tears water off upright vanes (the low end of the 0.15 to 0.25 that a handbook gives for vane packs; seen only as quoted by a search, 2026-12-27)")
lift = air.dyn(q_all, A_["A_IN"], air.VANE_LOSS) / G; floor_ = F["GRILLES"]["front grille (right fan in)"][4] + SLAT / 2 / math.cos(TILT) + (V_["deep"] - D.W / 2) * math.tan(TILT)
most_l = lift * 3 / air.VANE_LOSS
check(V_["dam"][0] - floor_ >= max(lift + 2, most_l), f"their floor falls to the outside behind a dam {V_['dam'][0] - floor_:.1f} high; the fan's pull holds water up {lift:.1f} there, 2 more wanted; {most_l:.1f} if the vanes lose 3 heads, the most expected")

print("5. The buttons")
TOL = {"printed post that hangs the panel": 0.3, "printed button's length": 0.3, "laminate left under the pocket": 0.1, "switch's height": 0.2, "solder under it": 0.1}
free = 0.25 if BREAK == "buttons" else D.BUTTON_FREE                    # before: 0.2 between switch and button, 0.05 between button and sheet
least, most_ = free - sum(TOL.values()), free + sum(TOL.values())
check(least >= 0.2, f"between a button on its switch and the sheet over it: {free:.2f} drawn, {least:.2f} to {most_:.2f} with every tolerance at its worst the same way ({', '.join(f'{k} {v}' for k, v in TOL.items())}); 0.2 wanted, so that none is held down and each comes back by its switch's own spring")
R0, R1, TRAVEL, E_SHEET = D.BUTTON_TIP, 6.5, 0.5, 2.0                    # button's top and its hole, radius; switch's travel (taken); silicone of 50 shore, MPa
dip = most_ + TRAVEL; run = math.hypot(R1 - R0, dip); strain = run / (R1 - R0) - 1
push = E_SHEET * strain * D.PAD_T * 2 * math.pi * R0 * dip / run
check(strain <= 0.35 and push <= 3, f"at the largest gap a finger pushes the sheet {dip:.1f} in: it stretches {100 * strain:.0f} % and adds about {push:.1f} N to the switch's own; 35 % and 3 N taken as the most (own rule; feel it on the first deck)")
print("6. The foam under the deck's edge")
Q_ = D.SEAL
PSI = lambda c, firm: firm * np.interp(c, (0, 0.10, 0.25, 0.40, 0.55), (0, 0.45, 1.0, 1.65, 3.6))      # shape of the curve from Rogers' sheet 180-058 for HT-800, a silicone foam too; the height is McMaster's 3 psi at 25 %, 5 at the most its standard allows
sq = [1 - Q_["deep"] / (Q_["free"] + k * Q_["tol"]) for k in (-1, 0, 1)]
wide_ = Q_["to"] - D.LAP_WALL; rim_ = 2 * (OUT[1] - OUT[0] + OUT[3] - OUT[2]) - 8 * Q_["to"]
force = [6.895e-3 * float(PSI(c, p)) * wide_ * rim_ for c, p in zip(sq, (Q_["psi"][0], *Q_["psi"]))]
check(sq[0] >= 0.2 and sq[2] <= 0.5, f"{Q_['free']} +-{Q_['tol']} foam in a step {Q_['deep']:.1f} deep: squeezed by {100 * sq[0]:.0f}, {100 * sq[1]:.0f} or {100 * sq[2]:.0f} % for the thinnest, the usual, the thickest; 20 to 50 wanted. It still touches with the deck standing {Q_['free'] - Q_['tol'] - Q_['deep']:.1f} off, {Q_['free'] - Q_['deep']:.1f} for the usual")
check(force[2] / len(D.DECK_SCREWS) <= 120, f"it pushes the deck up with {force[1]:.0f} N in all, {force[2]:.0f} at most, over {rim_:.0f} of edge: {force[1] / len(D.DECK_SCREWS):.0f} to {force[2] / len(D.DECK_SCREWS):.0f} on each of the {len(D.DECK_SCREWS)} nylon M4 screws; 120 taken as the most (own rule: 14 MPa on their 8.8 mm2 core). deck_load.py has how far the deck then rises between them")
print("RESULT: " + ("PASS" if not fails else f"{fails} FAIL"))
sys.exit(1 if fails else 0)
