#!/usr/bin/env python3
"""Stacked cooker box: check the layout and draw it. Run with KiCad's Python: layout.py [--break]

Writes layout.svg (plan and side view) and jet_plate.svg (drilling template, 1:1). Exit 1 on any FAIL.
mm, same frame as bench-cooker/check_cooker.py: power board's rear left corner is x 0, y 0; y toward the user;
z 0 is the top of the G10 liner on the aluminium base. Bottom layer: boards. Then the earthed shield, the coil's air space, coil, glass. Heights and "allow" sizes are typed in, not measured.
"""
import json, math, os, re, sys
sys.dont_write_bytecode = True
import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
SET = os.path.dirname(HERE)
BREAK = "--break" in sys.argv
fails = 0


def check(ok, text):
    global fails
    fails += not ok
    print(("PASS " if ok else "FAIL ") + text)


# ---------------------------------------------------------------- layout: x0 x1 y0 y1 z0 z1
AX, AY = 118.0, 146.0                      # coil axis
PLATE = 86.0                               # top of the jet plate; the coil former stands on it (coil-r1's local z = 0)
C = json.load(open(os.path.join(SET, "coil/interface.json")))
Z = C["height_stack_z"]
WIND_TOP, LEAD_TOP, RIM_TOP = PLATE + Z["winding"][1], PLATE + Z["centre_lead_top"], PLATE + Z["rim_top"]
WIND_R, RIM_R, LUG_R = (C["outer_diameter"][k] / 2 for k in ("winding_copper", "former_rim", "over_lugs"))
NO_METAL = C["no_metal_zone"]["radius"]
GLASS_T, GLASS_Z = 4.0, PLATE + Z["glass_underside"]
GLASS_X, GLASS_Y = 279.4, 274.3            # Vollrath 59500P5-1, 11 x 10.8 in as listed
MICA, SILICONE, STRIP = 0.5, 1.6, 3.2      # under the glass; under its edge; G10 seat strips
SEAT_IN = 127.0                            # half width of the seat opening
PAN_BASE, PAN_MAX = 250.0, 300.0
GAP_MAX = 3.0                              # grille slot width

SHIELD = (-28, 306, -36, 294, 63.5, 65)    # 1.5 mm aluminium, earthed; notched for the heatsink; 1.5 polycarbonate under it is the board's roof
SLOT = (186, 256, 136, 175)                # one opening in it for BOTH coil leads, closed with G10: separate holes would heat up
ROT = 90                                   # the coil's lead holes face the right-hand wall
BOX = {                                    # class: tank, mains, selv, earth
    "power board": ("tank", (0, 290, 0, 190, 10, 57)),
    "board back": ("mains", (130, 290, -36.5, 0, 10, 45)),
    "heatsink": ("earth", (-12, 120.3, -58, 1.6, 16, 93)),
    "board fan": ("selv", (-68, -30, 49, 141, 3, 95)),
    "heatsink fan": ("selv", (8, 100, -95, -70, 3, 95)),
    "controller": ("selv", (-55, 151, 195, 271, 10, 40) if BREAK else (-55, 151, 212, 288, 10, 40)),
    "panel": ("selv", (5, 175, 300, 381, 66, 101)),
    "knob tab": ("selv", (238, 302, 320, 352, 80, 100)),
    "coil fan": ("selv", (223, 303, 208, 288, 36, 61)),
}
COIL = (AX - WIND_R, AX + WIND_R, AY - WIND_R, AY + WIND_R, PLATE, LEAD_TOP)
IN = (-78, 312, -105, 387, 0, 99)          # inside of the walls, up to the deck
LINER, SHEET, FEET = 1.5, 2.5, 12.0       # G10 sheet on a 5052 aluminium base, earthed
WALL = 4.7                                 # polycarbonate
GAP, ROOF = 0.010, 0.050                   # m: under the board; from the board to its roof
PLENUM = PLATE - 3.2 - SHIELD[5]           # air space between shield and jet plate
GRILLES = {                                # name: plane point box
    "left grille (board fan in)": (IN[0], IN[0], 5, 185, 3, 95),
    "rear grille (heatsink fan in and out)": (-20, 125, IN[2], IN[2], 3, 97),
    "right grille (board out)": (IN[1], IN[1], -36, 190, 3, 60),
    "rear grille (board out)": (135, 305, IN[2], IN[2], 3, 60),
    "right grille (coil out)": (IN[1], IN[1], 5, 285, PLATE, PLATE + 11),
    "base grille (coil fan in)": (223, 303, 208, 288, 0, 0),
}


