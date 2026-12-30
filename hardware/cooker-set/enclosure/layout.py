#!/usr/bin/env python3
"""Stacked cooker box: check the layout and draw it. Run with KiCad's Python: layout.py [--break]

Writes layout.svg (plan and side view) and jet_plate.svg (drilling template, 1:1). Exit 1 on any FAIL.
mm, same frame as bench-cooker/check_cooker.py: the power board's own, x 0 to 290 and y 0 to 190. The cook stands at low x and looks toward high x:
x runs from front to rear, y from left to right. Turning the box round the board this way (2026-12-23) took it from 399 x 466 to 367 x 399.
z 0 is the top of the G10 base. Bottom layer: boards. Then the earthed shield, the coil's air space, coil, glass. Heights and "allow" sizes are typed in, not measured.
"""
import json, math, os, re, sys
sys.dont_write_bytecode = True
import pcbnew
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import air as AIRFLOW

HERE = os.path.dirname(os.path.abspath(__file__))
SET = os.path.dirname(HERE)
BREAK = "--break" in sys.argv
fails = 0


def check(ok, text):
    global fails
    fails += not ok
    print(("PASS " if ok else "FAIL ") + text)


OPEN_ = {}


def met(ok, item, text):
    """A limit the design is known to miss, with its line in OPEN.md: never printed as passed, and an error if that line is gone."""
    if not ok: OPEN_[item] = OPEN_.get(item, 0) + 1
    print(("PASS " if ok else f"NOT MET ({item}) ") + text)


# ---------------------------------------------------------------- layout: x0 x1 y0 y1 z0 z1
AX, AY = 160.0, 141.0                      # coil axis
PLATE = 86.0                               # top of the jet plate; the coil former stands on it (coil-r1's local z = 0)
C = json.load(open(os.path.join(SET, "coil/interface.json")))
Z = C["height_stack_z"]
WIND_TOP, COMB_TOP, RIM_TOP = PLATE + Z["winding"][1], PLATE + Z["comb_top"], PLATE + Z["rim_top"]
WIND_R, RIM_R, LUG_R = (C["outer_diameter"][k] / 2 for k in ("winding_copper", "former_rim", "over_lugs"))
NO_METAL = C["no_metal_zone"]["radius"]
GLASS_T, GLASS_Z = 4.0, PLATE + Z["glass_underside"]
GLASS_X, GLASS_Y = 279.4, 274.3            # Vollrath 59500P5-1, 11 x 10.8 in as listed
MICA, SILICONE, STRIP = 0.5, 1.6, 3.2      # under the glass; under its edge; G10 seat strips
SEAT_IN = 127.0                            # half width of the seat opening
PAN_BASE, PAN_MAX = 250.0, 300.0
GAP_MAX = 3.0                              # grille slot width

SHIELD = (12, 306, -5, 287, 63.5, 65)      # 1.5 mm aluminium, earthed; cut back at the heatsink and at the mains inlet
LINING = (-29, 309, -37, 287, 62, 63.5)    # 1.5 mm polycarbonate under it, one piece: insulation and the board's roof
SCOOP = (-29, -14, 64, 124)                                            # cut out of the lining's front edge, under the coil duct: the fan's space feeds the duct from below as well
SLOT = (148, 258, 83, 198)                 # one opening in the metal over J2 and J5: in separate holes the metal between would heat up
PILLARS = {"J2": (174, 171.2), "J5": (232, 109)}     # brass posts carry both terminals up through the lining
PILLAR_R, HOLE_R = 4.0, 6.0                # round 8 mm brass rod, two flats filed near its top; the tray lifts off over it
NOTCH = (-29, 124, -37, 6.5)               # cut out of the lining for the heatsink, no more
SNOTCH = (12, 135, -5, 17.5)                # cut out of the metal: it stands 11 back from the lining's edge there
INOTCH = (250, 306, -5, 6)                 # and at the mains inlet
HNOTCH = (-29, -11, -37, 20.5)             # the lining too, for the hood between the heatsink and its fan
CORNERS = ((299.5, 311, 277.5, 289), (-2, 12, 277.5, 289), (299.5, 311, -5, 7.5))   # cut from tray and jet plate: they lift past the bosses that hold the deck
LNOTCH = (262, 311, -37, -3)               # the lining too: the inlet stands over it and the tray must lift straight up
POST_UP, PAD, BLOCK = 12.5, 1.4, 6.35       # post top above the lining; the silicone pad under each post's G10 block, squeezed from 1.6; the block
FENCE = (22.5, 1.6)                        # printed ring that stands on the lining round each post, up to the post's top, and keeps the tray's water off it: outer radius, wall
BOX = {                                    # class: tank, mains, selv, earth
    "power board": ("tank", (0, 290, 0, 190, 10, 57)),
    "board back": ("mains", (130, 290, -36.5, 0, 10, 45)),
    "heatsink": ("earth", (-12, 121, -66.1, 1.6, 16, 93)),
    "right fan": ("selv", (-70, -32, 54, 134, 1.5, 81.5)),      # feeds the board and the coil; its top 18 mm looks over the shield into the coil's air space
    "left fan": ("selv", (-68, -30, -62, 18, 14, 94)),
    "controller": ("selv", (-25, 181, 192, 268, 10, 40) if BREAK else (-25, 181, 207, 283, 10, 40)),
    "panel": ("selv", (-74, 7, 22, 192, 83.5, 97.2)),     # board top at z 88, its display right under the deck; its lowest part but J7 ends at 83.6
    "panel plug": ("selv", (-44, -34, 156, 190, 73, 84)), # J7 with its cable
    "probe plug": ("selv", (-73, -53, 184, 192, 73, 84)), # panel J10 with its cable
    "knob tab": ("selv", (-62, -30, 206, 270, 90, 101.8)),   # in a pocket under the deck, which is 2.0 thick there
}
COIL = (AX - WIND_R, AX + WIND_R, AY - WIND_R, AY + WIND_R, PLATE, COMB_TOP)
DECK_Z, DECK_T = GLASS_Z - 1.6, 6.35       # the deck lies on the walls; the seat strips are glued and screwed under its edge
IN = (-78, 312, -68, 290, 0, DECK_Z)       # inside of the walls, up to the deck
BASE, FEET, RAIL = 3.2, 8.0, 7.0           # G10 base: no metal under the live board; the rail round the deck, but for its overflows (dims.py)
LOW = (25, 7.5, 32)                         # power board in front of x 25 and beyond y 7.5, where the transistors end: nothing taller than z 32 (film capacitor C41, taken as 20 tall)
RECESS = 1.5                               # cut into the left wall, inside, beside the heatsink
WALL = 4.7                                 # polycarbonate
GAP, ROOF = 0.010, 0.050                   # m: under the board; from the board to its roof
PLENUM = PLATE - 3.2 - SHIELD[5]           # air space between shield and jet plate
SILL, OUTLET = 1.7, 10.2                                 # the coil's air outlets: floor and top above the jet plate. Water on the plate leaves over that floor
EARTH = {"rear": (301.0, 311.6, 10.3, 189.9), "left": (139.9, 253.1, -67.6, -55.0)}      # stainless strips, earthed, let into those floors over their whole width: what leaves runs over one
EARTH_T, EARTH_SCREW = 0.25, {"rear": (305.0, 75.0), "left": (246.0, -59.0)}              # their thickness; the M3 screw that holds each one's earth lead, under the plate
THERMO = {                                 # Cantherm F20A: 17.8 x 9.2 x 5.4, screwed down by its tab
    "heatsink thermostat": (-10, 8, -0.4, 5, 47, 56.2),       # on the heatsink's plate, above the transistors
    "coil air thermostat": (266, 283.8, 40, 49.2, PLATE, PLATE + 5.4),  # on the jet plate, in the air on its way out
    "relay thermostat": (207.7, 225.5, -9.3, -0.1, 11.6, 17.0),   # glued on the board, its case on l_sw between F3, F4 and K1; its tab to the left, its leads up at K1
}
CUTOFF = (88.7, 99.7, -0.4, 5, 49.6, 53.6)  # one-shot cutoff above BR1, where bench-sink-r1 puts it (its z 40 is 51.6 here); its metal is LIVE: two layers of polyimide tape and a cushioned clamp
STACK = {"H1": (283.5, 181.5), "H2": (217.5, -32.0), "H3": (6.0, 180.0), "H5": (24.0, 74.0), "H6": (88.0, 100.0), "H9": (142.0, 4.0), "H13": (285.0, 141.0)}   # nylon M3 stacks up through the power board's own holes carry the tray
POSTS = {"P1": (-20, 30), "P2": (-1.5, 197.5), "P3": (110, 198.5), "P4": (300, 40), "P5": (205, 270)}      # nylon M4 posts from the base do the rest
QX = (9.95, 27.95, 50.05, 68.05)           # middles of Q5, Q6, Q3, Q2
SINK_FEET = [(5, -20), (5, -53), (104, -20), (104, -53)]                                # four M4 screws up through the base into the heatsink's lowest fin; 8 mm holes let it float while it is clamped
FILTER = (194, 300, 215, 259, 2, 56)        # kept free for a mains filter board of a later round, all live: box.py --check finds nothing in it. Behind the controller, before no grille, in still air: its own heat needs its own sum. What stands nearer than 8 to the leads in front of it (y 213.5) needs a case of its own
STUD = (301, 60)                           # the shield's earth stud, off the end of the power board
OPENS = {"heatsink thermostat": 85.0, "coil air thermostat": 90.0, "relay thermostat": 100.0}   # C, each +-5; the cutoff 105 to 110, not above 86 in use
INLET = (266, 312, -67, -7, 65, 93)        # mains inlet in the rear wall, left corner, above the board outlet; its drawing: 31.8 long, 24 of it inside the wall; 22 more for plugs and the bend of the wires
GRILLES = {                                # name: plane point box
    "front grille (right fan in)": (IN[0], IN[0], 38.4, 149.6, 3, 82),
    "front grille (left fan in)": (IN[0], IN[0], -62, 18, 14, 94),
    "left grille (heatsink out)": (125, 200, IN[2], IN[2], 10, 83),
    "rear grille (board out)": (IN[1], IN[1], -36, 190, 3, 60),
    "left grille (board out)": (210, 261, IN[2], IN[2], 3, 60),
    "rear grille (coil out)": (IN[1], IN[1], 10, 190, PLATE + SILL, PLATE + OUTLET),
    "left grille (coil out)": (140, 253, IN[2], IN[2], PLATE + SILL, PLATE + OUTLET),
}


