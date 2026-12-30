"""Numbers shared by cut.py (flat parts) and box.py (printed parts, deck, assembly). Frame as in layout.py: x front to rear, y left to right, z 0 = top of the base, mm.
What layout.py decides comes from cut/frame.json; what only the mechanical parts need is here."""
import json, math, os
HERE = os.path.dirname(os.path.abspath(__file__))
F = json.load(open(os.path.join(HERE, "cut/frame.json")))
AX, AY = F["AXIS"]
X0, X1, Y0, Y1 = F["IN"][:4]                       # inside of the walls
W = F["WALL"]
OUT = (X0 - W, X1 + W, Y0 - W, Y1 + W)
DZ, DT = F["DECK_Z"], F["DECK_T"]
TOP = DZ + DT
GX, GY, GT, GZ = F["GLASS"]                        # 279.4 lies along y, 274.3 along x
PLATE = F["PLATE"]
SI, SW, SZ, ST = F["SEAT"]
JOINT = 1.5                                        # silicone round the glass
OPENING = (AX - GY / 2 - JOINT, AX + GY / 2 + JOINT, AY - GX / 2 - JOINT, AY + GX / 2 + JOINT)

# nylon M4 down through the deck into brass inserts in the walls
DECK_SCREWS = [(-73.5, -62.5), (-73.5, 16.5), (-73.5, 199), (-73.5, 284.5), (130, -62.5), (263, -62.5), (306.5, 1), (306.5, 284.5), (5, 284.5)]
# nylon M4 up through the base into brass inserts in the walls' feet
WALL_FEET = [(-73.5, -62.5), (-73.5, 19), (-73.5, 205), (-73.5, 284.5), (306.5, -62.5), (306.5, 77), (306.5, 201.4), (55, -62.5), (205, -62.5), (205, 285), (-40, 285)]
# M3 up through the base: (x, y, which part)
FLOOR = [(-24, 94, "duct"), (-24, 183, "duct"), (-24, 45, "duct"), (-5, 31, "lane"), (91, 31, "lane"), (-15.5, 40.5, "baffle"), (-15.5, 198.9, "baffle"), (56, -9, "dam"), (120, -8, "dam"), (165, -44, "dam"), (296, 118, "rear dam"), (296, 168, "rear dam"),
         (-18, 245, "cradle"), (75, 245, "cradle"), (170, 245, "cradle"), (215, 209, "cradle"), (280, 200, "cradle")]
TOP_CU = 11.6                                       # top of the power board's copper
GUIDE_FEET = [(1.6, 0), (19, 0), (110, 0), (3, 1), (53, 1), (112, 1)]        # x of the feet on which top_guide stands on the board, on the side of the pins (0) or of the film capacitors (1)
GUIDE_NOTCH = [(72.3, 77.3, 5, 9), (36.4, 41.4, 21, 25), (89.8, 109.8, 21, 25)]      # cut 2.0 high where W17, W25 and W20 lie under its walls: 0.9 to 1.0 free on every side
GUIDE_POCKET = [5.5, 23.5, 45.6, 63.6]                                  # x of C62, C63, C56 and C55, small capacitors, ordered empty since 2026-12-30; the pockets stay, no harm; 0.1 from its right wall: there the wall is 0.5 thick, not 0.8, and 0.4 from them
GUIDE_TONGUE = 122.0                                # x to which its lid alone goes on, over bar W1, which lies under the clamp bar's rear end
RAIL_Y = 25.4                                       # the lane rail under the board; the dam's face is at -2.0
# Drains, one printed pipe each, from flush with the shield to under the base: two at the front, in the 17 mm between the boards, and one at the right rear. Any one may be blocked (spill.py).
DRAINS = [(37, 197.5), (78, 197.5), (240, 266)]
PIPE = dict(bore=(24.0, 8.0), wall=1.3, flange=(36.0, 18.0), rim=1.2, edge=0.6, nozzle=F["NOZZLE"], end=-6.2, taper=12.0, notch=(3.0, 2.4))     # ovals, along x by y. The flange lies in the shield's hole, on the lining; its face falls from flush at the rim to rim - edge lower at the bore.
assert len(DRAINS) == F["N_DRAINS"]                 # The nozzle at the bottom is the narrowest place: it has the whole pipe's head for water, and lets little of the coil's air out. notch: two cuts through its rim under the base, wide and high, so that a mat pressed flat against it does not close it; a wet cloth still does
# Foam all round under the deck's edge since 2026-12-27: closed-cell silicone foam, McMaster 8785K161, 1/8 in +-0.020, 3 psi at 25 %, ASTM D1056 2D1 (2 to 5 psi), sticky on one side (its page, read that day; a 10 psi foam lifts the deck between its screws, deck_load.py foam), cut into strips. It sits in a step milled into the deck's underside, so that the deck still stands on the walls and no height changes.
# to: how far in from the box's outside; slim: the same where the rail does not lap (NO_LAP) and the wall's top has its full 4.7; deep: the step, and so the squeezed thickness; free, tol: the foam as bought; psi at 25 %, usual and most
SEAL = dict(to=4.6, slim=3.7, deep=2.1, free=3.18, tol=0.51, psi=(3.0, 5.0))
LEDGE = 2.0                                         # the walls' top is this much wider to the inside where the rail laps over it: foam on 2.25 of it and the deck on 2.1, 1.35 with print and gluing 0.75 off (it was 1.35 and 1.0)
FEET = F["FEET"]
SKIRT = [(15.7, 20.2), (15.7, 285.6), (290, 285.6), (303.8, 272), (303.8, 92), (292.8, 84), (292.8, 20.2), (15.7, 20.2)]        # middle line of the wall on the shield that keeps spilled water over the drains