def gap(a, b):
    """Straight distance between two boxes; 0 if they touch."""
    return math.sqrt(sum(max(b[2 * i] - a[2 * i + 1], a[2 * i] - b[2 * i + 1], 0) ** 2 for i in range(3)))


def axis_gap(b):
    return math.hypot(max(b[0] - AX, 0, AX - b[1]), max(b[2] - AY, 0, AY - b[3]))


# ---------------------------------------------------------------- 1. the real boards
print("1. Boards against their files")
sizes = {"power-s59/board/section": (290, 226),
         "controller-r8via/board/controller": (206, 76), "panel/board/ui": (170, 81), "panel/board/tab": (64, 32)}
for path, want in sizes.items():
    f = os.path.join(SET, path + ".kicad_pcb")
    if not os.path.exists(f):
        print(f"  -- {path} is not there yet: not checked")
        continue
    b = pcbnew.LoadBoard(f)
    e = b.GetBoardEdgesBoundingBox()
    got = tuple(round(v / 1e6 - 0.1) for v in (e.GetWidth(), e.GetHeight()))
    check(got == want, f"{path}: outline {got[0]} x {got[1]}, layout uses {want[0]} x {want[1]}")
    if path.startswith("power"):
        at = {r: b.FindFootprintByReference(r).GetPosition() for r in ("J1", "J2", "J5", "J6", "J17")}
        at = {r: (p.x / 1e6, p.y / 1e6) for r, p in at.items()}
        want_at = {"J1": (274.6, 9.2), "J2": (174, 171.2), "J5": (232, 109), "J6": (109.4, 179), "J17": (136, -32.5)}
        check(all(math.dist(at[r], want_at[r]) < 0.2 for r in at), f"{path}: J1, J2, J5, J6, J17 where the leads expect them")

# ---------------------------------------------------------------- 2. fit
print("2. Fit")
names = list(BOX)
hits = [f"{a} / {b}" for i, a in enumerate(names) for b in names[i + 1:]
        if gap(BOX[a][1], BOX[b][1]) == 0 and {a, b} not in ({"heatsink", "power board"}, {"board back", "power board"})]
check(not hits, "no two parts overlap" + ("" if not hits else ": " + ", ".join(hits)))
side = {n: min(b[0] - IN[0], IN[1] - b[1], b[2] - IN[2], IN[3] - b[3]) for n, (_, b) in BOX.items()}
check(min(side.values()) >= 6, f"all parts inside the walls; least side room {min(side.values()):.0f} ({min(side, key=side.get)})")
hit = [n for n, (_, b) in BOX.items() if n != "heatsink" and gap(b, SHIELD) == 0]
check(not hit, "no part cuts the shield" + "".join(": " + n for n in hit))
under = min(SHIELD[4] - 1.5 - b[5] for n, (_, b) in BOX.items() if b[5] < SHIELD[4])
check(under >= 1, f"tallest part under the shield clears its plastic lining by {under:.0f}")
BELOW = 10 - 3                             # board underside at 10, cut leads 3 at most
W, H, TALL = IN[1] - IN[0] + 2 * WALL, IN[3] - IN[2] + 2 * WALL, GLASS_Z + GLASS_T + 2 + LINER + SHEET + FEET
check(W <= 400 and H <= 502 and TALL <= 125, f"outside {W:.0f} x {H:.0f} mm, {TALL:.0f} tall with its feet")

# ---------------------------------------------------------------- 3. metal near the coil
check(BELOW >= 6 and BELOW + LINER >= 8, f"live leads under the board: {BELOW} of air and {LINER} of G10 above the earthed base")