# Upright vanes in the front wall before the right fan, in place of louvres since 2026-12-27: they turn the air sideways, drops hit them and run down to a floor that falls to the outside, behind a dam (box.py: vanes; spill.py part 4).
# out, in: the row's ends at the wall's face and at the vanes' inner edges, n: passages; deep: front to back; thick; dam: its top and thickness; ties: slats across them, middle to middle, and their thickness
VANES = {"out": (42.6, 145.4), "in": (38.4, 149.6), "n": 20, "deep": 6.6, "thick": 1.0, "dam": (11.0, 1.0), "ties": (5.4, 1.0)}
VANES["turn"] = math.degrees(math.atan((VANES["out"][0] - VANES["in"][0]) / VANES["deep"]))              # each half leans away from the fan's middle, against the way the air is drawn in; the other way 36 % of 50 um drops flew along it (drops.py)
VANES["way"] = (VANES["out"][1] - VANES["out"][0]) / VANES["n"] * math.cos(math.radians(VANES["turn"])) - VANES["thick"]      # a passage's width, square to its vanes


JET = (13.0, 309.0, 8.0, 287.0)           # jet plate, G10 3.2; it is also the lid of the air space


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
        q = {r: next(p.GetPosition().x / 1e6 for p in b.FindFootprintByReference(r).Pads() if p.GetNumber() == "2") for r in ("Q5", "Q6", "Q3", "Q2")}
        check(all(abs(a - w) < 0.05 for a, w in zip(q.values(), QX)), f"{path}: the four transistors stand where the clamp bar's springs press")
        want_at = {"J1": (274.6, 9.2), "J2": (174, 171.2), "J5": (232, 109), "J6": (109.4, 179), "J17": (136, -32.5)}
        check(all(math.dist(at[r], want_at[r]) < 0.2 for r in at), f"{path}: J1, J2, J5, J6, J17 where the leads expect them")

# ---------------------------------------------------------------- 2. fit
print("2. Fit")
names = list(BOX)
hits = [f"{a} / {b}" for i, a in enumerate(names) for b in names[i + 1:]
        if gap(BOX[a][1], BOX[b][1]) == 0 and {a, b} not in ({"heatsink", "power board"}, {"board back", "power board"}, {"panel", "panel plug"}, {"panel", "probe plug"})]
check(not hits, "no two parts overlap" + ("" if not hits else ": " + ", ".join(hits)))
side = {n: min(b[0] - IN[0], IN[1] - b[1], b[2] - IN[2], IN[3] - b[3]) for n, (_, b) in BOX.items()}
side["heatsink"] += RECESS                                            # its fins stand opposite a shallow recess in the wall
check(min(side.values()) >= 3, f"all parts inside the walls; least side room {min(side.values()):.0f} ({min(side, key=side.get)})")
hit = [n for n, (_, b) in BOX.items() if n not in ("heatsink", "left fan") and gap(b, LINING) == 0]   # both are notched for these two
check(not hit, "no part cuts the shield or its lining" + "".join(": " + n for n in hit))
least = min((LINING[4] - b[5], n) for n, (_, b) in BOX.items() if b[5] < SHIELD[4])
check(least[0] >= 0.5, f"tallest part under the lining clears it by {least[0]:.1f} ({least[1]})")
jp = (*JET, PLATE - 3.2, PLATE)
near = min((gap(b, jp), n) for n, (_, b) in BOX.items())
check(near[0] >= 3, f"jet plate clears every part; nearest is the {near[1]}, {near[0]:.1f}")
W, H, TALL = IN[3] - IN[2] + 2 * WALL, IN[1] - IN[0] + 2 * WALL, DECK_Z + DECK_T + RAIL + BASE + FEET
check(W <= 370 and H <= 400 and TALL <= 125, f"outside {W:.0f} wide x {H:.0f} deep, {TALL:.0f} tall with its feet")

# ---------------------------------------------------------------- 3. metal near the coil
print("3. Metal near the coil (stack_field.txt)")
F = dict(re.findall(r"^(\w+) = ([\d.]+)", open(os.path.join(HERE, "stack_field.txt")).read(), re.M))
F = {k: float(v) for k, v in F.items()}
check(abs(PLATE - SHIELD[5] - F["sheet_gap"]) <= 1.5, f"shield {PLATE - SHIELD[5]:.0f} under the ferrite, as solved")
hs = axis_gap(BOX["heatsink"][1])
check(hs >= F["ring_r"] - 1, f"heatsink {hs:.0f} from the coil axis; a full metal ring at {F['ring_r']:.0f} was solved, this covers a seventh of it")
check(min(F["L_ring"], F["L_free"]) >= 82, f"coil {F['L_free']:.1f} uH over the shield, {F['L_ring']:.1f} at worst with that ring; 82 to 91 reaches 1710 W (../tank/values_1800.txt)")
print(f"  -- shield heat at 28 A: {F['W_pan']:.0f} W with a pan, {F['W_free']:.0f} W without")
edge = min(AX - SHIELD[0], SHIELD[1] - AX, SHIELD[3] - AY, AY - SHIELD[2])
check(edge >= F["small_r"], f"shield reaches {edge:.0f} or more from the axis, but for its cut corners ({math.dist((AX, AY), (SNOTCH[1], SNOTCH[3])):.0f} at the nearest); {F['small_r']:.0f} was solved too: {F['L_small']:.1f} uH, {F['W_small']:.0f} W in it with no pan")
for n, least in (("panel", 150), ("knob tab", 190)):
    check(axis_gap(BOX[n][1]) >= least, f"{n}: {axis_gap(BOX[n][1]):.0f} from the axis, own rule {least}")
kx, ky = (BOX["knob tab"][1][0] + BOX["knob tab"][1][1]) / 2, (BOX["knob tab"][1][2] + BOX["knob tab"][1][3]) / 2
check(ky > AY + 60 and kx < 0, f"the knob is at the front right as the cook sees it: {ky - AY:.0f} right of the coil's axis, {AX - kx:.0f} before it (REQUIREMENTS.md, H7)")
print(f"  -- stray field with no pan: {F['mT_board']:.2f} mT at most well under the shield, {F['mT_edge']:.2f} mT under its nearest edge, {F['mT_knob']:.2f} mT at the knob sensor; its magnet gives tens of mT")
print(f"  -- under the opening, as if there were no shield: {F['mT_open']:.2f} mT at most, about {2 * math.pi * 40e3 * F['mT_open'] * 1e-3 * 1e-4 * 1e3:.0f} mV peak in each cm2 of loop at 40 kHz; coil {F['L_open']:.1f} uH with no shield at all")

# ---------------------------------------------------------------- 4. separation
print("4. Separation (8 mm mains and 12.6 mm tank come from R43's rules; tank scaled from 640 to 850 V peak. Not a standard.)")
NEED = {"mains": 8.0, "tank": 12.6 * 850 / 640}


def board_gap(o):
    """Power board to a part, with its front strip as low as the parts there really are."""
    x0, x1, y0, y1, z0, z1 = BOX["power board"][1]
    return min(gap((x0, LOW[0], LOW[1], y1, z0, LOW[2]), o), gap((LOW[0], x1, y0, y1, z0, z1), o), gap((x0, LOW[0], y0, LOW[1], z0, z1), o))


hot = {n: v for n, v in BOX.items() if v[0] in NEED}
hot["coil"] = ("tank", COIL)
hot["mains filter's reserved space"] = ("mains", FILTER)
for n, (cls, b) in hot.items():
    near = min((board_gap(o) if n == "power board" else gap(b, o), m) for m, (c, o) in BOX.items() if c == "selv")
    check(near[0] >= NEED[cls], f"{n} to {near[1]} (low voltage): {near[0]:.0f}, need {NEED[cls]:.1f}")
    if n != "power board":                                            # its transistors sit on the heatsink; the pad and the board's own gaps cover it
        d = gap(b, BOX["heatsink"][1])
        check(d >= NEED[cls], f"{n} to the earthed heatsink: {d:.0f}, need {NEED[cls]:.1f}")
    g = min((gap(b, o), m) for m, o in GRILLES.items())
    check(g[0] >= 20, f"{n} to {g[1]}: {g[0]:.0f} behind {GAP_MAX:.0f} mm slots, need 20 (own rule)")
check(PLATE - SHIELD[5] >= NEED["tank"], f"coil's ferrite to the earthed shield: {PLATE - SHIELD[5]:.0f}, need {NEED['tank']:.1f}")
m = min(min(b[0] - IN[0], IN[1] - b[1], b[2] - IN[2], IN[3] - b[3], IN[5] - b[5]) for n, (c, b) in hot.items() if n != "coil")
check(m >= 5, f"live parts to the inside of the plastic walls: {m:.0f}, need 5 (own rule: a pushed-in wall must not touch)")
metal = min(gap(INLET, (SHIELD[0], INOTCH[0], *SHIELD[2:])), gap(INLET, (SHIELD[0], SHIELD[1], INOTCH[3], *SHIELD[3:])))
for what, d in (("shield, cut back there", metal), ("heatsink", gap(INLET, BOX["heatsink"][1]))):
    check(d >= NEED["mains"], f"mains inlet to the earthed {what}: {d:.0f}, need {NEED['mains']:.0f}")
check(gap(INLET, (*JET, PLATE - 3.2, PLATE)) > 0, "mains inlet clears the jet plate")
apart = lambda a, b: max(b[0] - a[1], a[0] - b[1], b[2] - a[3], a[2] - b[3])         # seen from above
tray = [(LNOTCH[0], LINING[1], LNOTCH[3], LINING[3]), (LINING[0], LNOTCH[0], LINING[2], LINING[3])]
lift = min(apart(INLET, q) for q in tray)
check(lift >= 3, f"with the top off (panel and knob tab hang from it) the lining lifts straight past the inlet: {lift:.0f} beside it")
check(min(apart(BOX["heatsink"][1], (LINING[0], LINING[1], NOTCH[3], LINING[3])), apart(BOX["heatsink"][1], (NOTCH[1], LINING[1], LINING[2], LINING[3]))) >= 2.9, "and past the heatsink with 3 or more, wherever its floating mount leaves it (2.5)")
round_cut = LINING[4] - BOX["board back"][1][5] + 1.5 + min(LNOTCH[0] - INOTCH[0], INOTCH[3] - LNOTCH[3])
check(round_cut >= NEED["mains"], f"board back up through that cut to the shield: {round_cut:.0f}, need {NEED['mains']:.0f}")
# Tank parts under the shield: straight up is solid plastic, so the way through air is round the lining's edge or through a hole in it.
BOARD = os.path.join(SET, "power-s59/board/section.kicad_pcb")
TANK, front = [], []
for f in pcbnew.LoadBoard(BOARD).GetFootprints():
    q = f.GetBoundingBox(False)
    if q.GetLeft() / 1e6 < LOW[0] and q.GetBottom() / 1e6 > LOW[1] and max(q.GetWidth(), q.GetHeight()) / 1e6 > 10 and f.GetReference()[0] != "H":
        front.append(f.GetReference())
    if {q.GetNetname() for q in f.Pads()} & {"coil_out", "coil_ret", "coil_feed", "sw_a", "sw_b"}:
        q = f.GetBoundingBox(False)
        TANK.append((f.GetReference(), q.GetLeft() / 1e6, q.GetRight() / 1e6, q.GetTop() / 1e6, q.GetBottom() / 1e6))
