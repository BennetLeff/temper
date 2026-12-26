#!/usr/bin/env python3
"""Where spilled water goes: python3 spill.py [--break WHAT] (needs numpy; about 25 s). Weir and orifice formulas only; nothing here is a test or a rating. Every size comes from dims.py and cut/frame.json,
which box.py builds the parts from; wet.py measures the finished parts against them.
1. On the deck: over which edge half a litre leaves, tilted every way, with a pan standing on the glass and without. 0.5 l in 15 s is about what the kitchen-appliance standards pour (read second-hand, not from the standard).
2. In the tray under the coil, if that much water got past the glass: how deep it stands at the coil's air inlet, the one low opening into the box, with every drain open and with any one blocked.
3. The louvres: from how flat an angle a drop gets straight through.
4. The three buttons under their sheet: tolerances.
WHAT puts one thing back as it was drawn on the morning of 2026-12-26 and must fail: rail, joints, drains, blocked (only the two drains, large ones), outlet, buttons. Exit 1 on any FAIL."""
import math, os, re, sys
import numpy as np
sys.dont_write_bytecode = True
import dims as D
from dims import F, OUT

BREAK = sys.argv[sys.argv.index("--break") + 1] if "--break" in sys.argv else ""
assert BREAK in ("", "rail", "joints", "drains", "blocked", "outlet", "buttons"), BREAK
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
ga, gb = D.GUTTER["y"]


def lands(side, s):
    o = D.OPENINGS["mains inlet"]
    return "mains inlet" if side == "rear" and o[1] - 3 < s < o[2] + 3 else "front" if side == "front" else "overflow" if crest(side, s) < D.RAIL else "elsewhere"


KIND = np.array([flow_over.index(lands(e[0], e[3])) for e in EDGE])
gx, gy = np.meshgrid(cells(IX[0], IX[1]) - D.AX, cells(IX[2], IX[3]) - D.AY, indexing="ij")
gz = np.where((abs(gx) < D.GY / 2) & (abs(gy) < D.GX / 2), -SINK, 0.0)
CLEAR = {p: tuple(q[np.hypot(gx, gy) >= p] for q in (gx, gy, gz)) for p in (110.0, 0.0)}      # floor left clear by a pan of that radius


def pour(deg, seconds=15.0, pan=110.0, hold=0.0, share=1.0, ml=500.0):
    """hold: how far water stands up at an overflow before it runs. share: of the weir formula's flow. Returns ml over each kind of edge, room left under the rail, ml/s over the inlet's stretch, ml that stays."""
    ez = EZ + hold * (EZ < D.RAIL)

    def outlets(above):
        h = np.maximum(above(EX, EY, ez), 0) * 1e-3
        q = share * WEIR * STEP * 1e-3 * h ** 1.5 * 1e6
        return np.stack([q[:, KIND == k].sum(1) for k in range(len(flow_over))], 1)
    out, top, most, stays = fill(*CLEAR[pan], deg, outlets, ml, seconds)
    t = math.tan(math.radians(deg))
    high = EZ >= D.RAIL
    room = (EZ[high] - t * (SX[:, None] * EX[high] + SY[:, None] * EY[high])).min(1) - top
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
print(f"  -- at 2 degrees: {said(2.0)[0]}")
print(f"  -- overflows passing only 70 % of the formula's flow: {said(1.0, share=0.7)[0]}")
A = D.GUTTER["wide"] * (D.GUTTER["lip"] - 0.8 - D.GUTTER["fall"] / 2) * 1e-6
RH = A / (D.GUTTER["wide"] + 2 * (D.GUTTER["lip"] - 0.8 - D.GUTTER["fall"] / 2)) * 1e3
S = D.GUTTER["fall"] / (gb - ga) - math.tan(math.radians(1.0)) * SY       # it falls to the left; a box that leans left helps it
gutter = A * np.minimum(G * S * RH ** 2 / 3e-6, RH ** (2 / 3) * np.sqrt(S) / 0.012) * 1e6
for hold in (1.0, 2.0, 3.0):
    out, room, rate, _ = pour(1.0, hold=hold)
    i = (rate - gutter).argmax()
    text = f"water standing {hold:.0f} up at the overflows before it runs, as it can by surface tension, and none of that counted for the rail: {out[:, 1].max():.1f} ml over the inlet's stretch, {rate[i]:.1f} ml/s at most; the gutter there carries about {gutter[i]:.1f} to the rear left corner"
    if hold <= 2:
        check(rate[i] <= gutter[i], text)
    else:
        print("  -- " + text + (". **The rest would run down over the inlet**" if rate[i] > gutter[i] else ""))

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
drains, bore, wide_open = list(D.DRAINS), P["bore"], (P["flange"][0] - 2, P["flange"][1] - 2)
nozzle, rim, drop, reach = P["nozzle"], F["SHIELD"][4] + P["rim"] - base + 0.3, P["edge"], base - P["end"]      # the flange's face, 0.3 of print tolerance added
if BREAK in ("drains", "blocked"):
    drains = [(26, 197), (219, 280)]