print("3. Metal near the coil (stack_field.txt)")
F = dict(re.findall(r"^(\w+) = ([\d.]+)", open(os.path.join(HERE, "stack_field.txt")).read(), re.M))
F = {k: float(v) for k, v in F.items()}
check(abs(PLATE - SHIELD[5] - F["sheet_gap"]) <= 1.5, f"shield {PLATE - SHIELD[5]:.0f} under the ferrite, as solved")
hs = axis_gap(BOX["heatsink"][1])
check(hs >= F["ring_r"] - 1, f"heatsink {hs:.0f} from the coil axis; a full metal ring at {F['ring_r']:.0f} was solved, this covers a seventh of it")
check(min(F["L_ring"], F["L_free"]) >= 82, f"coil {F['L_free']:.1f} uH over the shield, {F['L_ring']:.1f} at worst with that ring; 82 to 91 reaches 1710 W (../tank/values_1800.txt)")
print(f"  -- shield heat at 28 A: {F['W_pan']:.0f} W with a pan, {F['W_free']:.0f} W without")
check(min(AX - SHIELD[0], SHIELD[1] - AX, SHIELD[3] - AY) >= 145, "shield reaches 145 or more from the axis left, right and front")
for n, least in (("panel", 150), ("knob tab", 190)):
    check(axis_gap(BOX[n][1]) >= least, f"{n}: {axis_gap(BOX[n][1]):.0f} from the axis, own rule {least}")
FANC = (263, 248)
check(math.dist(FANC, (AX, AY)) - 38 >= WIND_R + 10, f"coil fan's hole in the shield starts {math.dist(FANC, (AX, AY)) - 38:.0f} from the axis, outside the winding")
print(f"  -- stray field: {F['mT_board']:.2f} mT at most 10 mm under the shield, {F['mT_knob']:.2f} mT at the knob sensor; its magnet gives tens of mT")

# ---------------------------------------------------------------- 4. separation
print("4. Separation (8 mm mains and 12.6 mm tank come from R43's rules; tank scaled from 640 to 850 V peak. Not a standard.)")
NEED = {"mains": 8.0, "tank": 12.6 * 850 / 640}
hot = {n: v for n, v in BOX.items() if v[0] in NEED}
hot["coil"] = ("tank", COIL)
for n, (cls, b) in hot.items():
    near = min(((gap(b, o), m) for m, (c, o) in BOX.items() if c == "selv"))
    check(near[0] >= NEED[cls], f"{n} to {near[1]} (low voltage): {near[0]:.0f}, need {NEED[cls]:.1f}")
    if n not in ("coil", "power board"):
        d = gap(b, BOX["heatsink"][1])
        check(d >= NEED[cls], f"{n} to the earthed heatsink: {d:.0f}, need {NEED[cls]:.1f}")
    g = min((gap(b, o), m) for m, o in GRILLES.items())
    check(g[0] >= 20, f"{n} to {g[1]}: {g[0]:.0f} behind {GAP_MAX:.0f} mm slots, need 20 (own rule)")
    if n != "board back":
        d = PLATE - SHIELD[5] if n == "coil" else 0
        if d:
            check(d >= NEED["tank"], f"coil's ferrite to the earthed shield: {d:.0f}, need {NEED['tank']:.1f}")
m = min(min(b[0] - IN[0], IN[1] - b[1], b[2] - IN[2], IN[3] - b[3], IN[5] - b[5]) for n, (c, b) in hot.items() if n != "coil")
check(m >= 5, f"live parts to the inside of the plastic walls: {m:.0f}, need 5 (own rule: a pushed-in wall must not touch)")
print("  -- the power board's own low-voltage area (front left) counts as live here; inside the board its design rules check it")

# ---------------------------------------------------------------- 5. glass, seat and pan
print("5. Glass, seat and pan")
under = min(GLASS_X, GLASS_Y) / 2 - SEAT_IN
check(under >= 8, f"glass rests on {under:.1f} or more of seat strip each side")
check(GLASS_Z - MICA - LEAD_TOP >= 0.4, f"mica to the centre lead crossing: {GLASS_Z - MICA - LEAD_TOP:.1f} (thin: gauge it on the real coil)")
strip_z = GLASS_Z - SILICONE - STRIP
check(strip_z > RIM_TOP and SEAT_IN > RIM_R, f"seat strips clear the former's rim: {strip_z - RIM_TOP:.1f} up, {SEAT_IN - RIM_R:.1f} out")
check(min(AX - IN[0], IN[1] - AX, AY - 1.6) >= LUG_R * math.cos(math.pi / 4) + 6, "coil lugs fit")
check(PAN_BASE / 2 < min(GLASS_X, GLASS_Y) / 2 - 10, f"a {PAN_BASE:.0f} pan base stops {min(GLASS_X, GLASS_Y) / 2 - PAN_BASE / 2:.0f} short of the glass edge")
check(BOX["panel"][1][2] - AY - PAN_MAX / 2 >= 3, f"a pan {PAN_MAX:.0f} wide stops {BOX['panel'][1][2] - AY - PAN_MAX / 2:.0f} short of the panel")
check(IN[0] <= AX - PAN_MAX / 2 and AX + PAN_MAX / 2 <= IN[1] and AY - PAN_MAX / 2 >= IN[2], "and stays over the box on the other three sides")
print(f"  -- glass top at {GLASS_Z + GLASS_T:.0f}; lip 2 above it; the deck round it is level with the seat")
for w in (274.0, 280.0):
    check(w / 2 >= SEAT_IN + 8 and w / 2 <= SEAT_IN + 20 and AY + w / 2 <= BOX["panel"][1][2] - 1, f"the same seat takes a {w:.0f} glass")