def in_skirt(q, m=0.0):
    """Is a point inside that wall, m or more from its middle line?"""
    n, near = 0, 1e9
    for (xa, ya), (xb, yb) in zip(SKIRT, SKIRT[1:]):
        if (ya > q[1]) != (yb > q[1]) and q[0] < xa + (q[1] - ya) * (xb - xa) / (yb - ya):
            n += 1
        u = max(0.0, min(1.0, ((q[0] - xa) * (xb - xa) + (q[1] - ya) * (yb - ya)) / ((xb - xa) ** 2 + (yb - ya) ** 2)))
        near = min(near, math.dist(q, (xa + u * (xb - xa), ya + u * (yb - ya))))
    return n % 2 == 1 and near >= m


SKIN, LAP_Z, LAP_WALL = 1.6, 2.2, W / 2             # the rail hangs over the deck's edge: its thickness, how far it covers the wall's top, how deep the wall is cut back for it
NO_LAP = {"left": (136, 257), "rear": (-67.5, 194)}     # over the coil's outlets and the mains inlet the rail covers only the deck's edge and ends at the wall's top: 3.6 over the inlet's flange, so that sealant there does not glue the top on
SLIM = {"left": NO_LAP["left"], "rear": (Y0 + 3.0, NO_LAP["rear"][1])}     # where the foam is narrower and the walls have no ledge
DECK_EDGE = SKIN + 0.1                              # the deck is this much smaller than the box all round
# the hole in the jet plate's middle: the sprung sensor C1 drops through it, three lugs through the notches, and locks with a 60 degree turn.
# Until then sensor_dish stands on its rim. Angles in layout.py's frame, x toward the rear; EYE_TURN is C1's own 0 degrees, so that its cable leaves to the front.
EYE_R, EYE_NOTCH, EYE_TURN = 19.2, (17.9, 21.9, 9.0), -60.0       # radius; notch from, to, width
EYE_DIMPLE = (19.25, 2.4, 0.7)                      # blind, from below, at C1's own 0 degrees: distance from the axis, width, depth
WIRE_GAP = (168.0, 184.0, 4.5)                      # beside the coil's air inlet: notch in the skirt's top edge at the front, for the sensors' wires: from, to, depth
MICA_HOLE = 34.0                                   # C1's bead holder reaches 16.1 from the axis
# jet plate up to the seat strips and the deck, nylon M4, through 8.2 spacer bars
HANG = [(18, 25), (18, 141), (18, 262), (303, 25), (303, 141), (303, 205), (303, 262), (90, 279), (215, 279)]
STRIPS = {"front": (AX - SI - SW, AX - SI, 14, 287), "right": (AX - SI, 299, AY + SI, AY + SI + SW - 1),
          "rear": (AX + SI, AX + SI + SW, 8, AY + SI), "left": (AX - SI - SW, AX + SI, AY - SI - SW, AY - SI)}
