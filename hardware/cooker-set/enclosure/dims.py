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
FLOOR = [(-24, 94, "duct"), (-24, 183, "duct"), (-24, 45, "duct"), (-5, 31, "lane"), (91, 31, "lane"), (-15.5, 40.5, "baffle"), (-15.5, 198.9, "baffle"), (56, -9, "dam"), (120, -8, "dam"), (165, -44, "dam"),
         (-18, 245, "cradle"), (75, 245, "cradle"), (170, 245, "cradle"), (215, 209, "cradle")]
RAIL_Y = 25.0                                       # the lane rail under the board; the dam's face is at -2.0
DRAINS = [(219, 280), (26, 197)]                    # tubes from the shield to below the base: right rear, and front between the two boards
SKIN, LAP_Z, LAP_WALL = 1.6, 2.2, W / 2             # the rail hangs over the deck's edge: its thickness, how far it covers the wall's top, how deep the wall is cut back for it
NO_LAP = {"left": (136, 257), "rear": (1, 194)}     # there the coil's outlets reach up to 1.2 under the deck: the rail covers only the deck's edge
DECK_EDGE = SKIN + 0.1                              # the deck is this much smaller than the box all round
# the hole in the jet plate's middle: the sprung sensor C1 drops through it, three lugs through the notches, and locks with a 60 degree turn.
# Until then sensor_dish stands on its rim. Angles in layout.py's frame, x toward the rear; EYE_TURN is C1's own 0 degrees, so that its cable leaves to the front.
EYE_R, EYE_NOTCH, EYE_TURN = 19.2, (17.9, 21.9, 9.0), -60.0       # radius; notch from, to, width
EYE_DIMPLE = (19.25, 2.4, 0.7)                      # blind, from below, at C1's own 0 degrees: distance from the axis, width, depth
WIRE_GAP = (AY - 8, AY + 8, 4.5)                   # notch in the skirt's top edge at the front, for the sensors' wires: from, to, depth
MICA_HOLE = 34.0                                   # C1's bead holder reaches 16.1 from the axis
# jet plate up to the seat strips and the deck, nylon M4, through 8.2 spacer bars
HANG = [(18, 25), (18, 141), (18, 262), (303, 25), (303, 141), (303, 205), (303, 262), (90, 279), (215, 279)]
STRIPS = {"front": (AX - SI - SW, AX - SI, 14, 288), "right": (AX - SI, 299, AY + SI, AY + SI + SW),
          "rear": (AX + SI, AX + SI + SW, 8, AY + SI), "left": (AX - SI - SW, AX + SI, AY - SI - SW, AY - SI)}
BLOCKS = {k: tuple(v) for k, v in F["PILLARS"].items()}     # G10 30 x 30 x 8 round each brass post, two slots

# panel: the board's own coordinates (u right, v down) with its corner at (20, 20)
ui = lambda u, v: (7 - (v - 20), 22 + (u - 20))
UI_TOP = 88.0
UI_POSTS = [(*ui(27, 78), 7.0), (*ui(155, 78), 7.0), (*ui(160, 56), 3.4), (*ui(51, 24), 3.4), (*ui(131, 24), 3.4)]
BUTTONS = [ui(u, 90) for u in (51, 91, 131)]                 # SW3, SW1, SW2
BUTTON_PAD = (-74, -52, 43, 143)                             # silicone sheet over all three, flush in the deck
PAD_DEEP, PAD_T = 0.6, 0.5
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
NOTCH_RAIL = (95, 125)                                       # overflow in the right-hand rail
LOW_LEFT, LOW = (-60, 110), 3.0                               # the left rail is only this high there, ahead of the left grilles, like the whole right one

# mains inlet IO-C20SP-63, rear wall, its drawing rev D
INLET_YZ = (-37, 81)
JACK_XZ, PROBE_YZ = (60, 51), (272, 45)                      # 15 V jack in the right wall; food probe's 3.5 mm jack in the front wall