SEAT = 20.0                                # width of the G10 strips
for n in ("board fan", "heatsink fan", "heatsink", "panel"):
    b = BOX[n][1]
    f = gap(b, (AX - SEAT_IN - SEAT, AX + SEAT_IN + SEAT, AY - SEAT_IN - SEAT, AY + SEAT_IN + SEAT, strip_z, strip_z + STRIP))
    check(f >= 1, f"seat strips clear the {n} by {f:.1f}")

# ---------------------------------------------------------------- 6. leads
print("6. Coil leads (straight distance x 1.3, plus rises)")
BARE = 1.8 + NEED["tank"]
LEAD_HOLES = [C["lead_exits"][k]["xy"] for k in ("outer_lead_J2", "centre_lead_J5")]
drop_out, drop_mid = ((AX - y, AY - x) for x, y in LEAD_HOLES)       # turned a quarter: the holes face right
J2, J5 = (174, 171.2), (232, 109)
runs = {"J2 to the coil's outer end, from the former": 1.3 * math.dist(J2, drop_out) + PLATE + 40,
        "J5 to the coil's centre end, from the winding": 1.3 * math.dist(J5, drop_mid) + PLATE + 40 + 65}
for k, v in runs.items():
    print(f"  -- {k}: {math.ceil(v / 10) * 10} mm")
room = min(min(p[0] - SLOT[0], SLOT[1] - p[0], p[1] - SLOT[2], SLOT[3] - p[1]) for p in (drop_out, drop_mid))
check(room >= BARE, f"both leads go down through one opening in the shield, {room:.1f} from its edge, need {BARE:.1f}")
poly = [J2, drop_out, drop_mid, J5]
area = abs(sum(poly[i - 1][0] * p[1] - p[0] * poly[i - 1][1] for i, p in enumerate(poly))) / 2
print(f"  -- loop they enclose: {area / 100:.0f} cm2, very roughly 0.5 uH beside the coil's 85 uH")

# ---------------------------------------------------------------- 7. air
print("7. Air (estimates; fans taken as a straight line between the maker's two figures, then 70 %)")
RHO, CP, MU, KA, NU, PR = 1.09, 1005.0, 1.95e-5, 0.0285, 1.8e-5, 0.71
CFM = 4.719e-4
ROOM = 30.0


def flow(p0, q0, loss):
    """Flow (m3/s) where 70 % of the fan line meets the loss."""
    lo, hi = 0.0, q0 * CFM
    for _ in range(60):
        q = (lo + hi) / 2
        lo, hi = (q, hi) if 0.7 * p0 * (1 - q / (q0 * CFM)) > loss(q) else (lo, q)
    return lo


HD, PITCH, SPOKE = 3.0, 12.0, 20.0         # jet holes; spokes over the ferrite bars are 19.2 wide
OFF = PITCH / 4
holes = []
n = int(130 / PITCH)
for i in range(-n, n + 1):
    for j in range(-n, n + 1):
        x, y = i * PITCH + OFF, j * PITCH + OFF
        r = math.hypot(x, y)
        a = (math.degrees(math.atan2(y, x)) + 113) % 36               # bars at -113 + 36 k degrees
        a = min(a, 36 - a)
        if (30 < r < 81.5 or 94.5 < r < 117.5) and r * math.sin(math.radians(a)) > SPOKE / 2 + HD / 2:
            if min(math.dist((x, y), p) for p in LEAD_HOLES) > 10:
                holes.append((x, y))