BLOCK_R = 18.0                                               # round G10 block, two slots, over each brass post; a silicone pad under it, a printed fence round it

# panel: the board's own coordinates (u right, v down) with its corner at (20, 20)
ui = lambda u, v: (7 - (v - 20), 22 + (u - 20))
UI_TOP = 88.0
UI_POSTS = [(*ui(27, 78), 7.0), (*ui(155, 78), 7.0), (*ui(160, 56), 3.4), (*ui(51, 24), 3.4), (*ui(131, 24), 3.4)]
BUTTONS = [ui(u, 90) for u in (51, 91, 131)]                 # SW3, SW1, SW2
BUTTON_PAD = (-74, -52, 43, 143)                             # silicone sheet over all three, flush in the deck
PAD_DEEP, PAD_T = 0.6, 0.5
SWITCH = 3.5                                                 # KSC201G over its board
BUTTON_FREE = 1.25                                           # from a button resting on its switch to the sheet over it; spill.py has the tolerances it must outlast
BUTTON_TIP = 2.5                                             # radius of its top: small, so that the sheet has room to stretch
BUTTON_L = (TOP - PAD_DEEP) - (UI_TOP + SWITCH) - BUTTON_FREE   # the button's length
J3 = ui(115.13 - 24.13, 32.5)                                # middle of the display's pin row
OLED = (J3[0] + 2.5 - 44, J3[0] + 2.5, J3[1] - 44.6, J3[1] + 44.6)   # its board, NHD-3.12-25664UCW2 rev 7
OLED_HOLES = [(OLED[0] + a, OLED[2] + b) for a in (3, 41) for b in (3, 86.2)]
WINDOW = (OLED[0] + 10.5, OLED[0] + 33.5, OLED[2] + 3.1, OLED[2] + 86.1)   # 0.5 beyond its bezel's opening
LENS = (WINDOW[0] - 5, WINDOW[1] + 5, WINDOW[2] - 5, WINDOW[3] + 5)
LENS_T = 3.0
# knob: axis over the Hall sensor of the tab (tab centre)
tab = lambda u, v: (-30 - (v - 47), 206 + (u - 204))
KNOB = tab(236, 63)
TAB = (-62, -30, 206, 270)
TAB_POCKET = (-63, -29, 205, 271)
WEB = 2.0                                                    # deck left above the sensor
DIE = DZ + DT - WEB - 0.35 - 0.32                            # Hall plane: package 0.35 under the web, die 0.32 under its top
MAGNET_Z = DIE + 5.0                                         # knob.h was worked out for 5.0 mm from die to magnet
TAB_SCREWS = [(-46, 199.5), (-46, 276.5)]
# The rail round the deck. Everything that needs its height (box.py, spill.py, wet.py) asks rail_top(). Sides: front and rear run along y, left and right along x.
RAIL, RAIL_T = F["RAIL"], {"front": 5.5, "rear": 5.5, "left": 5.5, "right": 3.0}       # height; thickness
OVERFLOW = {"left": [(-52, 30), (50, 112), (270, 300)], "right": [(-50, 44), (86, 184), (192, 290)], "rear": [(204, 286)]}      # no rail there, down to the deck: all over plain wall, none at the front, where the cook stands
RAIL_JOINT, RAIL_LAP = {"front": 160.0, "rear": 197.0, "left": 40.0, "right": 78.0}, 8.0                              # where the four pieces meet, a half-lap this long: over plain wall, not in an overflow
DEEP = {"left": [(-52, 112), (270, 300)], "right": [(-50, 44), (86, 290)], "rear": [(204, 286)]}      # where it does so: not over the 15 V jack at 60, or the hem would lead water there
DEEP_HEM, DRIP = 5.0, 2.5                                     # beside the overflows the rail hangs this far over the wall, and the wall below it slopes out, this wide open at its face, so that water drips off
# One trough over the mains inlet since 2026-12-27, in place of a 2.7 gutter in the rail and a 2.5 deep channel outside it; spill.py works out what it carries. What comes over the rail's inner wall falls into it, runs to the rear left corner and drops beside the inlet's flange.
# y: its left end, open, and its right end, closed; corner: from here to the left its shelf is open round the box's corner; inner: the rail's inner wall; out: as far as the inlet's flange; lip: the outer wall's thickness and its top over the deck; shelf: over the deck's edge, height at its two sides over the deck;
# z: the deep part's floor at both ends, outside the box's wall; thick: under it; apron: from, to beyond the wall and its lower edge, before the seam's mouth
TROUGH = dict(y=(-69.0, -4.0), corner=-64.0, inner=1.7, out=3.0, lip=(1.2, 6.4), shelf=(1.4, 0.8), z=(100.4, 103.9), thick=1.4, apron=(0.5, 1.7, 96.9))