UP = LINING[4] - BOX["power board"][1][5]                             # every part taken as tall as the board's 47 mm allowance
def out_of(t, box):
    return t[2] <= box[0] or t[1] >= box[1] or t[4] <= box[2] or t[3] >= box[3]


check(set(front) <= {"C40", "C41", "U42", "R20", "R18", "W8"}, f"board's front strip, taken as 20 tall: its only parts over 10 long are {', '.join(sorted(front))}")
bare = [t[0] for t in TANK if not out_of(t, NOTCH)]
check(all(out_of(t, LNOTCH) for t in TANK), "no part at tank or bridge voltage stands under the lining's cut at the inlet")
# round each edge of the lining: sideways and up from the nearest part, through its thickness, back over it to the metal
round_edge = min((math.hypot(max(d, 0), UP) + 1.5 + lap, t[0]) for t in TANK for d, lap in (
    (t[1] - LINING[0], SHIELD[0] - LINING[0]), (t[1] - SCOOP[1], SHIELD[0] - SCOOP[1]), (LINING[1] - t[2], LINING[1] - SHIELD[1]), (t[3] - LINING[2], SHIELD[2] - LINING[2]), (LINING[3] - t[4], LINING[3] - SHIELD[3])))
over = lambda t: max(LINING[0] - t[1], t[2] - LINING[1], LINING[2] - t[3], t[4] - LINING[3])
check(all(over(t) < 0 for t in TANK), f"the lining's outline covers all {len(TANK)} parts at tank or bridge voltage")
back = min(SNOTCH[1] - NOTCH[1], SNOTCH[3] - NOTCH[3])
check(back + UP + 1.5 >= NEED["tank"], f"round the lining's edge at the heatsink to the metal: {back + UP + 1.5:.1f}, need {NEED['tank']:.1f}. Partly under that edge: {', '.join(bare) or 'none'}")
b = BOX["heatsink"][1]
check(b[1] <= NOTCH[1] and b[3] <= NOTCH[3] and BOX["left fan"][1][1] <= LINING[0], "the heatsink fits its cut-out in the lining, and its fan stands clear of the lining")
hf = BOX["left fan"][1]
d = min((math.hypot(max(hf[0] - t[2], t[1] - hf[1], 0), max(hf[2] - t[4], t[3] - hf[3], 0)), t[0]) for t in TANK)
check(d[0] >= NEED["tank"], f"nearest part at bridge or tank voltage to the left fan: {d[1]}, {d[0]:.0f}, need {NEED['tank']:.1f}")
check(round_edge[0] >= NEED["tank"], f"round the lining's outer edge to the metal: {round_edge[0]:.0f} of air, from {round_edge[1]}, need {NEED['tank']:.1f}")
for n, (x, y) in PILLARS.items():                                      # the post itself is live: to bare metal on the shield's level
    d = min(x - SLOT[0], SLOT[1] - x, y - SLOT[2], SLOT[3] - y) - PILLAR_R - 5       # 5: the ring lug on top
    check(d >= NEED["tank"], f"{n}'s post and lug to the shield's edge: {d:.1f}, need {NEED['tank']:.1f}")
for n, (x, y) in PILLARS.items():
    d = FENCE[0] - 5
    check(d >= NEED["tank"] and min(x - SLOT[0], SLOT[1] - x, y - SLOT[2], SLOT[3] - y) > FENCE[0], f"{n}'s fence stands on the lining inside the shield's opening; {d:.1f} of air from the lug to its outside, where water may stand, need {NEED['tank']:.1f}")
round_ = 18.0 - PILLAR_R + (PAD + BLOCK) + (FENCE[0] - FENCE[1] - 18.0) + POST_UP + FENCE[1]
print(f"  -- from post to that water over the surfaces of block, lining and fence: {round_:.0f} or more, dry. Wet, those surfaces insulate less, and no figure is claimed (../OPEN.md, R15)")
for n, e in EARTH.items():
    z = PLATE + SILL
    b = (*e, z - EARTH_T, z)
    d = math.hypot(max(b[0] - AX, 0, AX - b[1]), max(b[2] - AY, 0, AY - b[3])) - max(WIND_R, C["ferrite_bars"]["radius"][1])
    lead = min(math.hypot(max(b[0] - AX + y, 0, AX - y - b[1]), max(b[2] - AY + x, 0, AY - x - b[3])) for x, y in (C["lead_exits"][k]["xy"] for k in ("outer_lead_J2", "centre_lead_J5"))) - 1.8
    check(min(d, lead) >= NEED["tank"], f"earthed strip in the {n} outlet: {d:.1f} from winding and ferrite, {lead:.1f} from the coil's leads, need {NEED['tank']:.1f}")
    d = min(gap(b, THERMO["coil air thermostat"]), gap(b, INLET), gap(b, BOX["board back"][1]))
    check(d >= NEED["mains"], f"and {d:.1f} from the nearest part on the mains: thermostat, inlet or board; need {NEED['mains']:.0f}")
eddy = lambda sigma, t, w, long: sigma * (2 * math.pi * 40e3 * F["mT_strip"] * 1e-3) ** 2 * t * w ** 3 / 24 * long      # thin strip, the field square to it, too thin to push it back
e = EARTH["rear"]
W_STRIP = eddy(1.4e6, EARTH_T * 1e-3, (e[1] - e[0]) * 1e-3, (e[3] - e[2]) * 1e-3)
check(W_STRIP <= 1.0, f"the coil's field there, {F['mT_strip']:.2f} mT, puts {W_STRIP:.1f} W into the rear strip of stainless steel, over its whole length as if all of it lay at the nearest place; 1 wanted. In brass it would be about {eddy(1.6e7, EARTH_T * 1e-3, (e[1] - e[0]) * 1e-3, (e[3] - e[2]) * 1e-3):.0f}. Each strip has one lead, so no loop closes round the coil's field")
print("  -- under the board: 7 of air, then the 3.2 G10 base; nothing metal is there")
print("  -- the power board's own low-voltage area (front left) counts as live here; inside the board its design rules check it")

# ---------------------------------------------------------------- 5. glass, seat and pan
print("5. Glass, seat and pan")
under = min(GLASS_X, GLASS_Y) / 2 - SEAT_IN
check(under >= 8, f"glass rests on {under:.1f} or more of seat strip each side")
check(PLATE + Z["centre_lead_top"] < PLATE + Z["winding"][0] and GLASS_Z - MICA - COMB_TOP >= 3.8, f"no lead over the winding; mica to the highest thing of the coil, its plastic comb: {GLASS_Z - MICA - COMB_TOP:.1f}. A 1.8 kg pan dropped 150 needs 3.5")
strip_z = GLASS_Z - SILICONE - STRIP
check(strip_z > RIM_TOP and SEAT_IN > RIM_R, f"seat strips clear the former's rim: {strip_z - RIM_TOP:.1f} up, {SEAT_IN - RIM_R:.1f} out")
check(min(AX - JET[0], JET[1] - AX, AY - JET[2], JET[3] - AY) >= LUG_R * math.cos(math.pi / 4) + 6, "coil lugs fit")
check(PAN_BASE / 2 < min(GLASS_X, GLASS_Y) / 2 - 10, f"a {PAN_BASE:.0f} pan base stops {min(GLASS_X, GLASS_Y) / 2 - PAN_BASE / 2:.0f} short of the glass edge")
room = AX - PAN_MAX / 2 - BOX["panel"][1][1]
check(room >= 3, f"a pan {PAN_MAX:.0f} wide stops {room:.0f} short of the panel")
check(AX + PAN_MAX / 2 <= IN[1] + WALL and AY - PAN_MAX / 2 >= IN[2] - WALL and AY + PAN_MAX / 2 <= IN[3] + WALL, "and stays over the box on the other three sides")
print(f"  -- glass top at {GLASS_Z + GLASS_T:.0f}; the deck round it ends {DECK_Z + DECK_T - GLASS_Z - GLASS_T:.2f} higher")
for w in (274.0, 280.0):
    check(w / 2 >= SEAT_IN + 8 and w / 2 <= SEAT_IN + 20 and AX - w / 2 >= BOX["panel"][1][1] + 1, f"the same seat takes a {w:.0f} glass")

SEAT = 20.0                                # width of the G10 strips
for n in ("left fan", "right fan", "heatsink", "panel"):
    b = BOX[n][1]
    f = gap(b, (AX - SEAT_IN - SEAT, AX + SEAT_IN + SEAT, AY - SEAT_IN - SEAT, AY + SEAT_IN + SEAT, strip_z, strip_z + STRIP))
    check(f >= 1, f"seat strips clear the {n} by {f:.1f}")

# ---------------------------------------------------------------- 6. leads
print("6. Coil leads (straight distance x 1.3, plus rises)")
BARE = 1.8 + NEED["tank"]
COIL_SENSOR = (60.1, -69.7)              # in the gap ring, where the coil sensor's bore in the former points
LEAD_HOLES = [C["lead_exits"][k]["xy"] for k in ("outer_lead_J2", "centre_lead_J5")]
drop_out, drop_mid = ((AX - y, AY - x) for x, y in LEAD_HOLES)       # turned a quarter: the holes face the rear
J2, J5 = PILLARS["J2"], PILLARS["J5"]
top = LINING[5] + POST_UP
check(POST_UP - PAD - BLOCK >= 4 and top + 5 <= PLATE - 3.2, f"posts end {top - SHIELD[5] - 1.6:.0f} above the G10 cover, {POST_UP - PAD - BLOCK:.1f} of flats above their block for the spanner; lug and screw take 5 more, {PLATE - 3.2 - top - 5:.1f} under the jet plate")
SLACK = 40.0                                                          # cut longer than the lift needs, so the top never hangs on the posts
LIFT = 100.0                                                          # the top can be raised this far to undo the two screws on the posts
runs = {"outer lead to J2's post, from the former": 1.3 * math.dist(J2, drop_out) + PLENUM + 10 + LIFT,
        "centre lead to J5's post, from the winding": 1.3 * math.dist(J5, drop_mid) + PLENUM + 10 + 80 + LIFT}