a_jet = len(holes) * math.pi / 4 * HD ** 2 * 1e-6
a_open = len(holes) * PITCH ** 2 * 1e-6                                # winding underside that jets reach
a_out = 0.280 * 0.011 * 0.65                                          # one slot along the right wall, 65 % open
a_in = 4 * 0.080 * 0.012 + 1e-9                                      # under the base: feet 12 high, all four sides of the base grille


def coil_loss(q):
    dyn = lambda a, k: k * RHO / 2 * (q / a) ** 2
    ch = q / (0.312 * 0.005)                                          # under the winding to the gap ring, as R43
    rim = 2 * math.pi * 0.122 * (GLASS_Z - MICA - RIM_TOP) * 1e-3
    return (dyn(a_in, 1.5) + dyn(math.pi / 4 * 0.076 ** 2 * 0.65, 1.0) + dyn(0.110 * PLENUM * 1e-3, 1.5) + RHO / 2 * (q / a_jet / 0.65) ** 2
            + 12 * MU * 0.047 * ch / 0.005 ** 2 + RHO / 2 * ch ** 2 + dyn(rim, 1.5) + dyn(a_out, 1.5))


def winding(q, watts, factor):
    f = math.pi * HD ** 2 / (4 * PITCH ** 2)                          # Martin 1977 jet array, as R43's coil_thermal.py
    hd, sf = 6.0 / HD, math.sqrt(f)
    k = (1 + (hd / (0.6 / sf)) ** 6) ** -0.05
    g = 2 * sf * (1 - 2.2 * sf) / (1 + 0.2 * (hd - 6) * sf)
    h = factor * k * g * (q / a_jet * HD * 1e-3 / NU) ** (2 / 3) * PR ** 0.42 * KA / (HD * 1e-3)
    rise = watts / (RHO * CP * q)
    return ROOM + 5 + rise / 2 + watts / (h * a_open), rise, h        # 5: some warm air comes round to the fan again


COIL_W = 105 * (28 / 24) ** 2                                         # the enclosure's 105 W at 24 A, at the 28 A limit
for fan, p0, q0 in (("Sunon GF80251B1-000U-SC9 (102 Pa, 60 CFM)", 102.1, 60.0),):
    q = flow(p0, q0, coil_loss)
    t, rise, h = winding(q, COIL_W, 1.0)
    low = winding(q, COIL_W, 0.6)[0]
    check(low <= C["electrical"]["winding_limit_C"], f"coil at 28 A, {COIL_W:.0f} W, {fan}: {q / CFM:.0f} CFM, air +{rise:.0f} C, winding {t:.0f} C, or {low:.0f} C if the jets are 40 % weaker; limit 130")
print(f"  -- {len(holes)} jet holes of {HD:.0f} mm; without the plate, about 0.4 m/s under the coil gives h near 6 W/m2K; {COIL_W / (130 - ROOM - 5) / a_open:.0f} is needed. The jet plate is not optional")

WIDE, LONG = 0.230, 0.290                                             # the board across and along the air


def channel(v, d):
    """Friction factor and h of plain duct flow (Gnielinski; laminar under Re 3000)."""
    re = v * d / NU
    f = (0.79 * math.log(max(re, 3000)) - 1.64) ** -2
    turb = f / 8 * (re - 1000) * PR / (1 + 12.7 * math.sqrt(f / 8) * (PR ** (2 / 3) - 1)) * KA / d if re > 3000 else 0
    return max(f, 96 / re), max(turb, 7.54 * KA / d)


def under(q):
    v = q / (WIDE * GAP); f, h = channel(v, 2 * GAP)
    return (f * LONG / (2 * GAP) + 1.5) * RHO / 2 * v * v, h, v


def over(q):                                                          # parts block 45 %; h on 33 mm parts, and on bare board
    v = q / (WIDE * ROOF * 0.55)
    return 3 * RHO / 2 * v * v, 0.664 * KA / 0.033 * math.sqrt(v * 0.033 / NU) * PR ** (1 / 3), channel(v, 2 * ROOF)[1], v


def at_pressure(fn, p):
    lo, hi = 1e-5, 0.2
    for _ in range(60):
        lo, hi = ((lo + hi) / 2, hi) if fn((lo + hi) / 2)[0] < p else (lo, (lo + hi) / 2)
    return lo