if BREAK == "drains":                                                    # the 9 mm tubes, taken as 7 mm inside, under collars 0.6 high; the sill of that day, and its place
    bore, wide_open, nozzle, rim, drop, reach, m1, za, zb = (7.0, 7.0), (7.0, 7.0), 7.0, 0.6, 0.0, 65.3, 130, 71.2, 71.2
round_ = lambda s: 2 * (s[0] - s[1]) + math.pi * s[1]
area = lambda s: (s[0] - s[1]) * s[1] + math.pi / 4 * s[1] ** 2
sx_, sy_ = np.meshgrid(cells(14.5, 305), cells(19, 287), indexing="ij")
ins = np.array([D.in_skirt(q, 1.2) for q in zip(sx_.ravel(), sy_.ravel())])
tx, ty = sx_.ravel()[ins], sy_.ravel()[ins]
c = F["COVER"]
tz = np.where((tx > c[0]) & (tx < c[1]) & (ty > c[2]) & (ty < c[3]), 1.6, 0.0)      # the G10 sheet lies there; its two holes hold the post blocks
MY = np.linspace(m0, m1, 9); MZ = za + (zb - za) * (MY - m0) / (m1 - m0) - base
XM = D.SKIRT[0][0]
DX, DY = np.array([q[0] for q in drains], float), np.array([q[1] for q in drains], float)
FULL = HOLE * math.pi / 4 * nozzle ** 2 * 1e-6 * math.sqrt(2 * G * 0.9 * reach * 1e-3) * 1e6      # one nozzle with its pipe full


def tray(deg, seconds=15.0, blocked=None, ml=500.0):
    """Least room between the water and the coil's air inlet's sill, for each way. A drain passes what its rim, its bore's edge, its bore and its nozzle let through, whichever is least."""
    def outlets(above):
        h = np.maximum(above(DX, DY, np.full(len(DX), rim)), 0) * 1e-3; d = drop * 1e-3
        q = np.minimum.reduce([WEIR * round_(wide_open) * 1e-3 * h ** 1.5, WEIR * round_(bore) * 1e-3 * (h + d) ** 1.5 * (h > 0), HOLE * area(bore) * 1e-6 * np.sqrt(2 * G * (h + d)) * (h > 0), np.full(h.shape, FULL * 1e-6)]) * 1e6 * (h > 0)
        if blocked is not None:
            q[:, blocked] = 0
        return q
    out, top, most, stays = fill(tx, ty, tz, deg, outlets, ml, seconds)
    t = math.tan(math.radians(deg))
    return (MZ - t * (SX[:, None] * XM + SY[:, None] * MY)).min(1) - top, most, stays