for k, v in runs.items():
    print(f"  -- {k}: cut to {math.ceil(v / 10) * 10 + SLACK:.0f} mm; the top rises {LIFT:.0f} with {SLACK:.0f} or more spare")
left = C["lead_exits"]["leave_when_winding"]
check(all(math.ceil(v / 10) * 10 + SLACK <= left[k] - 50 for v, k in zip(runs.values(), ("outer", "centre"))), f"coil/BUILD.md leaves {left['outer']} and {left['centre']} when winding: 50 or more to trim")
COVER = (SLOT[0] - 20, SHIELD[1] - 8, SLOT[2] - 20, SLOT[3] + 14)        # G10 sheet on the shield: over the opening and under both leads
COVER_CUT = (290.5, COVER[1], COVER[2], 91.0)                                             # its rear left corner is left off: the skirt stands there, and passing over the sheet's edge it had a slot for water
lapc = min(min(p[0] - COVER[0], p[1] - COVER[2], COVER[3] - p[1], math.hypot(max(COVER_CUT[0] - p[0], 0), max(p[1] - COVER_CUT[3], 0))) for p in (drop_out, drop_mid, J2, J5))
check(lapc >= BARE, f"where they pass over the metal a G10 sheet lies between: it reaches {lapc:.0f} past them, need {BARE:.1f}")
poly = [J2, drop_out, drop_mid, J5]
area = abs(sum(poly[i - 1][0] * p[1] - p[0] * poly[i - 1][1] for i, p in enumerate(poly))) / 2
print(f"  -- loop they enclose: {area / 100:.0f} cm2, very roughly {area / 1700:.1f} uH beside the coil's 85 uH")

# ---------------------------------------------------------------- 7. air
print("7. Air, two fans (air.py; estimates: fans taken as a straight line between the maker's two figures, then 70 %)")
CFM = AIRFLOW.CFM
ROOM = 35.0                                # a hot kitchen
BACK = 5.0                                 # some warm air comes round to the fans again


HD, SPOKE = 2.2, 20.0                       # jet holes, one drill for all; spokes over the ferrite bars are 19.2 wide
# Each section's own grid: hexagonal or square, step, where it starts in the coil's frame (of all steps of 0.5 the most holes for the inner one). Until 2026-12-29 one square grid of 12 with holes of 2.6 lay under both:
# 47 jets for the inner section, 65 for the outer, though each makes half the heat. The inner has room for fewer: the bars stand closest there.
GRIDS = {"inner": (True, 9.5, (0.0, 7.0), 30.0, 81.5), "outer": (True, 15.0, (4.5, 8.0), 94.5, 117.5)}
BANDS = {"inner": (32.0, 81.5), "outer": (94.5, WIND_R)}               # copper, for the area that jets can reach
LEAD_WAY = (-95.0, 3.4, 20.0, 88.0, 1.8)   # the centre lead under the inner section (../coil/cad.py: LEAD, HOLD; ../coil/check.py holds it against the real one): its ray, beside it, from and to, half its sleeve
LEAD_HOLD = (56.5, 62.5, -0.6, 12.0)       # the block that holds it: along the ray, beside it


def blocked(x, y, more=0.0):
    """Is a point (coil's frame), or a hole that reaches `more` round it, under a bar's spoke, the centre lead or its block?"""
    r, a = math.hypot(x, y), (math.degrees(math.atan2(y, x)) + 113) % 36            # bars at -113 + 36 k degrees
    ray = math.radians(LEAD_WAY[0]); u, v = x * math.cos(ray) + y * math.sin(ray), y * math.cos(ray) - x * math.sin(ray)
    return (r * math.sin(math.radians(min(a, 36 - a))) <= (SPOKE - 0.8) / 2 + more or LEAD_WAY[2] < u < LEAD_WAY[3] and abs(v - LEAD_WAY[1]) < LEAD_WAY[4] + more
            or LEAD_HOLD[0] - more < u < LEAD_HOLD[1] + more and LEAD_HOLD[2] - more < v < LEAD_HOLD[3])


on_post = lambda x, y, more=0.0: min(math.dist((AX - y, AY - x), q) for q in PILLARS.values()) < FENCE[0] + more      # none over a live post's fence: water that drips from it must not land on the post
holes, dropped, SECTIONS = [], 0, {}
for name, (hexa, step, off, r0, r1) in GRIDS.items():
    n, had = int(130 / step) + 3, len(holes)
    for i in range(-n, n + 1):
        for j in range(-n, n + 1):
            x, y = (i + (0.5 * (j % 2) if hexa else 0)) * step + off[0], j * step * (math.sqrt(3) / 2 if hexa else 1) + off[1]
            if r0 < math.hypot(x, y) < r1 and not blocked(x, y, HD / 2 + 0.6) and min(math.dist((x, y), p) for p in [*LEAD_HOLES, COIL_SENSOR]) > 6 + 4 * (min(math.dist((x, y), p) for p in LEAD_HOLES) < 10):
                dropped += on_post(x, y, HD / 2)
                if not on_post(x, y, HD / 2):
                    holes.append((x, y))
    b0, b1 = BANDS[name]; near = range(-240, 241)
    reach = sum(b0 < math.hypot(i / 2, j / 2) < b1 and not blocked(i / 2, j / 2) and not on_post(i / 2, j / 2) and min(math.dist((i / 2, j / 2), p) for p in LEAD_HOLES) >= 6 for i in near for j in near) / 4
    SECTIONS[name] = (len(holes) - had, reach, F[name + "_heat"])      # jets, winding open to them in mm2, share of the coil's heat (stack_field.py; the two shares are each the worst of its cases)
a_jet = len(holes) * math.pi / 4 * HD ** 2 * 1e-6
a_open = sum(v[1] for v in SECTIONS.values()) * 1e-6
WAS = dict(HD=2.6, a_jet=112 * math.pi / 4 * 2.6e-3 ** 2, SECTIONS={k: (m, *SECTIONS[k][1:]) for k, m in (("inner", 47), ("outer", 65))})      # as it was until 2026-12-29
a_out = 0.65e-6 * (OUTLET - SILL) * sum(max(b[1] - b[0], b[3] - b[2]) for n, b in GRILLES.items() if "coil out" in n)                                          # slots in the rear and left walls, 65 % open
MOUTH = (24, 160, 74.2, 72.8, 79.5)                                    # the opening in the skirt's front: y from, to; its sill at the left end and at the right; its top. The sill is higher on the left, where water stands deeper when the box leans that way (spill.py)
MULLIONS, MULLION = (69.0, 115.0), 1.6                                 # two thin posts in it carry the skirt's top edge
SLICE_Z = 64.9                                                         # the coil duct's floor at the fan; it climbs from there to the mouth
fan_z, fan_r = (BOX["right fan"][1][4] + BOX["right fan"][1][5]) / 2, 38.5
cap = lambda z: fan_r ** 2 * math.acos((z - fan_z) / fan_r) - (z - fan_z) * math.sqrt(fan_r ** 2 - (z - fan_z) ** 2)      # of the fan's outlet, above z
a_slice = (cap(SLICE_Z) - cap(MOUTH[4])) * 1e-6 + (SCOOP[1] - SCOOP[0]) * (SCOOP[3] - SCOOP[2]) * 1e-6 / math.sqrt(1.5)       # air.py counts one velocity head for the first; the scoop loses 1.5
SHORT = lambda less=0.0: (MOUTH[1] - MOUTH[0] - 2 * MULLION - less) * (MOUTH[4] - (MOUTH[2] + MOUTH[3]) / 2 - less) * 1e-6      # the mouth, its width and height less by so much
a_skirt = SHORT()
NOZZLE, N_DRAINS = 6.0, 3                                              # the shield's drains leak the coil's air through these; dims.py places them
drain = lambda more=0.0: N_DRAINS * math.pi / 4 * (NOZZLE + more) ** 2 * 1e-6
COIL_W = C["electrical"]["winding_heat_max_W"]                         # the worst coil that is accepted, hot, at the 29.4 A trip (../coil/check.py): 5 % over the 28 A limit
AREA = lambda n: 0.65 * max(GRILLES[n][1] - GRILLES[n][0], GRILLES[n][3] - GRILLES[n][2]) * (GRILLES[n][5] - GRILLES[n][4]) * 1e-6      # 65 % open; the printed louvres must reach it
A_OUT = AREA("rear grille (board out)") + AREA("left grille (board out)")
g_ = GRILLES["front grille (right fan in)"]
A_IN = 0.95 * VANES["n"] * VANES["way"] * (g_[5] - VANES["dam"][0] - VANES["ties"][1] / math.cos(math.radians(20)) * int((g_[5] - g_[4]) / VANES["ties"][0])) * 1e-6      # between the vanes, above the dam, less the ties and 5 % for the print; the vanes end 6.1 before the right fan's face, the wall's outside is 12.7 before it
AIR = dict(HD=HD, SECTIONS=SECTIONS, a_jet=a_jet, a_out=a_out, a_skirt=a_skirt, a_slice=a_slice, a_drain=drain(), PLENUM=PLENUM, GLASS_Z=GLASS_Z, MICA=MICA, RIM_TOP=RIM_TOP, COIL_W=COIL_W, A_IN=A_IN, A_OUT=A_OUT)
BOARD_W = 45.0                                                         # heat into the board's air; the board's model has 25 in its copper, 12 in parts on it and 8 in parts that stand off it at 28 A and 15 A (board.txt)
LIMIT = C["electrical"]["winding_limit_C"]


def right(speed, share=0.7, openings=1.0, jets=1.0, rest=1.0, pan=100.0, **other):
    """Coil temperature, air at the board, h of the rest, the lane and the board's top, the pressure, and the flows. other: areas in place of AIR's."""
    g = {**AIR, **other}
    p, q = AIRFLOW.right_fan(g, speed, share, openings)
    board = AIRFLOW.board(q)
    warm = ROOM + BACK + BOARD_W / (AIRFLOW.RHO * AIRFLOW.CP * board) / 2
    return AIRFLOW.winding(q["coil"], COIL_W, jets, ROOM + BACK, g, rest, pan)[0], warm, AIRFLOW.board_h(q), p, q