def split(p0, q0):
    lo, hi = 0.1, p0
    for _ in range(60):
        p = (lo + hi) / 2
        a, b = at_pressure(under, p), at_pressure(over, p)
        need = p + 1.5 * RHO / 2 * ((a + b) / A_IN) ** 2 + RHO / 2 * ((a + b) / A_OUT) ** 2
        lo, hi = (p, hi) if 0.7 * p0 * (1 - (a + b) / (q0 * CFM)) > need else (lo, p)
    return p, a, b


LOSS_IN = 1.5
area = lambda n: 0.65 * max(GRILLES[n][1] - GRILLES[n][0], GRILLES[n][3] - GRILLES[n][2]) * (GRILLES[n][5] - GRILLES[n][4]) * 1e-6
A_IN, A_OUT = area("left grille (board fan in)"), area("right grille (board out)") + area("rear grille (board out)")          # 65 % open
FAN = ("Delta FFB0912EHE-F00 (166 Pa, 110 CFM, 1.00 A)", 165.6, 110.2)
p, a, b = split(*FAN[1:])
hu, (_, hp, hb, vt) = under(a)[1], over(b)
warm = ROOM + 5 + 110 / (RHO * CP * (a + b)) / 2                      # 5: some warm air comes round again; 110 W on the board, guessed
print(f"  -- board fan {FAN[0]}: {p:.0f} Pa at the board, {a / CFM:.0f} CFM under it at {under(a)[2]:.1f} m/s, {b / CFM:.0f} CFM over it at {vt:.1f} m/s")
NEED_H = 24.0 if warm > 45 else 22.0 if warm > 40 else 19.0           # ../heat-1800/result.txt: passes at 50, 45 and 40 C air
check((hu + hb) / 2 >= NEED_H, f"power board: air {warm:.0f} C; {hu:.0f} W/m2K below, {hb:.0f} (bare board) to {hp:.0f} (small parts) above; average {(hu + hb) / 2:.0f} to {(hu + hp) / 2:.0f}, need {NEED_H:.0f} at this air")
check(A_IN >= 0.010 and A_OUT >= 0.014, f"openings: {A_IN * 1e4:.0f} cm2 in, {A_OUT * 1e4:.0f} cm2 out, open area")
qs = flow(60.5, 58.25, lambda q: 2.5 * RHO / 2 * (q / 0.0050) ** 2)
rs = 0.12 * (100 / (qs / CFM)) ** 0.8                                 # the maker's 0.12 C/W at 100 CFM in a duct, scaled down
check(rs <= 0.40 * 0.75, f"heatsink fan Arctic P9 Max: {qs / CFM:.0f} CFM through its hood, about {rs:.2f} C/W; 0.40 is needed at 28 A (../one-board/cooling.txt)")


# ---------------------------------------------------------------- drawings
def rect(b, style, label="", flip=None, at=(5, 15)):
    x, y, w, h = b[0], b[2], b[1] - b[0], b[3] - b[2]
    t = f'<text x="{x + at[0]}" y="{y + at[1]}">{label}</text>' if label else ""
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" {style}/>{t}'


FILL = {"tank": 'fill="#f0a99a" stroke="#922"', "mains": 'fill="#f8d3c8" stroke="#a33"',
        "selv": 'fill="#cfe3f3" stroke="#357"', "earth": 'fill="#d8e8d0" stroke="#475"'}
DASH = 'fill="none" stroke="#555" stroke-dasharray="6 4"'
SHELL = 'fill="none" stroke="#222" stroke-width="2"'


def dim(x0, y0, x1, y1, text, dx=0, dy=-4):
    return (f'<line x1="{x0}" y1="{y0}" x2="{x1}" y2="{y1}" stroke="#000" marker-start="url(#t)" marker-end="url(#t)"/>'
            f'<text x="{(x0 + x1) / 2 + dx}" y="{(y0 + y1) / 2 + dy}" text-anchor="middle">{text}</text>')


