#!/usr/bin/env python3
"""First cooker box: check the layout and draw it. Run with KiCad's Python: layout.py [--break]

Writes layout.svg (plan and side view) and jet_plate.svg (drilling template, 1:1). Exit 1 on any FAIL.
mm, same frame as bench-cooker/check_cooker.py: power board's rear left corner is x 0, y 0; y toward the user;
z 0 is the top of the cement board on the base. Heights and "allow" sizes are typed in, not measured.
"""
import json, math, os, sys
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
AX, AY = 270.0, 370.0                      # coil axis
PLATE = 86.0                               # top of the jet plate; the coil former stands on it (coil-r1's local z = 0)
C = json.load(open(os.path.join(SET, "coil/interface.json")))
Z = C["height_stack_z"]
WIND_TOP, LEAD_TOP, RIM_TOP = PLATE + Z["winding"][1], PLATE + Z["centre_lead_top"], PLATE + Z["rim_top"]
WIND_R, RIM_R, LUG_R = (C["outer_diameter"][k] / 2 for k in ("winding_copper", "former_rim", "over_lugs"))
NO_METAL = C["no_metal_zone"]["radius"]
GLASS_T, GLASS_Z = 4.0, PLATE + Z["glass_underside"]
GLASS_X, GLASS_Y = 279.4, 274.3            # Vollrath 59500P5-1, 11 x 10.8 in as listed
MICA, SILICONE, STRIP = 0.5, 1.6, 3.2      # under the glass; under its edge; G10 seat strips
SEAT_IN, HOB_IN, HOB_OUT = 127.0, 145.0, 163.4      # half widths: seat opening, inside wall, outside wall (6.4 cement + 12 birch)
PAN_BASE, PAN_MAX = 250.0, 300.0
GAP_MAX = 3.0                              # grille slot width