rf = BOX["right fan"][1]
check(rf[1] + 1 <= LINING[0] and rf[4] < LINING[4] - 40 and rf[5] - SHIELD[5] >= 15, f"the right fan stands before the lining's edge, {LINING[4] - rf[4]:.0f} of it under the lining and {rf[5] - SHIELD[5]:.0f} above the shield")
S0 = AIRFLOW.SPEED
t, warm, (rest, fast, top_h), p, q = right(S0)
Q_COIL = q["coil"]
hot = right(1.0, jets=0.6)[0]
print(f"  -- right fan at {S0 * 100:.0f} %: {p:.0f} Pa behind it; " + ", ".join(f"{k} {v / CFM:.0f}" for k, v in q.items()) + " CFM")
both = AIRFLOW.jet_h(Q_COIL, AIR)
check(all(0.65 < a / b < 1.7 for a, b in both.values()), "the jets' h by two published formulas, W/m2K: " + ", ".join(f"{k} {a:.0f} and {b:.0f}" for k, (a, b) in both.items()) + "; the lower is taken. Both are meant for jets more than twice as fast. A factor 2 lost in either, as until 2026-12-29, would show here")
check(t <= LIMIT - 20, f"coil at the 29.4 A trip, the worst one accepted, {COIL_W:.0f} W: hotter section {t:.0f} C, limit {LIMIT}; pan at 100 C")
check(hot <= LIMIT, f"the same with jets 40 % weaker: {hot:.0f} C")
PRINT = 0.3                                                             # powder printing, each edge
worst = max(right(1.0, jets=0.6, a_skirt=SHORT(2 * PRINT), a_drain=drain(PRINT), HD=HD + d, a_jet=a_jet * ((HD + d) / HD) ** 2)[0] for d in (-0.1, 0.0, 0.1))
BARE_R = FENCE[0] + HD / 2                                             # no jet over a post's fence: along its turns the winding carries that patch's heat to both sides
WOUND = math.pi * (81.5 ** 2 - 32 ** 2 + WIND_R ** 2 - 94.5 ** 2) * 1e-6                 # the two sections' area
patch = COIL_W / WOUND * (2 * BARE_R * 1e-3) ** 2 / 8 / (0.4 * 400 * (WIND_TOP - PLATE - Z["winding"][0]) * 1e-3)
print(f"  -- {len(holes)} jets, {SECTIONS['inner'][0]} under the inner section and {SECTIONS['outer'][0]} under the outer; {dropped} places over the two posts are left empty; the winding over the middle of such a patch, {2 * BARE_R:.0f} across, runs about {patch:.0f} C above its mean (copper 40 % of its height, along the turns only)")
check(worst + patch <= LIMIT - 1, f"and that patch on top of the worst case below: {worst + patch:.0f} C, 1 to spare wanted")
check(worst <= LIMIT - 3, f"and with the air's opening over the shield {2 * PRINT:.1f} lower and narrower than drawn too, the drains' nozzles {PRINT} wider and the jet holes 0.1 off: {worst:.0f} C, 3 to spare wanted")
def worst_of(**g):
    """The hotter section with jets 40 % weaker, only half the cooling that the turns' sides and top are worked out to give, the opening, the drains and the holes off by their tolerances, and a bare patch over a post."""
    g = {**AIR, **g}
    return patch + max(right(1.0, jets=0.6, rest=0.5, **{**g, "a_skirt": SHORT(2 * PRINT), "a_drain": drain(PRINT), "HD": g["HD"] + d, "a_jet": g["a_jet"] * ((g["HD"] + d) / g["HD"]) ** 2})[0] for d in (-0.1, 0.0, 0.1))


far_all, was = worst_of(), worst_of(**WAS)
print(f"  -- NOT COVERED BY THE AIR: all of that at once and the winding's sides and top half as good as worked out, {far_all:.0f} C. Only the coil sensor's stop covers it, and that sensor sits between the sections and reads less than the inner turns: bringup.py sets the stop by the difference measured on the real coil")
check(was > far_all + 5, f"that sum finds the plate as it was until 2026-12-29, 112 holes of 2.6 on one grid, 47 of them under the inner section, worse: {was:.0f} C")
part_, calm_ = AIRFLOW.coil_heat(Q_COIL, COIL_W, 1.0, ROOM + BACK, AIR), AIRFLOW.coil_heat(Q_COIL, COIL_W * (1.266 * 96 + 16) / (1.266 * 105 + 16) * (28 / 29.4) ** 2, 1.0, ROOM + BACK, AIR)
print(f"  -- inner and outer section: {part_['inner']:.0f} and {part_['outer']:.0f} C; the coil as expected, 96 mohm at 28 A: {calm_['inner']:.0f} and {calm_['outer']:.0f}")
far_pan = AIRFLOW.coil_heat(Q_COIL, COIL_W, 1.0, ROOM + BACK, AIR, pan=250.0)
print(f"  -- NOT COVERED, for the later range over 100 C: at full current under a pan at 250 C the inner section would reach {far_pan['inner']:.0f} C and the air behind the coil {far_pan['air']:.0f}, where the thermostat opens at {OPENS['coil air thermostat'] - 5:.0f} or more (OPEN.md H24)")
sharp = min(d for d in (k / 10 for k in range(1, 60)) if right(1.0, jets=0.6, a_skirt=SHORT(d))[0] > LIMIT) if right(1.0, jets=0.6, a_skirt=SHORT(5.9))[0] > LIMIT else 6.0
print(f"  -- with the jets that weak the opening may be {sharp:.1f} lower and narrower before the coil passes {LIMIT}; air lost through the three drains: {q['drains'] / CFM:.1f} CFM")
def held(loss):
    """What each limit has to spare if the vanes lose that many heads. K1 is board.py's, there with 1, 2, 3, 4 and 5 heads."""
    keep, AIRFLOW.VANE_LOSS = AIRFLOW.VANE_LOSS, loss
    r = right(1.0); far_ = max(right(1.0, jets=0.6, a_skirt=SHORT(2 * PRINT), a_drain=drain(PRINT), HD=HD + d, a_jet=a_jet * ((HD + d) / HD) ** 2)[0] for d in (-0.1, 0.0, 0.1))
    AIRFLOW.VANE_LOSS = keep
    return {"coil": LIMIT - far_ - patch, "K1 at 10 mohm": 105 - k10(loss), "p": r[3], "q": sum(r[4].values())}


K10 = [(float(a), float(b)) for a, b in re.findall(r"^loss (\d+): K1 ([\d.]+)", open(os.path.join(HERE, "board.txt")).read(), re.M)]


def k10(loss):
    if not K10: return 999.0                                    # an old board.txt: run board.py
    (a, u), (b, v) = next(((p_, q_) for p_, q_ in zip(K10, K10[1:]) if p_[0] <= loss <= q_[0]))
    return u + (v - u) * (loss - a) / (b - a)


ends = {n: next((k / 10 for k in range(10, 51) if held(k / 10)[n] < 0), 5.1) for n in ("coil", "K1 at 10 mohm")}
at3 = held(3.0); PASS_PA = math.ceil(at3["p"])
end = {k: f"at {v:.1f}" if v < 5.05 else "over 5" for k, v in ends.items()}
check(ends["coil"] > 3, f"the vanes' loss is taken as {AIRFLOW.VANE_LOSS} heads; 1.5 to 3 expected. The coil's limit is passed {end['coil']}, with the jets 40 % weaker, every tolerance and the bare patch; not by 3 wanted")
met(ends["K1 at 10 mohm"] > 3, "H37", f"and the limit round K1 with its contact at 10 mohm {'already at' if ends['K1 at 10 mohm'] <= 1.05 else ''} {end['K1 at 10 mohm'].replace('at ', '')} heads; not by 3 wanted")
print(f"  -- sample of the vanes before the wall is ordered: with the fan full and a sharp-edged hole that takes the box's place, {1e3 * math.sqrt(4 * at3['q'] / 0.61 / math.sqrt(2 * at3['p'] / AIRFLOW.RHO) / math.pi):.0f} mm across, {PASS_PA} Pa = {PASS_PA / 9.81:.1f} mm of water or more behind the fan is as good as 3 heads; {p:.0f} Pa expected")
gap_pa = AIRFLOW.under(q["under"])[3]
hold = AIRFLOW.lane_leak(p, gap_pa)
check(hold[2] >= AIRFLOW.LANE_HOLD, f"the lane's two slits lose {(hold[0] - hold[1]) / CFM:.1f} of its {hold[0] / CFM:.1f} CFM on the way; its rear half keeps {100 * hold[2]:.0f} % of the mouth's h, {100 * AIRFLOW.LANE_HOLD:.0f} taken")
solved = float(re.search(r"^gap = ([\d.]+)", open(os.path.join(HERE, "board.txt")).read(), re.M)[1])
check(abs(solved - gap_pa) <= 2, f"that gap's pressure by the solved flow, out by the left grille and past the rear dam only: {solved:.0f} Pa, {gap_pa:.0f} taken")
check(gap_pa <= 0.2 * p, f"the gap under the board stands at {gap_pa:.0f} of the {p:.0f} Pa, so the lane can empty into it")
print(f"  -- power board: air {warm:.0f} C, {rest:.0f} W/m2K over all of it, {fast:.0f} in the lane under the transistors' copper. Its copper is judged below, by board.py")
shut = right(S0, 0.7, 0.45 / 0.65)
check(AIRFLOW.board(q) / A_OUT <= 5, f"air leaves the board's grilles at {AIRFLOW.board(q) / A_OUT:.1f} m/s, own rule 5")
print(f"  -- {len(holes)} jet holes of {HD:.1f} mm; without the plate, about 0.4 m/s under the coil gives h near 6 W/m2K. The jet plate is not optional")
print("  -- either fan stopped: heating ends, each has its own speed input. No case with one fan is claimed")
print(f"  -- noise: {AIRFLOW.FAN['dba']:.0f} dBA each at full speed by the maker; two at {S0 * 100:.0f} % about {AIRFLOW.noise(S0):.0f}, at 50 % {AIRFLOW.noise(0.5):.0f}, at 35 % {AIRFLOW.noise(0.35):.0f} (usual rule, 50 log of speed; free air, not in a box)")