BX = (IN[0] - WALL, IN[1] + WALL, IN[2] - WALL, IN[3] + WALL)
JET = (-27.0, 306.0, 3.0, 289.0)                                      # jet plate, G10 3.2; it is also the lid of the air space
OX, Z0 = BX[0] - 45, BX[3] + 215                                      # side view: z 0 is drawn at Z0
s = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{OX} {BX[2] - 60} 600 {Z0 - BX[2] + 130}" font-family="Helvetica,Arial,sans-serif" font-size="10">',
     '<defs><marker id="t" markerWidth="8" markerHeight="8" refX="4" refY="4"><path d="M1 7L7 1" stroke="#000"/></marker></defs>',
     f'<rect x="{OX}" y="{BX[2] - 60}" width="600" height="{Z0 - BX[2] + 130}" fill="#fff"/>',
     f'<text x="{OX + 5}" y="{BX[2] - 42}" font-size="12">From above, glass and coil shown as outlines, mm. You stand at the bottom.</text>',
     f'<text x="{OX + 5}" y="{BX[2] - 28}">Dark red: resonant. Pale red: mains. Blue: low voltage. Green: earthed. Boards are UNDER the coil; the panel is beside it.</text>',
     rect(BX, 'fill="#fbf6ea" stroke="#222" stroke-width="2"')]
LAB = {"power board": (5, 180), "board back": (30, 20), "heatsink": (30, 30), "controller": (8, 70), "board fan": (1, 12), "coil fan": (4, 70), "heatsink fan": (15, 16)}
for n, (c, b) in BOX.items():
    s.append(rect(b, FILL[c], n, at=LAB.get(n, (5, 15))))
s.append(rect(SHIELD, 'fill="none" stroke="#393" stroke-width="2" stroke-dasharray="10 4"', "earthed shield, over the boards", at=(178, 16)))
s.append(rect(SLOT, 'fill="#fff" stroke="#393"') + f'<text x="{SLOT[0]}" y="{SLOT[3] + 11}">coil leads</text>')
s.append(rect((AX - GLASS_X / 2, AX + GLASS_X / 2, AY - GLASS_Y / 2, AY + GLASS_Y / 2), 'fill="none" stroke="#000" stroke-width="2.5"'))
s.append(f'<circle cx="{AX}" cy="{AY}" r="{WIND_R}" fill="#f0a99a" fill-opacity="0.35" stroke="#922" stroke-width="2"/><circle cx="{AX}" cy="{AY}" r="26" fill="none" stroke="#922"/>')
s.append(f'<text x="{AX - 40}" y="{AY + 50}">coil {2 * WIND_R:.0f}</text><text x="{AX - 40}" y="{AY + 62}">glass {GLASS_X:.0f} x {GLASS_Y:.0f}</text>')
for p in (drop_out, drop_mid):
    s.append(f'<circle cx="{p[0]}" cy="{p[1]}" r="3" fill="#c00"/>')
arrow = lambda x0, y0, x1, y1, t, tx, ty: (f'<line x1="{x0}" y1="{y0}" x2="{x1}" y2="{y1}" stroke="#08a" stroke-width="3"/><circle cx="{x1}" cy="{y1}" r="4" fill="#08a"/><text x="{tx}" y="{ty}" fill="#068">{t}</text>')
s += [arrow(BX[0] - 14, 95, BX[0] + 8, 95, "in", BX[0] - 14, 88), arrow(54, BX[2] - 12, 54, BX[2] + 8, "in", 60, BX[2] - 3), arrow(BX[1] - 8, 60, BX[1] + 16, 60, "out", BX[1] + 4, 52),
      arrow(200, BX[2] + 10, 200, BX[2] - 12, "out", 206, BX[2] - 3), arrow(BX[1] - 8, 240, BX[1] + 16, 240, "coil air out", BX[1] + 4, 232)]
s += [dim(BX[0], BX[3] + 14, BX[1], BX[3] + 14, f"{BX[1] - BX[0]:.0f}", 0, 13), dim(BX[0] - 22, BX[2], BX[0] - 22, BX[3], f"{BX[3] - BX[2]:.0f}", -10, 0)]


def side(b, style, label="", at=(3, 12)):                             # looking from the right: rear on the left
    return rect((b[2], b[3], Z0 - b[5], Z0 - b[4]), style, label, at=at)


DECK = GLASS_Z + GLASS_T + 2
s.append(f'<text x="{OX + 5}" y="{Z0 - DECK - 60}" font-size="12">Cut through, seen from the right. Rear on the left.</text>')
s.append(side((0, 0, BX[2], BX[3], -LINER, 0), 'fill="#b9c77a" stroke="#460" stroke-width="0.5"') + side((0, 0, BX[2], BX[3], -LINER - SHEET, -LINER), 'fill="#888"'))
s.append(side((0, 0, BX[2], BX[3], 0, DECK), SHELL))
for n in ("heatsink fan", "heatsink", "board back", "power board", "controller", "panel"):
    s.append(side(BOX[n][1], FILL[BOX[n][0]], {"heatsink fan": "fan", "board back": ""}.get(n, n), (2, 14)))