BOX = {                                    # class: tank, mains, selv, earth
    "power board": ("tank", (0, 290, 0, 190, 10, 57)),
    "board back": ("mains", (130, 290, -36.5, 0, 10, 45)),
    "heatsink": ("earth", (-12, 120.3, -58, 1.6, 16, 93)),
    "board fan": ("selv", (-75, -37, 35, 155, 0, 120)),
    "heatsink fan": ("selv", (-6, 114, -123, -98, 0, 120)),
    "controller": ("selv", (-108 + 25, 98 + 25, 212, 288, 10, 40) if BREAK else (-108, 98, 212, 288, 10, 40)),
    "panel": ("selv", (-85, 85, 345, 426, 30, 65)),
    "knob tab": ("selv", (15, 79, 432, 464, 10, 30)),
    "coil fan": ("selv", (AX - 40, AX + 40, AY + HOB_OUT, AY + HOB_OUT + 25, 2, 82)),
}
COIL = (AX - WIND_R, AX + WIND_R, AY - WIND_R, AY + WIND_R, PLATE, LEAD_TOP)
BAYS = {                                   # insides of the closed parts, and what lives in each
    "tall bay": ((-113, 325, -140, 195, 0, 128), ["power board", "board back", "heatsink", "board fan", "heatsink fan"]),
    "controls bay": ((-113, 101, 204, 483, 0, 67), ["controller", "panel", "knob tab"]),
}
WALL = 4.7                                 # polycarbonate
HOB = (AX - HOB_OUT, AX + HOB_OUT, AY - HOB_OUT, AY + HOB_OUT, 0, GLASS_Z + GLASS_T + 2)
BASE = (-125, 445, -155, 570)
GAP, ROOF = 0.010, 0.050                   # m: under the board; from the board to its sheet roof (C5 and C6 are 45 high)
SHROUD = (-37, 300, 2, 195, 0, 62)         # roof that keeps the board fan's air on both faces; behind y 2 only for x over 125
GRILLES = {                                # name: plane point box, bay side
    "left grille (board fan in)": (-113, -113, 10, 180, 3, 123),
    "rear grille (heatsink fan in)": (-6, 114, -140, -140, 5, 120),
    "right grille (board out)": (325, 325, -40, 190, 3, 123),
    "rear grille (heatsink out)": (130, 290, -140, -140, 63, 123),
    "right grille (coil out)": (HOB[1], HOB[1], AY - 120, AY + 120, PLATE, PLATE + 8),
    "front grille (coil out)": (AX - 120, AX + 120, HOB[3], HOB[3], PLATE, PLATE + 8),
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
for bay, (v, inside) in BAYS.items():
    margin = {n: min(min(BOX[n][1][2 * i] - v[2 * i], v[2 * i + 1] - BOX[n][1][2 * i + 1]) for i in range(2)) for n in inside}
    top = min(v[5] - BOX[n][1][5] for n in inside)
    room = f"least side room {min(margin.values()):.0f}, "
    check(min(margin.values(), default=9) >= 3 and top >= 2, f"{bay} holds its parts; {room}head room {top:.0f}")
check(all(gap(v, HOB) >= 5 for v, _ in BAYS.values()), f"bays clear the hob box by {min(gap(v, HOB) for v, _ in BAYS.values()):.1f} (walls {WALL})")
outer = (min(v[0] for v, _ in BAYS.values()) - WALL, max(325 + WALL, HOB[1]), -140 - WALL, BOX["coil fan"][1][3] + 5)
check(BASE[0] <= outer[0] and outer[1] <= BASE[1] and BASE[2] <= outer[2] and outer[3] <= BASE[3], f"everything stands on the {BASE[1]-BASE[0]} x {BASE[3]-BASE[2]} base")

# ---------------------------------------------------------------- 3. metal near the coil
print("3. Coil's no-metal zone")
for n, (_, b) in BOX.items():
    d = axis_gap(b)
    if d < 260:
        check(d >= NO_METAL, f"{n}: {d:.0f} from the coil axis (coil interface.json: no metal inside {NO_METAL})")
print(f"  -- hob box is wood, cement board, G10, silicone, mica: glue, dowels and nylon screws only. Not checked by this script")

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
tall = BAYS["tall bay"][0]
m = min(min(b[0] - tall[0], tall[1] - b[1], b[2] - tall[2], tall[3] - b[3], tall[5] - b[5]) for n, (c, b) in hot.items() if n != "coil")
check(m >= 5, f"live parts to the inside of the plastic walls: {m:.0f}, need 5 (own rule: a pushed-in wall must not touch)")
print("  -- the power board's own low-voltage area (front left) counts as live here; inside the board its design rules check it")

# ---------------------------------------------------------------- 5. glass, seat and pan
print("5. Glass, seat and pan")
under = min(GLASS_X, GLASS_Y) / 2 - SEAT_IN
check(under >= 8, f"glass rests on {under:.1f} or more of seat strip each side")
check(GLASS_Z - MICA - LEAD_TOP >= 0.4, f"mica to the centre lead crossing: {GLASS_Z - MICA - LEAD_TOP:.1f} (thin: gauge it on the real coil)")
strip_z = GLASS_Z - SILICONE - STRIP
check(strip_z > RIM_TOP and SEAT_IN > RIM_R, f"seat strips clear the former's rim: {strip_z - RIM_TOP:.1f} up, {SEAT_IN - RIM_R:.1f} out")
check(HOB_IN > LUG_R * math.cos(math.pi / 4) + 6, "coil lugs fit in the corners")
check(PAN_BASE / 2 < min(GLASS_X, GLASS_Y) / 2 - 10, f"a {PAN_BASE:.0f} pan base stops {min(GLASS_X, GLASS_Y) / 2 - PAN_BASE / 2:.0f} short of the glass edge")
to_wall = AY - PAN_MAX / 2 - (tall[3] + WALL)
check(to_wall >= 15, f"a pan {PAN_MAX:.0f} wide clears the tall bay by {to_wall:.0f}")
check(AX - PAN_MAX / 2 - (101 + WALL) >= 10, f"and the controls by {AX - PAN_MAX / 2 - 101 - WALL:.0f}")
print(f"  -- glass top at {GLASS_Z + GLASS_T:.0f}; lip 2 above it; tall bay's lid {tall[5] + WALL - GLASS_Z - GLASS_T:.0f} above it")
for w in (274.0, 280.0, 304.8):
    check(w / 2 >= SEAT_IN + 8 and w / 2 <= HOB_OUT - 8, f"the same seat takes a {w:.0f} glass, leaving {HOB_OUT - w / 2:.0f} for the lip")

# ---------------------------------------------------------------- 6. leads
print("6. Coil leads (straight distance x 1.3, plus rises)")
# The coil's own frame has y up; here y is down. Turned so its lead holes face the rear, coil (x, y) is drawn at (-x, y).
LEAD_HOLES = [C["lead_exits"][k]["xy"] for k in ("outer_lead_J2", "centre_lead_J5")]
drop_out, drop_mid = ((AX - x, AY + y) for x, y in LEAD_HOLES)
J2, J5 = (174, 171.2), (232, 109)
runs = {"J2 to the coil's outer end, from the former": 1.3 * math.dist(J2, drop_out) + PLATE + 40,
        "J5 to the coil's centre end, from the winding": 1.3 * math.dist(J5, drop_mid) + PLATE + 40 + 65}
for k, v in runs.items():
    print(f"  -- {k}: {math.ceil(v / 10) * 10} mm")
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
a_out = 2 * 0.240 * 0.008 * 0.7                                       # front and right slots, 70 % open


def coil_loss(q):
    dyn = lambda a, k: k * RHO / 2 * (q / a) ** 2
    ch = q / (0.312 * 0.005)                                          # under the winding to the gap ring, as R43
    rim = 2 * math.pi * 0.122 * (GLASS_Z - MICA - RIM_TOP) * 1e-3
    return (dyn(math.pi / 4 * 0.076 ** 2 * 0.5, 1.5) + RHO / 2 * (q / a_jet / 0.65) ** 2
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
q8 = flow(52.0, 40.0, coil_loss)
print(f"  -- the old Arctic P8 Max would leave {winding(q8, COIL_W, 0.6)[0]:.0f} C with weaker jets")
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


area = lambda n: 0.65 * max(GRILLES[n][1] - GRILLES[n][0], GRILLES[n][3] - GRILLES[n][2]) * (GRILLES[n][5] - GRILLES[n][4]) * 1e-6
A_IN, A_OUT = area("left grille (board fan in)"), area("right grille (board out)")          # 65 % open
p, a, b = split(104.6, 130.0)
hu, (_, hp, hb, vt) = under(a)[1], over(b)
warm = ROOM + 5 + 110 / (RHO * CP * (a + b)) / 2                      # 5: some warm air comes round again; 110 W on the board, guessed
print(f"  -- board fan Delta AFB1212VHE-F00 (104.6 Pa, 130 CFM, 0.60 A): {p:.0f} Pa at the board, {a / CFM:.0f} CFM under it at {under(a)[2]:.1f} m/s, {b / CFM:.0f} CFM over it at {vt:.1f} m/s")
NEED_H = 24.0 if warm > 45 else 22.0 if warm > 40 else 19.0           # ../heat-1800/result.txt: passes at 50, 45 and 40 C air
check((hu + hb) / 2 >= NEED_H, f"power board: air {warm:.0f} C; {hu:.0f} W/m2K below, {hb:.0f} (bare board) to {hp:.0f} (small parts) above; average {(hu + hb) / 2:.0f} to {(hu + hp) / 2:.0f}, need {NEED_H:.0f} at this air")
check(A_IN >= 0.013 and A_OUT >= 0.016, f"openings: {A_IN * 1e4:.0f} cm2 in, {A_OUT * 1e4:.0f} cm2 out, open area")
qs = flow(21.6, 56.3, lambda q: 2.5 * RHO / 2 * (q / 0.0075) ** 2)
rs = 0.12 * (100 / (qs / CFM)) ** 0.8                                 # the maker's 0.12 C/W at 100 CFM in a duct, scaled down
check(rs <= 0.40 * 0.75, f"heatsink fan Arctic P12: {qs / CFM:.0f} CFM through its hood, about {rs:.2f} C/W; 0.40 is needed at 28 A (../one-board/cooling.txt)")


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


W, H = BASE[1] - BASE[0], BASE[3] - BASE[2]
Z0 = BASE[3] + 230                                                    # side view: z 0 is drawn here
s = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{BASE[0] - 45} {BASE[2] - 60} {max(W, BASE[3] - BASE[2] + 60) + 75} {Z0 - BASE[2] + 125}" font-family="Helvetica,Arial,sans-serif" font-size="11">',
     '<defs><marker id="t" markerWidth="8" markerHeight="8" refX="4" refY="4"><path d="M1 7L7 1" stroke="#000"/></marker></defs>',
     f'<rect x="{BASE[0] - 45}" y="{BASE[2] - 60}" width="{W + 75}" height="{Z0 - BASE[2] + 125}" fill="#fff"/>',
     f'<text x="{BASE[0]}" y="{BASE[2] - 45}" font-size="13">Plan, covers off, mm. You stand at the bottom. Dark red: resonant (950 V peak). Pale red: mains. Blue: low voltage. Green: earthed.</text>',
     rect(BASE, 'fill="#fbf6ea" stroke="#777"')]
for v, _ in BAYS.values():
    s.append(rect(v, SHELL))
s.append(rect(SHROUD, DASH))
s.append(rect(HOB, SHELL))
s.append(rect((AX - HOB_IN, AX + HOB_IN, AY - HOB_IN, AY + HOB_IN), 'fill="none" stroke="#222"'))
for n, (c, b) in BOX.items():
    s.append(rect(b, FILL[c], n))
s.append(f'<circle cx="{AX}" cy="{AY}" r="{WIND_R}" {FILL["tank"]}/><circle cx="{AX}" cy="{AY}" r="26" fill="#fff" stroke="#922"/>')
s.append(rect((AX - GLASS_X / 2, AX + GLASS_X / 2, AY - GLASS_Y / 2, AY + GLASS_Y / 2), DASH))
s.append(f'<circle cx="{AX}" cy="{AY}" r="{NO_METAL}" {DASH}/><circle cx="{AX}" cy="{AY}" r="{PAN_BASE / 2}" fill="none" stroke="#888"/>')
s.append(f'<text x="{AX - 60}" y="{AY + 50}">coil, winding 239</text><text x="{AX - 60}" y="{AY + 64}">largest pan base {PAN_BASE:.0f}</text><text x="{AX - 60}" y="{AY + 78}">glass {GLASS_X:.0f} x {GLASS_Y:.0f}</text><text x="{AX - 60}" y="{AY + 92}">no metal inside {2 * NO_METAL}</text>')
s.append(f'<text x="{AX - 20}" y="{AY + 4}">sensors</text>')
pts = lambda p: " ".join(f"{x:.0f},{y:.0f}" for x, y in p)
for p in ([J2, (240, 196), drop_out], [J5, (262, 180), drop_mid]):
    s.append(f'<polyline points="{pts(p)}" fill="none" stroke="#c00" stroke-width="3" opacity="0.6"/>')
s.append(f'<polyline points="{pts([(325, -25), (268, -23), (275, 9)])}" fill="none" stroke="#c60" stroke-width="4"/><text x="332" y="-28">inlet</text>')
arrow = lambda x0, y0, x1, y1, t, tx, ty: (f'<line x1="{x0}" y1="{y0}" x2="{x1}" y2="{y1}" stroke="#08a" stroke-width="3"/><circle cx="{x1}" cy="{y1}" r="4" fill="#08a"/><text x="{tx}" y="{ty}" fill="#068">{t}</text>')
s += [arrow(-122, 95, -80, 95, "air in", -160, 85), arrow(54, -160, 54, -132, "air in", 62, -147), arrow(305, 80, 345, 80, "out", 335, 70),
      arrow(AX, 583, AX, 564, "air in", AX + 8, 586), arrow(425, AY, 456, AY, "out", 440, AY - 8), arrow(AX + 90, 510, AX + 90, 550, "out", AX + 98, 553)]
s += [dim(BASE[0], BASE[2] - 14, BASE[1], BASE[2] - 14, f"{W}"), dim(BASE[0] - 20, BASE[2], BASE[0] - 20, BASE[3], f"{H}", -14, 0),
      dim(HOB[0], HOB[2] + 12, HOB[1], HOB[2] + 12, f"{HOB[1] - HOB[0]:.0f}", 90, 11), dim(AX, 190, AX, AY - WIND_R, f"{AY - WIND_R - 190:.0f}", 14, 0)]


def side(b, style, label="", at=(3, 12)):                             # looking from the right: rear on the left
    y0, y1 = b[2], b[3]
    return rect((y0, y1, Z0 - b[5], Z0 - b[4]), style, label, at=at)


s.append(f'<text x="{BASE[0]}" y="{Z0 - 185}" font-size="13">Side view, cut through the coil, seen from the right. Rear is on the left. Heights above the base board.</text>')
s.append(side((0, 0, BASE[2], BASE[3], -6.4, 0), 'fill="#ccc" stroke="#777"') + side((0, 0, BASE[2], BASE[3], -24.4, -6.4), 'fill="#e8d3a8" stroke="#777"', "18 birch under 6.4 cement board", (5, 13)))
s.append(side(BAYS["tall bay"][0], SHELL, "tall bay, lid at 128", (170, 14)))
for n in ("heatsink fan", "heatsink", "power board", "coil fan"):
    s.append(side(BOX[n][1], FILL[BOX[n][0]], n, (3, 14 if n != "coil fan" else 45)))
s.append(side((0, 0, *SHROUD[2:4], 62, 64), 'fill="#888"'))
for y in (HOB[2], AY + HOB_IN):
    s.append(side((0, 0, y, y + 18.4, 0, strip_z), 'fill="#e8d3a8" stroke="#777"'))
s.append(side((0, 0, AY - HOB_IN, AY + HOB_IN, PLATE - 3.2, PLATE), 'fill="#b9c77a" stroke="#460"', "jet plate, G10; air comes up through it", (45, 16)))
s.append(side((0, 0, AY - RIM_R, AY + RIM_R, PLATE, WIND_TOP), FILL["tank"]))
for a, b in ((AY - HOB_OUT, AY - SEAT_IN), (AY + SEAT_IN, AY + HOB_OUT)):
    s.append(side((0, 0, a, b, strip_z, strip_z + STRIP), 'fill="#b9c77a" stroke="#460"'))
s.append(side((0, 0, AY - GLASS_Y / 2, AY + GLASS_Y / 2, GLASS_Z, GLASS_Z + GLASS_T), 'fill="#234" stroke="#123"'))
for a, b in ((AY - HOB_OUT, AY - GLASS_Y / 2 - 2), (AY + GLASS_Y / 2 + 2, AY + HOB_OUT + 15)):
    s.append(side((0, 0, a, b, strip_z + STRIP, HOB[5]), 'fill="#c79a5a" stroke="#742"'))
s.append(side((0, 0, AY - PAN_BASE / 2, AY + PAN_BASE / 2, GLASS_Z + GLASS_T, GLASS_Z + GLASS_T + 45), DASH, "pan", (110, 28)))
s += [dim(BASE[3] - 5, Z0, BASE[3] - 5, Z0 - GLASS_Z - GLASS_T, f"{GLASS_Z + GLASS_T:.0f}", 14, 0), dim(BASE[2] - 12, Z0, BASE[2] - 12, Z0 - 128, "128", -14, 0),
      dim(AY - HOB_IN + 14, Z0, AY - HOB_IN + 14, Z0 - PLATE + 3.2, f"{PLATE - 3.2:.0f}", 12, 0)]
s.append(f'<text x="{BASE[0]}" y="{Z0 + 42}">Stack at the coil, up from the jet plate (0): winding top 8.4, centre lead 12.0, mica 12.5 to 13.0, glass 13 to 17, lip 19.</text>')
s.append(f'<text x="{BASE[0]}" y="{Z0 + 57}">Heights are allowances, not measured. Written by layout.py.</text></svg>')
open(os.path.join(HERE, "layout.svg"), "w").write("\n".join(s) + "\n")

L = 2 * HOB_IN
t = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{L}mm" height="{L}mm" viewBox="{-L / 2} {-L / 2} {L} {L}" font-family="Helvetica,Arial,sans-serif" font-size="5">',
     f'<rect x="{-L / 2}" y="{-L / 2}" width="{L}" height="{L}" fill="#fff" stroke="#000" stroke-width="0.3"/>']