# Heatsink: worked out in sink.py, with spreading in its base
BT = {k: float(v) for k, v in re.findall(r"^(\w+) = ([\d.]+)", open(os.path.join(HERE, "board.txt")).read(), re.M)}
HOT = {"15 and 28 A": BT["peak"], "16.5 and 29.4 A": BT["stress"], "grilles 45 % open": BT["shut"], "40 C kitchen": BT["hot"], "the same, fans at 90 %": BT["slow"], "the same, fans at 80 %, as slow as the firmware accepts, 28 A": BT["uncut"], "and 12 to 24 A": BT["part"]}
met(BT["peak"] <= 95 and max(HOT.values()) <= 105, "H37", "s59's own copper in this air, parts and leads counted (board.py), 95 C wanted at 15 and 28 A and 105 at most in the others: " + ", ".join(f"{v:.0f} at {k}" for k, v in HOT.items()) + ". With the printed air guide giving half of what is worked out: " + f"{BT['half']:.0f}, and {BT['half_far']:.0f} in a 40 C kitchen with fans at 80 %; without it {BT['none']:.0f} and {BT['none_far']:.0f}")
met(max(BT["half"] - 10, BT["half_far"], BT["half_stress"], BT["half_strip"]) <= 105, "H37", f"the same limits with that guide giving half its gain")
met(BT["k10_k1"] <= 105, "H37", f"round relay K1 with its contact at 10 mohm: {BT['k10_k1']:.1f} C, 105 at most")
check(BT["idle"] <= 105, f"the board at rest with slow fans: {BT['idle']:.0f} C")
met(max(BT["cut"], BT["cut_law"]) <= 104, "H35", f"a slow fan in a 40 C kitchen, with the coil held at 26.5 A: {BT['cut']:.0f} C with the fans at 80 %, {BT['cut_law']:.0f} if the wall current falls too and they are told less; 104 wanted")
met(BT["strip_k1"] <= 105, "H37", f"if only half the solved air reaches relay K1: {BT['strip_k1']:.1f} C round it, 105 at most; the laminate stands 130. The first runs measure it")
K = {k: float(v) for k, v in re.findall(r"^(\w+) = ([\d.]+)", open(os.path.join(HERE, "sink.txt")).read(), re.M)}
RTH = 0.44                                                            # ../one-board/cooling.txt: devices' face at 80 C, transistors 122 C, 40 C air, 90 W
check(K["rth"] <= 0.9 * RTH, f"heatsink, left fan at {S0 * 100:.0f} %, with a 6 mm plate: {K['cfm']:.0f} CFM, {K['rth']:.2f} C/W under the hottest device; {RTH} keeps the transistors under 125 C at 28 A. 10 % to spare wanted")
check(K["rth_closed"] <= RTH, f"the same with its grille 45 % open: {K['rth_closed']:.2f}")
print(f"  -- the heatsink's sensor reads {K['ntc_below']:.0f} C below the hottest device's face, so the 77 C stop acts at about {77 + K['ntc_below']:.0f}, transistors 125 C (../one-board/cooling.txt)")
check(K["rth_weak"] <= RTH, f"the same with a tenth less air than worked out: {K['rth_weak']:.2f}")
FANS_A = {"J10: left fan": AIRFLOW.FAN["amps"], "J15: right fan": AIRFLOW.FAN["amps"]}
for k, v in FANS_A.items():
    check(v <= 2.0, f"{k}: {v:.2f} A, own limit 2.0 for one connector contact and a 3 A supply")
print(f"  -- fan power: {12 * sum(FANS_A.values()):.0f} W at 12 V")


# ---------------------------------------------------------------- tray supports and what cut.py draws from
print("7b. The tray's supports")
pb = pcbnew.LoadBoard(BOARD)
for n, q in STACK.items():
    f = pb.FindFootprintByReference(n).GetPosition()
    near = min((math.hypot(max(b.GetLeft() / 1e6 - q[0], 0, q[0] - b.GetRight() / 1e6), max(b.GetTop() / 1e6 - q[1], 0, q[1] - b.GetBottom() / 1e6)), o.GetReference())
               for o in pb.GetFootprints() if o.GetReference() != n for b in [o.GetBoundingBox(False)])
    check(math.dist(q, (f.x / 1e6, f.y / 1e6)) < 0.05 and near[0] >= 4.0, f"{n}'s stack stands on the board's hole, {near[0]:.1f} from {near[1]}; a 6 mm nylon hexagon needs 4")
for n, (x, y) in POSTS.items():
    q = (x - 4.7, x + 4.7, y - 4.7, y + 4.7, 0, LINING[4])
    near = min((gap(q, b), m) for m, (_, b) in BOX.items())
    check(near[0] >= 1.5, f"{n}: {near[0]:.1f} from the {near[1]}")
hb = BOX["heatsink"][1]
least = min(math.hypot(*[max(b[0] - x, 0, x - b[1]), max(b[2] - y, 0, y - b[3])][:2]) - 10 for n, (c, b) in BOX.items() if c in NEED for x, y in SINK_FEET)
check(all(hb[0] + 10 <= x <= hb[1] - 10 and hb[2] + 8 <= y <= hb[3] - 2 - 6 - 5.6 - 6 for x, y in SINK_FEET) and least >= NEED["mains"], f"heatsink's four screws meet its lowest fin; their washers, earthed, are {least:.0f} from the live boards, need {NEED['mains']:.0f}")
check(7.9 - 2.0 >= 3.2 + 0.8 + 1, "an M4 nut and washer fit between the lowest two fins (5.9)")
inside = lambda q, b, m: b[0] + m <= q[0] <= b[1] - m and b[2] + m <= q[1] <= b[3] - m
cut = lambda q, b, m: gap((q[0], q[0], q[1], q[1], 0, 0), (*b[:4], 0, 0)) < m
SUP = {**STACK, **POSTS}
check(all(inside(q, LINING, 4.5) and not any(cut(q, c, 4.5) for c in (NOTCH, LNOTCH, SCOOP)) for q in SUP.values()), "all their holes lie 4.5 or more inside the lining")
ONMETAL = {n: q for n, q in SUP.items() if inside(q, SHIELD, 5) and not any(cut(q, c, 5) for c in (SNOTCH, INOTCH, SLOT))}
rest = [n for n, q in SUP.items() if n not in ONMETAL and inside(q, SHIELD, -5) and not any(inside(q, c, 5) for c in (SNOTCH, INOTCH, SLOT))]
check(len(ONMETAL) >= 6 and not rest, f"{len(ONMETAL)} hold the metal too: {', '.join(ONMETAL)}; none meets its edge" + (" but " + ", ".join(rest) if rest else ""))
far = max(min(math.dist((x, y), q) for q in SUP.values()) for x in range(LINING[0], LINING[1], 5) for y in range(LINING[2], LINING[3], 5)
          if not inside((x, y), NOTCH, 0) and not inside((x, y), LNOTCH, 0) and y < 284)
check(far <= 115, f"no point of the tray is more than {far:.0f} from a support, but for the right edge, which a ledge on the wall carries")
near = min((math.sqrt(max(b.GetLeft() / 1e6 - STUD[0] - 4, 0, STUD[0] - 4 - b.GetRight() / 1e6) ** 2 + max(b.GetTop() / 1e6 - STUD[1] - 4, 0, STUD[1] - 4 - b.GetBottom() / 1e6) ** 2), o.GetReference())
           for o in pb.GetFootprints() for b in [o.GetBoundingBox(False)] if len(list(o.Pads())))
check(near[0] >= NEED["mains"], f"earth stud's head under the lining: {near[0]:.1f} beside the nearest part ({near[1]}), need {NEED['mains']:.0f}")
check(math.dist(STUD, (AX, AY)) >= 158, f"earth stud {math.dist(STUD, (AX, AY)):.0f} from the coil's axis, own rule 158")

# ---------------------------------------------------------------- 8. cutoffs in the 24 V supply's mains feed (J3, J18, J19)
print("8. Thermostats and cutoff (they stop the board's 24 V if the firmware does not stop first)")
SRC = open(os.path.join(HERE, "sink.py")).read()
at = [tuple(float(v) for v in t.split(",")) for t in re.search(r"THERMOSTAT, CUTOFF = \((.*?)\), \((.*?)\)", SRC).groups()]
ht, ca = THERMO["heatsink thermostat"], THERMO["coil air thermostat"]
check(at == [(*ht[:2], *ht[4:]), (*CUTOFF[:2], *CUTOFF[4:])], "sink.py read the temperatures at these places")
hs = BOX["heatsink"][1]
BAR_TOP, FET_TOP = 11.6 + 32.0, 11.6 + 26.0                            # board top, plus bench-sink-r1's strip top (its bar ends at 31.4) and the tallest TO-247 on its lead shoulders
for n, b in (("heatsink thermostat", ht), ("one-shot cutoff", CUTOFF)):
    check(hs[0] <= b[0] and b[1] <= hs[1] and hs[4] <= b[4] and b[5] + 5 <= LINING[4], f"{n} lies on the heatsink and {LINING[4] - b[5]:.0f} under the lining")
    check(b[4] - BAR_TOP >= 2.5, f"{n} {b[4] - BAR_TOP:.1f} above the clamp bar and the insulating strip")
    check(b[4] - FET_TOP >= NEED["mains"], f"{n} {b[4] - FET_TOP:.0f} above the transistors' cases, need {NEED['mains']:.0f}")
d = math.hypot(max(ca[0] - AX, 0), max(AY - ca[3], 0)) - WIND_R
check(d >= NEED["tank"], f"coil air thermostat to the winding: {d:.1f}, need {NEED['tank']:.1f}")
check(ca[5] <= strip_z - 1 and ca[1] <= AX + SEAT_IN and ca[2] >= AY - SEAT_IN and JET[0] < ca[0] and ca[1] < JET[1], f"and it fits on the jet plate inside the seat, {strip_z - ca[5]:.1f} under the strips' level")
g = min(gap(ca, o) for o in GRILLES.values())
check(g >= 20, f"and {g:.0f} behind the nearest grille, need 20")
lo, hi = OPENS["heatsink thermostat"] - 5, OPENS["heatsink thermostat"] + 5
check(K["cut_use"] + 5 <= lo, f"heatsink thermostat: {K['cut_use']:.0f} C there at worst in use, opens at {lo:.0f} to {hi:.0f}")
tj = lambda face: 122 + 1.2 * (face - 80)                             # ../one-board/cooling.txt: 122 C at 80, 128 at 85
check(tj(hi + K["cut_below"]) <= 150, f"when it opens the hottest transistor is at {tj(lo + K['cut_below']):.0f} to {tj(hi + K['cut_below']):.0f} C; its rating is 150")
check(K["cut_use"] <= 86, f"one-shot cutoff: {K['cut_use']:.0f} C in use, may stand 86; opens at 105 to 110, which is a fire stop and too late for the transistors")
lo, hi = OPENS["coil air thermostat"] - 5, OPENS["coil air thermostat"] + 5
air, trip_ = (ROOM + BACK + AIRFLOW.winding(Q_COIL, w, 1.0, ROOM + BACK, AIR)[1] for w in (COIL_W * (28 / 29.4) ** 2, COIL_W))
check(air + 10 <= lo, f"coil air thermostat: {air:.0f} C there at 28 A with the worst coil accepted, {trip_:.0f} at the 29.4 A trip, pan at 100 C; opens at {lo:.0f} to {hi:.0f}")
print(f"  -- at 28 A in a {ROOM:.0f} C room it opens once the coil's air falls to {(air - ROOM - 5) / (hi - ROOM - 5) * 100:.0f} to {(air - ROOM - 5) / (lo - ROOM - 5) * 100:.0f} % of its flow. With no flow at all it is slow: the coil's own sensor is the first guard")

