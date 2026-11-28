#!/usr/bin/env python3
"""World frame, outlines, holes, keep-outs, stack-up and placement of the UI board and its sensor tab.

World = the enclosure's front-local frame of tools/floorplan.py (u right, v up, seen from the front). KiCad's top side
(F.Cu) is the **front (fascia) face** of both boards, so KiCad's top view is the front view, unmirrored:
    kx = u + OX,  ky = OY - v.
Every datum is imported from tools/floorplan.py (the single source; it is checked against the enclosure source there),
never re-typed here, except the placement of parts that floorplan.py leaves to layout.
"""
from __future__ import annotations

import sys
from pathlib import Path

UNIT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(UNIT / "tools"))
import floorplan as FP  # noqa: E402

OX, OY = 126.0, 116.0


def k(u, v):
    return (u + OX, OY - v)


def w(kx, ky):
    return (kx - OX, OY - ky)


# ------------------------------------------------------------------ stack-up (DECISIONS U33)
# JLC JLC04161H-7628, 1.6 mm, 4 layers: outer 1 oz (0.035), 7628 prepreg 0.2104 (er 4.4), inner 0.5 oz (0.0152),
# core 1.065 (er 4.6). The masks (0.01 each) and these sum to 1.6016 mm, so the core is entered as 1.0634 to sum to the
# 1.6 mm board exactly (the controller's C34/C53 convention).
STACKUP = """		(stackup
			(layer "F.SilkS" (type "Top Silk Screen"))
			(layer "F.Paste" (type "Top Solder Paste"))
			(layer "F.Mask" (type "Top Solder Mask") (thickness 0.01))
			(layer "F.Cu" (type "copper") (thickness 0.035))
			(layer "dielectric 1" (type "prepreg") (thickness 0.2104) (material "7628") (epsilon_r 4.4) (loss_tangent 0.02))
			(layer "In1.Cu" (type "copper") (thickness 0.0152))
			(layer "dielectric 2" (type "core") (thickness 1.0634) (material "FR4") (epsilon_r 4.6) (loss_tangent 0.02))
			(layer "In2.Cu" (type "copper") (thickness 0.0152))
			(layer "dielectric 3" (type "prepreg") (thickness 0.2104) (material "7628") (epsilon_r 4.4) (loss_tangent 0.02))
			(layer "B.Cu" (type "copper") (thickness 0.035))
			(layer "B.Mask" (type "Bottom Solder Mask") (thickness 0.01))
			(layer "B.Paste" (type "Bottom Solder Paste"))
			(layer "B.SilkS" (type "Bottom Silk Screen"))
			(copper_finish "HAL lead-free")
			(dielectric_constraints no)
		)
"""
THICKNESS = 1.6
PLANES = {"In1.Cu": "V3V3", "In2.Cu": "GND"}     # In1 under the front face, In2 under the rear face (most parts)
GND, V3 = "GND", "V3V3"

# ------------------------------------------------------------------ rules (JLC 4-layer 1 oz capability: 0.09/0.09 mm
# track/space, via 0.15 hole / 0.25 dia, PTH ring 0.15 min; read for the controller 2026-11-26, jlc_dfm_check.py). Ours:
TRACK = 0.2            # signal track
SUPPLY_TRACK = 0.3     # plane-net fan-out stubs
CLEAR = 0.15           # copper to copper
VIA_D, VIA_DRILL = 0.6, 0.3
EDGE_CLEAR = 0.5       # copper to board edge (routed and mouse-bite edges; JLC asks >= 0.2 at bites, >= 0.3 routed)
HOLE_CLEAR = 0.25      # hole to copper
PLANE_CLEAR = 0.3      # inner-plane clearance to other-net copper

# ------------------------------------------------------------------ boards
UI_OUTLINE_UV = (FP.BOARD_U[0], FP.BOARD_V[0], FP.BOARD_U[1], FP.BOARD_V[1])     # u0, v0, u1, v1
TAB_OUTLINE_UV = (FP.TAB_U[0], FP.TAB_V[0], FP.TAB_U[1], FP.TAB_V[1])
# E1 (DECISIONS U17/U33): the M3 hole at (-104, 60) leaves a 0.3 mm web to the left edge; the outline is notched there
# (a slot of the hole's width, open to the edge, round end on the hole centre), so no web exists to crack.
E1_NOTCH = (-104.0, 60.0)
NOTCHED = [E1_NOTCH]