print(f"  -- three pipes, {bore[0]:.0f} x {bore[1]:.0f} inside, {nozzle:.0f} at the bottom: {FULL:.0f} ml/s each when full; the pour is 33 ml/s. Sill of the coil's air inlet {MZ[0]:.1f} over the shield at its left end, {MZ[-1]:.1f} at its right" if BREAK != "drains" else f"  -- two tubes, 7 inside: {FULL:.0f} ml/s each when full")
room, most, stays = tray(1.0)
i = room.argmin()
check(room[i] >= 1.5, f"0.5 l in 15 s straight into the tray, 1 degree every way: the water stays {room[i]:.1f} under the sill at the least ({way(WAYS[i])}); 1.5 wanted. {most.max():.0f} ml/s at most through one drain, up to {stays.max():.0f} ml left standing")
for k in range(len(drains)):
    room, _, _ = tray(1.0, blocked=k)
    i = room.argmin()
    check(room[i] >= 0.5, f"the same with the drain at x {drains[k][0]:.0f}, y {drains[k][1]:.0f} blocked: {room[i]:.1f} ({way(WAYS[i])}); 0.5 wanted")
quick = [s for s in (15, 10, 8, 7, 6, 5) if tray(1.0, s)[0].min() >= 0]
tilts = [d / 10 for d in range(10, 21) if tray(d / 10)[0].min() >= 0]
one = [d / 10 for d in range(10, 16) if min(tray(d / 10, blocked=k)[0].min() for k in range(len(drains))) >= 0]
print("  -- it stays out at 1 degree " + (f"in {min(quick)} s or slower" if quick else "at no pour rate") + ", and in 15 s up to " + (f"{max(tilts):.1f} degrees" if tilts else "under 1 degree") + ", " + (f"{max(one):.1f}" if one else "under 1") + " with any one drain blocked")
end = 0.3 if BREAK == "outlet" else P["end"]
under, table = -D.F["BASE"] - end, end + D.F["BASE"] + D.F["FEET"]
check(under >= 2 and table >= 4 and math.pi * nozzle * table >= 2 * math.pi / 4 * nozzle ** 2, f"the pipes end {under:.1f} under the base and {table:.1f} above the table; 2 and 4 wanted. The way out round the nozzle's rim is {math.pi * nozzle * table / (math.pi / 4 * nozzle ** 2):.1f} times its hole")

print("3. The louvres")
BOX = open(os.path.join(D.HERE, "box.py")).read()                     # box.py itself needs the CAD library
SLOT, SLAT, TILT = eval(re.search(r"^SLOT, SLAT, TILT, POST, STEP = (.+)$", BOX, re.M).group(1))[:3]; TILT = math.radians(TILT)
rise = (SLOT / math.cos(TILT) - D.W * math.tan(TILT)) / D.W            # a drop has to fall less than this per mm to pass between two slats without touching
flat = 90 - math.degrees(math.atan(rise))
check(flat >= 60, f"a drop falling steeper than {flat:.0f} degrees from upright hits a slat; IPX3 sprays up to 60. The fans' pull on drops and splashes is not in this")

print("4. The buttons")
TOL = {"printed post that hangs the panel": 0.3, "printed button's length": 0.3, "laminate left under the pocket": 0.1, "switch's height": 0.2, "solder under it": 0.1}
free = 0.25 if BREAK == "buttons" else D.BUTTON_FREE                    # before: 0.2 between switch and button, 0.05 between button and sheet
least, most_ = free - sum(TOL.values()), free + sum(TOL.values())
check(least >= 0.2, f"between a button on its switch and the sheet over it: {free:.2f} drawn, {least:.2f} to {most_:.2f} with every tolerance at its worst the same way ({', '.join(f'{k} {v}' for k, v in TOL.items())}); 0.2 wanted, so that none is held down and each comes back by its switch's own spring")
R0, R1, TRAVEL, E_SHEET = D.BUTTON_TIP, 6.5, 0.5, 2.0                    # button's top and its hole, radius; switch's travel (taken); silicone of 50 shore, MPa
dip = most_ + TRAVEL; run = math.hypot(R1 - R0, dip); strain = run / (R1 - R0) - 1
push = E_SHEET * strain * D.PAD_T * 2 * math.pi * R0 * dip / run
check(strain <= 0.35 and push <= 3, f"at the largest gap a finger pushes the sheet {dip:.1f} in: it stretches {100 * strain:.0f} % and adds about {push:.1f} N to the switch's own; 35 % and 3 N taken as the most (own rule; feel it on the first deck)")
print("RESULT: " + ("PASS" if not fails else f"{fails} FAIL"))
sys.exit(1 if fails else 0)