rt = THERMO["relay thermostat"]
solid = lambda f: [g.GetBoundingBox() for g in [*f.Pads(), *(q for q in f.GraphicalItems() if q.GetLayer() == pcbnew.F_Fab and q.GetClass() == "PCB_SHAPE")]]
near = min((max(min(b.GetLeft() for b in q) / 1e6 - rt[1], rt[0] - max(b.GetRight() for b in q) / 1e6, min(b.GetTop() for b in q) / 1e6 - rt[3], rt[2] - max(b.GetBottom() for b in q) / 1e6), n) for n in ("F3", "F4", "K1", "PS2", "R147", "R153") for q in [solid(pb.FindFootprintByReference(n))])
check(near[0] >= 0.3, f"relay thermostat lies free between F3, F4, K1 and PS2: {near[0]:.1f} beside {near[1]}")
lsw = [q for q in pb.Zones() if q.GetNetname() == "l_sw" and q.IsOnLayer(pcbnew.F_Cu)]
under = sum(any(q.HitTestFilledArea(pcbnew.F_Cu, pcbnew.VECTOR2I(int((rt[0] + .25 + .5 * i) * 1e6), int((rt[2] + .25 + .5 * j) * 1e6))) for q in lsw) for i in range(35) for j in range(18)) / 4
check(BT["thermostat"] <= OPENS["relay thermostat"] - 5 and BT["late"] <= 130 - 10, f"relay thermostat opens at {OPENS['relay thermostat'] - 5:.0f} to {OPENS['relay thermostat'] + 5:.0f}: the copper under it is at {BT['thermostat']:.0f} in use, and the hottest copper round K1 at {BT['late']:.0f} when it opens at the latest, wanted 10 under the laminate's 130")
check(under >= 80, f"and {under:.0f} mm2 of its face is on l_sw, the copper of the relay's hotter pin")
r153 = [q.GetPosition() for q in pb.FindFootprintByReference("R153").Pads()]; mx, my = sum(q.x for q in r153) / 2e6, sum(q.y for q in r153) / 2e6
hot = (mx - 8.5, mx + 8.5, my - 3.75, my + 3.75)                      # Vishay AC05: 17 long, 7.5 thick; 160 to 195 C on its face by its curve
away = lambda b: math.hypot(max(b[0] - hot[1], hot[0] - b[1], 0), max(b[2] - hot[3], hot[2] - b[3], 0))
def outline(n): q = solid(pb.FindFootprintByReference(n)); return min(b.GetLeft() for b in q) / 1e6, max(b.GetRight() for b in q) / 1e6, min(b.GetTop() for b in q) / 1e6, max(b.GetBottom() for b in q) / 1e6
cold = {"the K1 thermostat's housing": (rt[0] + 6, *rt[1:4]),                # its first 6 mm are the bare metal tab
         **{"H2's nylon": (STACK["H2"][0] - 3.2, STACK["H2"][0] + 3.2, STACK["H2"][1] - 3.2, STACK["H2"][1] + 3.2)}, **{n: outline(n) for n in ("J3", "J18", "J19", "PS2", "K1", "C3", "C4", "F4")}}
close = min((away(b), n) for n, b in cold.items())
check(close[0] >= 10, f"R153, always hot, stands {close[0]:.1f} from the nearest plastic, {close[1]}, need 10; no wire may come nearer either. Ceramic F3 at {away(outline('F3')):.0f} and R147 at {away(outline('R147')):.0f} may be")
LOOP_R = int(re.fullmatch(r"AC050*(\d{3})9JAC00", pb.FindFootprintByReference("R153").GetValue())[1]) / 10  # R153 on the board, Vishay AC05, wirewound, 5 %: the same hot or cold
check(LOOP_R == 82, "R153 is 82 ohm")
RATED = 1.8 * math.sqrt(2)                                            # Cantherm F20-E06, normally closed, 120 V: 3.0 A resistive, 1.8 A inductive. Its 6.3 A is a SHORT-CIRCUIT figure, not a switching one
surge = 140 * math.sqrt(2) / (LOOP_R * 0.95)                          # nothing counted for the supply's own limiter
check(surge <= RATED, f"24 V supply's surge through the thermostats with the {LOOP_R:.0f} ohm resistor: {surge:.2f} A at most at 140 V, under the peak of their inductive rating, {RATED:.2f}; the 33 ohm used before gave {140 * math.sqrt(2) / 33 / 0.95:.1f}")


def behind(r, vac, watts, c=47e-6 * 0.8):
    """Lowest voltage on the supply's own capacitor, and the resistor's heat, with the supply drawing constant power."""
    v, dt, lo, heat, n = vac * math.sqrt(2), 2e-5, 1e9, 0.0, 0
    for k in range(15000):
        i = max(0.0, (vac * math.sqrt(2) * abs(math.sin(2 * math.pi * 60 * k * dt)) - 1.4 - v) / r)
        v += (i - watts / max(v, 30)) * dt / c
        if k > 10000:
            lo, heat, n = min(lo, v), heat + i * i * r, n + 1
    return lo, heat / n


(v_loop, w_loop), (v_ok, _) = behind(LOOP_R, 100, 12), behind(1.0, 85, 23.5)
check(v_loop >= v_ok and w_loop <= 3.3, f"at 100 V and 12 W the supply's capacitor stays above {v_loop:.0f} V; its own rating, 85 V and 20 W out, means {v_ok:.0f}. The resistor gives off {w_loop:.1f} W of its 5. 12 W and 47 uF are assumed: measure")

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
P = lambda b: (b[2], b[3], -b[1], -b[0])                              # plan as the cook sees it: rear at the top
LX, RX, TY, FY = BX[2], BX[3], -BX[1], -BX[0]
OX, Z0 = LX - 60, FY + 215
s = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{OX} {TY - 60} 580 {Z0 - TY + 130}" font-family="Helvetica,Arial,sans-serif" font-size="10">',
     '<defs><marker id="t" markerWidth="8" markerHeight="8" refX="4" refY="4"><path d="M1 7L7 1" stroke="#000"/></marker></defs>',
     f'<rect x="{OX}" y="{TY - 60}" width="580" height="{Z0 - TY + 130}" fill="#fff"/>',
     f'<text x="{OX + 5}" y="{TY - 42}" font-size="12">From above, glass and coil as outlines, mm. You stand at the bottom.</text>',
     f'<text x="{OX + 5}" y="{TY - 28}">Dark red: resonant. Pale red: mains. Blue: low voltage. Green: earthed. Yellow: thermal cutoffs. Boards lie under the coil.</text>',
     rect(P(BX), 'fill="#fbf6ea" stroke="#222" stroke-width="2"')]
LAB = {"power board": (4, 12), "board back": (3, 60), "heatsink": (8, 60), "right fan": (3, 34), "left fan": (3, 34), "controller": (4, 100)}
for n, (c, b) in sorted(BOX.items(), key=lambda q: q[1][1][5]):
    s.append(rect(P(b), FILL[c] + (' fill-opacity="0.55"' if n == "panel" else ""), n, at=LAB.get(n, (5, 15))))
s.append(rect(P(SHIELD), 'fill="none" stroke="#393" stroke-width="2" stroke-dasharray="10 4"'))
for q in (NOTCH, SNOTCH, INOTCH, LNOTCH):
    s.append(rect(P(q), 'fill="none" stroke="#393" stroke-width="0.5" stroke-dasharray="3 2"'))
s.append(rect(P(LINING), 'fill="none" stroke="#393" stroke-width="0.7"'))
s.append(rect(P(INLET), FILL["mains"], "inlet"))
s.append(rect(P(SLOT), 'fill="#fff" stroke="#393"', "opening"))
for n, q in PILLARS.items():
    s.append(f'<circle cx="{q[1]}" cy="{-q[0]}" r="{PILLAR_R}" fill="#c80"/><text x="{q[1] + 6}" y="{-q[0] + 3}" font-size="8">{n}</text>')
s.append(rect(P((AX - GLASS_Y / 2, AX + GLASS_Y / 2, AY - GLASS_X / 2, AY + GLASS_X / 2)), 'fill="none" stroke="#000" stroke-width="2.5"'))
s.append(f'<circle cx="{AY}" cy="{-AX}" r="{WIND_R}" fill="#f0a99a" fill-opacity="0.3" stroke="#922" stroke-width="2"/><circle cx="{AY}" cy="{-AX}" r="26" fill="none" stroke="#922"/>')
s.append(f'<text x="{AY - 40}" y="{-AX + 50}">coil {2 * WIND_R:.0f}</text><text x="{AY - 40}" y="{-AX + 62}">glass {GLASS_X:.0f} x {GLASS_Y:.0f}</text>')
for q in (drop_out, drop_mid):
    s.append(f'<circle cx="{q[1]}" cy="{-q[0]}" r="3" fill="#c00"/>')


for q in (*THERMO.values(), CUTOFF):
    s.append(rect(P(q), 'fill="#ffd400" stroke="#640"'))


def arrow(x0, y0, x1, y1, t, tx, ty):
    return (f'<line x1="{x0}" y1="{y0}" x2="{x1}" y2="{y1}" stroke="#08a" stroke-width="3"/><circle cx="{x1}" cy="{y1}" r="4" fill="#08a"/><text x="{tx}" y="{ty}" fill="#068">{t}</text>')


s += [arrow(-22, FY + 14, -22, FY - 8, "in", -14, FY + 12), arrow(112, FY + 14, 112, FY - 8, "in", 120, FY + 12), arrow(60, TY + 8, 60, TY - 14, "out: board", 68, TY - 8),
      arrow(190, TY + 8, 190, TY - 14, "out: coil", 198, TY - 8), arrow(LX + 8, -162, LX - 14, -162, "out", LX - 34, -166), arrow(LX + 8, -257, LX - 14, -257, "out", LX - 34, -261)]
s += [dim(LX, FY + 28, RX, FY + 28, f"{RX - LX:.0f}", 0, 13), dim(RX + 22, TY, RX + 22, FY, f"{FY - TY:.0f}", 16, 0)]


def side(b, style, label="", at=(3, 12)):                             # seen from the right: rear on the right
    return rect((b[0] + 60, b[1] + 60, Z0 - b[5], Z0 - b[4]), style, label, at=at)


