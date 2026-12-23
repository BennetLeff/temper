#!/usr/bin/env python3
"""Lets JLCPCB solder BR1: does the bench heatsink still fit, and does BR1 stay cool? Run: python3 -I factory_br1.py

The putty goes on BOTH faces of the insulating strip there, because nothing clamps BR1: a dry face would add an air film.

Fitted directly, a soldered BR1 can be the part that sticks out furthest and stop the heatsink before the transistors.
So a flat aluminium plate goes on the heatsink behind the four transistors only, and soft thermal putty fills the
wider gap behind BR1. The putty pushes on nothing. Positions, tolerances and heat are bench-sink-r1's own.
"""
import contextlib, io, os, sys
sys.dont_write_bytecode = True
here = os.path.dirname(os.path.abspath(__file__))
S = os.path.join(here, "../../../zapote/power-stage-120v/validation-results/11-candidates/bench-sink-r1/scripts")
sys.path.insert(0, S)
import bench_mech as M, bench_params as P, bench_thermal as BT

PLATE_T, PLATE_TOL = 2.0, 0.1       # mm, 6061 or 5052 sheet
PLATE_X = (-2.5, 77.0)              # behind Q5..Q2 only
PLATE_Z = (5.0, 31.0)               # above the board top; inside the heatsink edge and the strip top
PUTTY_K = 5.0                       # W/mK used here; buy 5.6 or more on a maker's data sheet, not a seller's claim
STRIP = P.PADS[P.PAD_CHOICE]["t"]
PUTTY_MAX = 3.0                     # mm: fill a wider gap with an aluminium piece first, putty on both sides
CREEP = 4.0                         # bench-sink-r1 section 5 floor
T_AMB, SINK_LIMIT = 30.0, 80.0
bad = []


def need(ok, text):
    print(("ok   " if ok else "FAIL ") + text)
    if not ok:
        bad.append(text)


# ---- fit
face = M.sink_face_range()                                          # plate face: most-proud, nominal, least-proud row
play = (P.BR1_DRILL_FIN[1] - P.GBJ["lead_t"][0]) / 2                # BR1 lead play in its holes
error = play + P.HOLE_POS_TOL + (P.GBJ["L"][1] - P.GBJ["L"][0]) / 2
base = (face[0] - PLATE_T - PLATE_TOL, face[2] - PLATE_T + PLATE_TOL)   # heatsink face behind BR1
gap = (P.Y_BR1_BACK - error - STRIP - base[1], P.Y_BR1_BACK + error - STRIP - base[0])
direct = gap[0] - PLATE_T + PLATE_TOL
need(direct < 0, f"without the plate BR1 can hit the heatsink first (gap down to {direct:.2f} mm), so the plate is needed")
need(gap[0] >= 0.3, f"with it the putty gap behind BR1 is {gap[0]:.2f} to {gap[1]:.2f} mm: BR1 never touches first")

# ---- plate edges, with a transistor and BR1 at the ends of their play
tab = P.TO247["E1"][1] / 2 + P.FET_POS_TOL
q2, q5 = P.FET_X["Q2"] + tab, P.FET_X["Q5"] - tab
br1 = P.BR1_X - P.GBJ["A"][1] / 2 - play - P.HOLE_POS_TOL
left = q5 - (P.STRIP_X[0] + P.STRIP_PLACE_TOL)
need(q2 <= PLATE_X[1] and PLATE_X[0] <= q5, f"the plate covers all four metal tabs ({q5:.2f} to {q2:.2f} mm)")
need(PLATE_X[1] + 0.3 < br1, f"the plate ends {br1 - PLATE_X[1]:.2f} mm before BR1")
metal = (P.TO247["L1"][0] + P.TO247["D"][0] - P.TO247["D2"][1] - P.TO247["D1"][1], P.TO247["L1"][1] + P.TO247["D"][1] - P.TO247["D2"][0])
need(PLATE_Z[0] <= metal[0] and PLATE_Z[1] >= metal[1], f"and their height ({metal[0]:.2f} to {metal[1]:.2f} mm)")
need(PLATE_Z[0] >= P.Z_SINK_BOTTOM + P.Z_SINK_TOL and PLATE_Z[1] <= P.STRIP_TOP_Z - P.STRIP_PLACE_TOL,
     "no plate edge shows below the heatsink or above the strip, so the bottom and top insulation paths are unchanged")
need(left >= CREEP, f"left edge: {left:.2f} mm of insulating strip past the tab (floor {CREEP})")

# ---- heat, all at the 17.5 A ceiling and 13.5 A line current, natural convection
with contextlib.redirect_stdout(io.StringIO()):
    s = BT.solve(P.PAD_CHOICE, 17.5, 60000, "D", T_AMB, "small")   # basis D: the one bench-sink-r1 adopts
area = P.TAB_AREA[0]
plate = PLATE_T * 1e-3 / (P.K_SHIM * area * 1e-6) + P.GREASE_CM2[1] / (area / 100)      # no spreading credited
fet = max(s["tj"][r] + s["p"][r] * plate for r in s["tj"])
putty = min(gap[1], PUTTY_MAX) * 1e-3 / (PUTTY_K * P.BR1_AREA * 1e-6)
strip = P.PADS[P.PAD_CHOICE]["z"][10] * 645.16 / P.BR1_AREA    # the catalogue's lightest pressure; putty wets both faces
rise = s["p_br1"] * (putty + strip) + s["tc_br1"] - s["ts"] - s["p_br1"] * BT.br1_stack(P.PAD_CHOICE)[0]
diode = s["p_br1"] / 4 * P.RTH_JC_BR1_ELEM
for t in (s["ts"], SINK_LIMIT):
    j, f = t + rise + diode, fet + t - s["ts"]
    need(j <= 135, f"heatsink {t:.1f} C: BR1 junction {j:.0f} C (part limit {P.TJ_MAX_BR1:.0f}, 135 accepted here), "
                   f"hottest transistor {f:.0f} C (limit {P.TJ_MAX_FET:.0f})")
print(f"Plate {PLATE_X[1] - PLATE_X[0]:.1f} x {PLATE_Z[1] - PLATE_Z[0]:.0f} x {PLATE_T:.0f} mm, lower edge {PLATE_Z[0]:.0f} mm above the board. Two countersunk M3 screws into the heatsink, heads flush,")
print(f"at x 19 and 59, 28.5 mm above the board: they hold the plate and earth it. Bar spacers {P.SPACER_L + PLATE_T:.0f} mm; bar screws M4 x 30 with washers.")
print(f"If the measured gap is over {PUTTY_MAX:.0f} mm, put a 1.5 mm aluminium piece in it, with putty on both sides.")
print("Assumes: the strip lies over the plate and down its right edge in one piece; putty covers all of BR1's back and both faces of the strip;")
case = SINK_LIMIT + rise
print(f"Stop if BR1's case, on its back edge, passes {case:.0f} C.")
print("BR1 stands upright within its lead play. No screw through BR1. Nothing here is measured.")
sys.exit(1 if bad else 0)