for k in range(10):
    t.append(f'<rect x="29.5" y="-9.6" width="90" height="19.2" transform="scale(-1 1) rotate({C["ferrite_bars"]["angles"][k]})" fill="none" stroke="#999" stroke-width="0.2"/>')
t += [f'<circle cx="{-x}" cy="{y}" r="{HD / 2}" fill="none" stroke="#000" stroke-width="0.25"/>' for x, y in holes]
t += [f'<circle cx="{-x}" cy="{y}" r="6" fill="none" stroke="#c00" stroke-width="0.4"/>' for x, y in LEAD_HOLES]
t.append('<circle cx="0" cy="0" r="6" fill="none" stroke="#357" stroke-width="0.4"/>')
t += [f'<circle cx="{127 * math.cos(math.radians(a)):.2f}" cy="{127 * math.sin(math.radians(a)):.2f}" r="1.7" fill="none" stroke="#357" stroke-width="0.4"/>' for a in (45, 135, 225, 315)]
t.append(f'<text x="-140" y="-138">Jet plate {L:.0f} x {L:.0f} x 3.2 G10, seen from above, rear at the top. Print at 100 %: check the outline. {len(holes)} holes of {HD:.0f}.</text>')
t.append('<text x="-140" y="135">Red: 12 mm lead holes. Blue: 12 mm sensor lead hole, four 3.4 mm lug holes (nylon screws).</text><text x="-140" y="142">Seal the lead and sensor holes with silicone: a gap there steals the air. Grey: spokes; match them to the real former.</text></svg>')
open(os.path.join(HERE, "jet_plate.svg"), "w").write("\n".join(t) + "\n")
print("RESULT: " + ("PASS" if not fails else f"{fails} FAIL"))
sys.exit(1 if fails else 0)