s.append(side((0, 0, 4, SHIELD[3], SHIELD[4], SHIELD[5]), 'fill="#393"'))
s.append(side((0, 0, JET[2], JET[3], PLATE - 3.2, PLATE), 'fill="#b9c77a" stroke="#460"'))
s.append(f'<text x="{AY - 60}" y="{Z0 - 70}" fill="#068">air space {PLENUM:.0f}: coil fan blows in here</text>')
s.append(side((0, 0, AY - RIM_R, AY + RIM_R, PLATE, WIND_TOP), FILL["tank"]))
s.append(side((0, 0, AY - GLASS_Y / 2, AY + GLASS_Y / 2, GLASS_Z, GLASS_Z + GLASS_T), 'fill="#234" stroke="#123"'))
s.append(side((0, 0, AY - PAN_BASE / 2, AY + PAN_BASE / 2, GLASS_Z + GLASS_T, GLASS_Z + GLASS_T + 40), DASH, "pan", (110, 25)))
s.append(dim(BX[3] + 14, Z0 + LINER + SHEET + FEET, BX[3] + 14, Z0 - DECK, f"{TALL:.0f}", 16, 0))
s.append(f'<text x="{OX + 5}" y="{Z0 + 52}">Green line: earthed shield, {SHIELD[5]:.0f} above the base. Olive: jet plate under the coil. Heights are allowances, not measured. Written by layout.py.</text></svg>')
open(os.path.join(HERE, "layout.svg"), "w").write("\n".join(s) + "\n")

turn = lambda x, y: (AX - y, AY - x)                                  # coil frame to this drawing's
t = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{JET[1] - JET[0]}mm" height="{JET[3] - JET[2]}mm" viewBox="{JET[0]} {JET[2]} {JET[1] - JET[0]} {JET[3] - JET[2]}" font-family="Helvetica,Arial,sans-serif" font-size="5">',
     rect(JET, 'fill="#fff" stroke="#000" stroke-width="0.3"')]
for a in C["ferrite_bars"]["angles"]:
    u = (math.cos(math.radians(a)), math.sin(math.radians(a)))
    t.append('<polygon points="' + " ".join("{:.2f},{:.2f}".format(*turn(q * u[0] - w * u[1], q * u[1] + w * u[0])) for q, w in ((29.5, -9.6), (119.5, -9.6), (119.5, 9.6), (29.5, 9.6))) + '" fill="none" stroke="#999" stroke-width="0.2"/>')
ring = lambda p, r, c: f'<circle cx="{p[0]:.2f}" cy="{p[1]:.2f}" r="{r}" fill="none" stroke="{c}" stroke-width="0.3"/>'
t += [ring(turn(*p), HD / 2, "#000") for p in holes] + [ring(turn(*p), 6, "#c00") for p in LEAD_HOLES] + [ring((AX, AY), 6, "#357")]
t += [ring(turn(127 * math.cos(math.radians(a)), 127 * math.sin(math.radians(a))), 1.7, "#357") for a in (45, 135, 225, 315)]
t.append(f'<text x="{JET[0] + 5}" y="{JET[2] + 8}">Jet plate {JET[1] - JET[0]:.0f} x {JET[3] - JET[2]:.0f} x 3.2 G10, seen from above, rear at the top. Print at 100 %: check the outline. {len(holes)} holes of {HD:.0f}.</text>')
t.append(f'<text x="{JET[0] + 5}" y="{JET[3] - 10}">Red: 12 mm lead holes. Blue: 12 mm sensor lead hole, four 3.4 mm lug holes (nylon screws).</text><text x="{JET[0] + 5}" y="{JET[3] - 4}">Seal lead and sensor holes with silicone. Grey: spokes; match them to the real former.</text></svg>')
open(os.path.join(HERE, "jet_plate.svg"), "w").write("\n".join(t) + "\n")
print("RESULT: " + ("PASS" if not fails else f"{fails} FAIL"))
sys.exit(1 if fails else 0)