def rail_top(side, s):
    """Height of the rail's inner wall above the deck, s along the side."""
    return 0.0 if any(a < s < b for a, b in OVERFLOW.get(side, [])) else RAIL



SKIRT_TOP = PLATE - 3.2 - 2.0                                 # a 3 mm foam strip on it, squeezed to 2 by the jet plate
STRIP_IN = 0.3                                                # the earthed strips lie this deep in their floors, flush
OUT_DROP = 0.5                                                # behind a strip the wall's own floor lies this much lower and falls to the outside
# the 16-way cable from the power board's J4 to the controller's, 8 thick with its sleeve: up between the board and drain pipe 1, through a notch in the cradle's wall, over the controller's corner and round to its front edge
J4_PATH, J4_R = [(45, 181, 36), (45, 184, 50), (17, 184, 54), (12, 196, 55), (12, 206, 55), (8, 214, 53), (-32, 230, 40), (-52, 246, 24), (-50, 254.6, 17), (-40, 254.6, 16.7)], 4.0
J4_NOTCH = (4, 20, 47.0)                                      # from, to, lower edge; open at the top, so that the cable is laid in; foam round it
J4_LONG = sum(math.dist(a, b) for a, b in zip(J4_PATH, J4_PATH[1:]))
long = lambda p: sum(math.dist(a, b) for a, b in zip(p, p[1:]))
# J14 to J16 (wall current and relay K2) and the air bead's lead (J2, contacts 4 and 5) go together: along the cradle's wall on the low-voltage side, round the shelf's end, along the rear wall on the base, round the board's left rear corner, over the rear wall's middle foot. Never over the live board, never over the shield.
# Tied to eyes printed on cradle (at EYES_C), rear wall (EYES_R) and left wall (AIR_BEAD). Heights: over the base. The bead's lead lies on J14's.
TRUNK = [(182, 208.4, 37), (189, 211, 14), (209, 211.5, 11), (221, 211.5, 11), (229, 211.5, 6), (288, 211.5, 6), (296, 205, 6), (296, 197, 6), (304.8, 187, 6), (304.8, 90, 6), (306.5, 87, 6), (306.5, 84.7, 16.5), (306.5, 69.3, 16.5), (306.5, 67, 6), (307.6, 56, 6), (307.6, 26, 6), (304.8, 18, 6), (304.8, -38, 6)]
J14_R, BEAD_R = 2.0, 1.25                                     # four 24 AWG wires, two twisted pairs, in one sleeve; two 28 AWG wires in theirs
J14_PATH = [(78.5, 210.7, 22), (80, 208.4, 37)] + TRUNK + [(297, -47, 8), (270, -47, 12), (260, -40, 22), (259.2, -33, 22)]
AIR_BEAD = dict(tip=(253.0, -49.0, 5.4), eyes=[(253.0, -56.5), (258.5, -63.0)], r=2.3)          # where the bead reads (bead_place.py), the two eyes on the left wall that hold its lead, one behind the other; radius of its double sleeve
BEAD_PATH = [(-4.7, 212.4, 22), (-3, 208.4, 40.6)] + [(x, y, z + 3.6) for x, y, z in TRUNK] + [(299, -50, 9), (290, -61, 6), (282, -63, 5.4), (257.5, -63, 5.4), (253, -57.5, 5.4), (253, -49, 5.4)]
EYES_C, EYES_R = [30, 110, 176], [150, 100, 22, -30]           # x on the cradle's wall; y on the rear wall
# the programming lead: from the plug on the controller's J11 (Tag-Connect TC2050-IDC-NL, 32.7 long with its pins) to PROG_XZ; the sounder's own lead to J17; each tied once, to an eye on the cradle
J11, J17 = (151.0, 278.0), (26.5, 278.7)
PLUG = dict(body=(6.8, 12.5, 19.94), nose=(4.1, 10.2, 6.35), pins=6.0, z=14.2)          # along x, along y, tall; z: its nose's face over the base when it is pressed on, 2.6 over the board: contacts 4.5 long, pushed in by about half
PROG_PATH = [(151, 278, 41), (150, 278.5, 50), (142, 282, 51.5), (112, 285.2, 40), (99, 285.2, 33), (80, 281, 28), (66, 274, 29), (62, 276, 30)]
SOUND_PATH = [(26.5, 278.7, 27), (20, 281, 34), (-10, 285.2, 33), (-17, 285.2, 33), (-34, 272, 38), (-51, 245, 45), (-54.5, 242, 50)]
PROG_LONG, SOUND_LONG = 150.0, 150.0
EYES_P = {"programming": 99.0, "sounder": -14.0}               # x of their eyes on the cradle, y 285
# mains inlet IO-C20SP-63, rear wall, its drawing rev D
INLET_YZ = (-37, 79)
JACK_XZ, PROBE_YZ = (60, 51), (272, 45)                      # 15 V jack in the right wall; food probe's BNC socket in the front wall
# The BNC socket (Amphenol 31-7059, its drawing) stands in a pocket, so that nothing sticks out of the front: how deep its flange lies behind the wall's face, the pocket's radius there and at the face, the wall round and under it, the drawing's D-hole (its flat below)
PROBE = dict(deep=12.2, bore=(12.0, 13.5), wall=2.2, web=4.0, hole=9.8, flat=8.95)
# Programming socket under the 15 V jack: Same Sky SJ1-3513, 3.5 mm, three contacts, M6 x 0.5 thread 3.6 long, a nut 8 wide (its drawing). NOT a USB socket. Its nut and its cap lie in a round recess in the wall's outside; web: what is left of the wall there
PROG_XZ, PROG = (60, 33), dict(recess=5.5, web=1.8, hole=3.1, body=(11.5, 6.0, 13.9))
# Sounder Same Sky CPI-2825-95L150 behind louvres in the front wall: middle; louvred opening; body: radius, front to back, its front step's radius and length; its two ears: hole to hole, thickness
SOUND_YZ, SOUND = (228, 52), dict(open=(11.0, 11.0), body=(14.0, 25.0, 13.3, 8.0), ears=(33.5, 4.0), foam=0.8)