DECK = DECK_Z + DECK_T
s.append(f'<text x="{OX + 5}" y="{Z0 - DECK - 60}" font-size="12">Cut through from front (left) to rear (right).</text>')
s.append(side((BX[0], BX[1], 0, 0, -BASE, 0), 'fill="#b9c77a" stroke="#460" stroke-width="0.5"'))
for x0 in (BX[0], BX[1] - 6):
    s.append(side((x0, x0 + 6, 0, 0, DECK, DECK + RAIL), 'fill="#222"'))
s.append(side((BX[0], BX[1], 0, 0, 0, DECK), SHELL))
for n in ("right fan", "power board", "panel"):
    s.append(side(BOX[n][1], FILL[BOX[n][0]], {"right fan": "fan"}.get(n, n), (2, 14)))
s.append(side((*SHIELD[:2], 0, 0, *SHIELD[4:]), 'fill="#393"'))
s.append(side((*JET[:2], 0, 0, PLATE - 3.2, PLATE), 'fill="#b9c77a" stroke="#460"'))
s.append(f'<text x="{AX}" y="{Z0 - 70}" fill="#068">air space {PLENUM:.0f}: the right fan blows in over the shield</text>')
s.append(side((AX - RIM_R, AX + RIM_R, 0, 0, PLATE, WIND_TOP), FILL["tank"]))
s.append(side((AX - GLASS_Y / 2, AX + GLASS_Y / 2, 0, 0, GLASS_Z, GLASS_Z + GLASS_T), 'fill="#234" stroke="#123"'))
s.append(side((AX - PAN_BASE / 2, AX + PAN_BASE / 2, 0, 0, GLASS_Z + GLASS_T, GLASS_Z + GLASS_T + 40), DASH, "pan", (110, 25)))
s.append(dim(BX[1] + 74, Z0 + BASE + FEET, BX[1] + 74, Z0 - DECK - RAIL, f"{TALL:.0f}", 16, 0))
s.append(f'<text x="{OX + 5}" y="{Z0 + 40}">Green line: earthed shield. Olive: jet plate under the coil. Heights are allowances, not measured.</text>')
s.append(f'<text x="{OX + 5}" y="{Z0 + 53}">Written by layout.py. The controller, heatsink and left fan stand beside the power board and are left out of this cut.</text></svg>')
open(os.path.join(HERE, "layout.svg"), "w").write("\n".join(s) + "\n")

turn = lambda x, y: (AX - y, AY - x)                                  # coil frame to this drawing's
t = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{JET[1] - JET[0]}mm" height="{JET[3] - JET[2]}mm" viewBox="{JET[0]} {JET[2]} {JET[1] - JET[0]} {JET[3] - JET[2]}" font-family="Helvetica,Arial,sans-serif" font-size="5">',
     rect(JET, 'fill="#fff" stroke="#000" stroke-width="0.3"')]
for a in C["ferrite_bars"]["angles"]:
    u = (math.cos(math.radians(a)), math.sin(math.radians(a)))
    t.append('<polygon points="' + " ".join("{:.2f},{:.2f}".format(*turn(q * u[0] - w * u[1], q * u[1] + w * u[0])) for q, w in ((29.5, -9.6), (119.5, -9.6), (119.5, 9.6), (29.5, 9.6))) + '" fill="none" stroke="#999" stroke-width="0.2"/>')
ring = lambda p, r, c: f'<circle cx="{p[0]:.2f}" cy="{p[1]:.2f}" r="{r}" fill="none" stroke="{c}" stroke-width="0.3"/>'
DIMS = open(os.path.join(HERE, "dims.py")).read()                     # the middle hole is dims.py's
EYE_R, r0, r1, wide, spin = (float(v) for v in re.search(r"^EYE_R, EYE_NOTCH, EYE_TURN = ([\d.]+), \(([\d.]+), ([\d.]+), ([\d.]+)\), ([-\d.]+)", DIMS, re.M).groups())
for k in range(3):
    u = math.radians(spin + 60 + 120 * k)
    at = [(AX + r * math.sin(u) + s * math.cos(u), AY + r * math.cos(u) - s * math.sin(u)) for r, s in ((r0, -wide / 2), (r1, -wide / 2), (r1, wide / 2), (r0, wide / 2))]
    t.append('<polyline points="' + " ".join(f"{x:.2f},{y:.2f}" for x, y in at) + '" fill="none" stroke="#357" stroke-width="0.3"/>')
t += [ring(turn(*p), HD / 2, "#000") for p in holes] + [ring(turn(*p), 6, "#c00") for p in LEAD_HOLES] + [ring((AX, AY), EYE_R, "#357"), ring(turn(*COIL_SENSOR), 2.5, "#357")]
t += [ring(turn(127 * math.cos(math.radians(a)), 127 * math.sin(math.radians(a))), 1.7, "#357") for a in (45, 135, 225, 315)]
t.append(f'<text x="{JET[0] + 5}" y="{JET[2] + 8}">Jet plate {JET[1] - JET[0]:.0f} x {JET[3] - JET[2]:.0f} x 3.2 G10, seen from above, front of the cooker at the left. Print at 100 %: check the outline. {len(holes)} holes of {HD:.1f}.</text>')
t.append(f'<text x="{JET[0] + 5}" y="{JET[3] - 10}">Red: 12 mm lead holes. Blue: 38.4 mm middle hole with three notches, 5 mm coil sensor hole, four 3.4 mm lug holes. Screw holes at the edge: cut/jet_plate.dxf.</text><text x="{JET[0] + 5}" y="{JET[3] - 4}">Seal lead and sensor holes with silicone. Grey: spokes; match them to the real former.</text></svg>')
open(os.path.join(HERE, "jet_plate.svg"), "w").write("\n".join(t) + "\n")
FRAME = dict(FILTER=FILTER, DECK_Z=DECK_Z, DECK_T=DECK_T, PLATE=PLATE, GLASS=(GLASS_X, GLASS_Y, GLASS_T, GLASS_Z), SEAT=(SEAT_IN, SEAT, strip_z, STRIP), RAIL=RAIL, INLET=INLET, GRILLES=GRILLES, BOX={n: b for n, (_, b) in BOX.items()}, POST_UP=POST_UP, PAD=PAD, BLOCK=BLOCK, FENCE=FENCE, EARTH=EARTH, EARTH_T=EARTH_T, EARTH_SCREW=EARTH_SCREW, COVER_CUT=COVER_CUT,
             AIR=AIR, AXIS=(AX, AY), IN=IN, WALL=WALL, BASE=BASE, RECESS=RECESS, SHIELD=SHIELD, LINING=LINING, SLOT=SLOT, NOTCH=NOTCH, SNOTCH=SNOTCH, INOTCH=INOTCH, LNOTCH=LNOTCH, HNOTCH=HNOTCH, SCOOP=SCOOP, SILL=SILL, OUTLET=OUTLET, SLICE_Z=SLICE_Z, FEET=FEET, NOZZLE=NOZZLE, N_DRAINS=N_DRAINS, MULLIONS=MULLIONS, MULLION=MULLION, CORNERS=CORNERS, PILLARS=PILLARS, PILLAR_R=PILLAR_R, HOLE_R=HOLE_R, MOUTH=MOUTH,
             COVER=COVER, JET=JET, VANES=VANES, STACK=STACK, POSTS=POSTS, ONMETAL=sorted(ONMETAL), STUD=STUD, SINK_FEET=SINK_FEET, QX=QX, THERMO=THERMO, CUTOFF=CUTOFF, HEATSINK=BOX["heatsink"][1],
             jet=dict(d=HD, holes=[turn(*q) for q in holes], leads=[turn(*q) for q in LEAD_HOLES], sensor=turn(*COIL_SENSOR), lugs=[turn(127 * math.cos(math.radians(a)), 127 * math.sin(math.radians(a))) for a in (45, 135, 225, 315)]),
             board_holes={f.GetReference(): (f.GetPosition().x / 1e6, f.GetPosition().y / 1e6) for f in pb.GetFootprints() if re.fullmatch(r"H\d+", f.GetReference())})



def live_metal():
    """The outermost millimetre squares of the power board with metal on the mains or in the bridge, either side, all nets but those of J4, J16 and the earth: (x, y, half a diagonal). For boxcheck.py. Only near the left, right and rear edges, where leads pass."""
    off = {q.GetNetname() for n in ("J4", "J16", "J6", "J17") for q in pb.FindFootprintByReference(n).Pads()} | {""}
    mm, cells = 1e6, set()
    for t in list(pb.GetTracks()) + [q for f in pb.GetFootprints() for q in f.Pads()] + [z for z in pb.Zones() if not z.GetIsRuleArea()]:
        if t.GetNetname() in off:
            continue
        for la in (pcbnew.F_Cu, pcbnew.B_Cu):
            if not t.IsOnLayer(la):
                continue
            q = pcbnew.SHAPE_POLY_SET()
            if isinstance(t, pcbnew.ZONE):
                q = t.GetFilledPolysList(la)
            else:
                t.TransformShapeToPolygon(q, la, 0, 5000, pcbnew.ERROR_OUTSIDE)
            b = q.BBox()
            for i in range(math.floor(b.GetLeft() / mm), math.ceil(b.GetRight() / mm)):
                for j in range(math.floor(b.GetTop() / mm), math.ceil(b.GetBottom() / mm)):
                    if (i, j) not in cells and (j < -15 or j > 165 or i > 270) and q.Collide(pcbnew.VECTOR2I(int((i + 0.5) * mm), int((j + 0.5) * mm)), int(0.5 * mm)):
                        cells.add((i, j))
    return [(i + 0.5, j + 0.5, 0.71) for i, j in sorted(cells) if not all((i + a, j + b) in cells for a in (-1, 0, 1) for b in (-1, 0, 1))]


if not BREAK:
    with open(os.path.join(HERE, "cut/live.json"), "w") as f:
        f.write("[" + ",\n".join(json.dumps(q) for q in live_metal()) + "]\n")
    json.dump(FRAME, open(os.path.join(HERE, "cut/frame.json"), "w"), indent=1, default=lambda v: round(v, 4))
    open(os.path.join(HERE, "cut/frame.json"), "a").write("\n")
said = open(os.path.join(HERE, "../OPEN.md")).read()
check(all(f"| {n} |" in said for n in OPEN_), "what is not met stands in OPEN.md: " + (", ".join(sorted(OPEN_)) or "nothing"))
print("RESULT: " + (("PASS" if not OPEN_ else f"PASS, but {sum(OPEN_.values())} limits NOT MET (OPEN.md " + ", ".join(sorted(OPEN_)) + ")") if not fails else f"{fails} FAIL"))
sys.exit(1 if fails else 0)