# holes: (u, v, drill diameter, copper keep-out radius, kind)
UI_HOLES = ([(u, v, 2 * FP.STUD_R, FP.STUD_R + 1.0, "stud clearance") for u, v in FP.STUDS]
            + [(u, v, 2 * FP.BOSS_R, 3.0 + 0.5, "M3 carrier boss (boss dia 6)") for u, v in FP.BOSSES])
TAB_HOLES = [(u, v, 2 * FP.TAB_HOLE_R, FP.FASTENER_HEAD_R + 0.5, "M2.5 insulating standoff") for u, v in FP.TAB_HOLES]
UI_CUTOUT = FP.CUTOUT          # u0, u1, v0, v1

# ------------------------------------------------------------------ placement
# ref: (board, face, u, v, rotation or None, anchor). anchor: "origin" the footprint origin, "pads" the centroid of
# the numbered pads, "fab" the centre of the fab (body) outline. rotation None = chosen by ORIENT below.
FRONT, REAR = "front", "rear"
P = {
    # ---- UI board, front face (fascia side): the datums of DECISIONS U27, U28, U17, U10/U29
    "SW3": ("ui", FRONT, *FP.BUTTONS["back"], 0, "origin"),
    "SW1": ("ui", FRONT, *FP.BUTTONS["select_start"], 0, "origin"),
    "SW2": ("ui", FRONT, *FP.BUTTONS["stop"], 0, "origin"),
    "BZ1": ("ui", FRONT, *FP.BUZZER, 0, "origin"),
    "J3": ("ui", FRONT, (FP.STACKER[0] + FP.STACKER[1]) / 2, (FP.STACKER[2] + FP.STACKER[3]) / 2, None, "pads"),
    "U2": ("ui", FRONT, -35.0, 55.0, 0, "origin"),
    "C4": ("ui", FRONT, -31.6, 55.0, 90, "origin"),
    "R29": ("ui", FRONT, -38.4, 55.0, 90, "origin"),
    # buzzer driver beside BZ1, outside SW3's cap envelope (R7 about (-75, 26)): BUZ_N stays on the front copper
    "D1": ("ui", FRONT, -87.6, 26.3, 270, "origin"),
    "C10": ("ui", FRONT, -87.6, 30.0, 0, "origin"),
    "Q1": ("ui", FRONT, -87.6, 20.6, 180, "origin"),
    "R21": ("ui", FRONT, -84.4, 19.4, 90, "origin"),
    "R22": ("ui", FRONT, -84.4, 23.0, 90, "origin"),
    # ---- UI board, rear face
    "J7": ("ui", REAR, *FP.J_UI, None, "fab"),
    "J8": ("ui", REAR, *FP.J8, None, "fab"),
    "U4": ("ui", REAR, 46.0, 43.6, 90, "origin"),
    "U5": ("ui", REAR, 36.6, 43.6, 90, "origin"),
    "C1": ("ui", REAR, 54.2, 43.6, 90, "origin"),
    "C2": ("ui", REAR, 56.6, 43.6, 90, "origin"),
    "C11": ("ui", REAR, 59.0, 43.6, 90, "origin"),
    "R23": ("ui", REAR, 61.4, 43.6, 90, "origin"),
    "U1": ("ui", REAR, 8.0, 50.0, 0, "origin"),
    "C3": ("ui", REAR, 8.0, 58.4, 0, "origin"),
    "R18": ("ui", REAR, 1.0, 58.4, 0, "origin"),
    "U9": ("ui", REAR, 25.0, 56.0, 0, "origin"),
    "C17": ("ui", REAR, 25.0, 59.6, 0, "origin"),
    "U10": ("ui", REAR, 25.0, 50.0, 0, "origin"),
    "C18": ("ui", REAR, 25.0, 46.6, 0, "origin"),
    "R26": ("ui", REAR, 19.4, 58.4, 0, "origin"),
    "R17": ("ui", REAR, 19.4, 60.4, 0, "origin"),
    "R27": ("ui", REAR, 15.0, 58.4, 0, "origin"),
    "R25": ("ui", REAR, 15.0, 60.4, 0, "origin"),
    "R20": ("ui", REAR, 1.0, 42.4, 0, "origin"),
    "C6": ("ui", REAR, -56.6, 79.6, 0, "origin"),
    "C7": ("ui", REAR, -52.8, 79.6, 0, "origin"),
    "R19": ("ui", REAR, -15.6, 79.6, 0, "origin"),
    "C12": ("ui", REAR, -21.2, 79.6, 0, "origin"),
    "D2": ("ui", REAR, -18.4, 77.0, 0, "origin"),
    "U6": ("ui", REAR, -55.0, 20.0, 90, "origin"),
    "R6": ("ui", REAR, -78.6, 19.4, 90, "origin"),
    "R3": ("ui", REAR, -71.4, 19.4, 90, "origin"),
    "R4": ("ui", REAR, -38.6, 19.4, 90, "origin"),
    "R1": ("ui", REAR, -31.4, 19.4, 90, "origin"),
    "R5": ("ui", REAR, 1.4, 19.4, 90, "origin"),
    "R2": ("ui", REAR, 8.6, 19.4, 90, "origin"),
    # ---- sensor tab: U8 on the front face at the U30 datum (Hall centre on the knob axis), C16 at its floorplan datum
    "U8": ("tab", FRONT, None, None, 0, "origin"),        # position from the Hall datum (FP: package centre)
    "C16": ("tab", FRONT, *FP.C16, 90, "origin"),
    "J9": ("tab", REAR, *FP.J9, None, "fab"),
    "U7": ("tab", REAR, 89.0, 47.6, 90, "origin"),
    "R24": ("tab", REAR, 89.0, 57.0, 90, "origin"),
    "R28": ("tab", REAR, 89.0, 60.4, 90, "origin"),
}
# parts whose position is a datum (never moved by the grid snap of build.place)
DATUM_PARTS = {"SW1", "SW2", "SW3", "BZ1", "J3", "J7", "J8", "J9", "U8", "C16"}
# orientation rules for the parts with rotation None (tested on the placed pads; the first rotation that passes wins)
ORIENT = {
    "J3": "pin 1 at the left of the row, pins along +u (DECISIONS U12: module pin 1 at the left, seen from the front)",
    "J7": "pins along u, pin 1 at +u",
    "J8": "side entry opening toward +u (toward the sensor tab)",
    "J9": "side entry opening toward -u (toward the UI board / tab edge)",
}