# where water must not come down: name: (side, from, to, top); whatever else is in a wall is plain
OPENINGS = {k: ({"front": "front", "rear": "rear", "left": "left"}[k.split()[0]], *(v[2:4] if k.split()[0] != "left" else v[:2]), v[5]) for k, v in F["GRILLES"].items()}
OPENINGS.update({"mains inlet": ("rear", INLET_YZ[0] - 26.35, INLET_YZ[0] + 26.35, INLET_YZ[1] + 14.8), "15 V jack": ("right", JACK_XZ[0] - 7, JACK_XZ[0] + 7, JACK_XZ[1] + 7), "probe socket": ("front", PROBE_YZ[0] - PROBE["bore"][1], PROBE_YZ[0] + PROBE["bore"][1], PROBE_YZ[1] + PROBE["bore"][1]), "sounder": ("front", SOUND_YZ[0] - SOUND["open"][0] / 2, SOUND_YZ[0] + SOUND["open"][0] / 2, SOUND_YZ[1] + SOUND["open"][1] / 2),
                 "programming socket": ("right", PROG_XZ[0] - PROG["recess"], PROG_XZ[0] + PROG["recess"], PROG_XZ[1] + PROG["recess"])})
SEAMS = {"left": (X0 + 22 - W, X1 - 6), "right": (X0 + 22 - W, X1 - 6)}        # upright joints between the walls (box.py's JOIN and rear_at)