def tmag_package_centre():
    """U30: Hall at the knob axis; package centre offset by SBASAF4 Figure 7-2 (pin 1 upper left seen from the front)."""
    off_u = FP.HALL_FROM_PIN1_4_SIDE - FP.BODY / 2
    off_v = -(FP.HALL_FROM_PIN1_END - FP.BODY / 2)
    return (FP.KNOB_AXIS[0] - off_u, FP.KNOB_AXIS[1] - off_v)


def board_of(ref):
    return P[ref][0]


# VSSOP-8 DCU (U10): TI's DCU land is 0.25-0.30 mm wide; KiCad's 0.35 mm pads leave 0.15 mm gaps. Narrowed to 0.28 mm
# (as on the controller's U20), which gives 0.22 mm pad gaps and room for a 0.2 mm track to leave each pad.
PAD_WIDTH_OVERRIDE = {"VSSOP-8_2.3x2mm_P0.5mm": 0.28}

# ------------------------------------------------------------------ power vias (the single-barrel rule)
# Pads whose branch carries >= 10 mA get >= 2 vias to their plane (BZ1 30 mA, Q1 source, the bulk and buzzer capacitors,
# the flyback diode). The OLED's 340 mA runs J7.2 (THT) -> In1 plane -> J3.2 (THT) and J3.1 -> In2 -> J7 GND: no via.
POWER_PADS = {("BZ1", "1"), ("Q1", "2"), ("C1", "1"), ("C1", "2"), ("C6", "1"), ("C6", "2"), ("C10", "1"), ("C10", "2"),
              ("D1", "1")}
