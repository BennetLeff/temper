#!/usr/bin/env python3
"""Coil geometry, the winding jig, the practice former and interface.json. Millimetres, degrees counter-clockwise seen from above.

The coil axis is the origin; z = 0 is the underside of the ferrite bars and of the former, and the top of the jig's platter.
The winding and the former are ported from branch study/coil-r1 (model/coil_geometry.py, cad/geom.py, cad/former.py). The spare
outer turn is part of the winding here. step/former_g11.step is that branch's
former with the sensor's drilled bore turned into a slot, which can be machined; check.py proves nothing else differs.

Run (about 1 min): ~/.local/share/temper/cadenv/bin/python cad.py            writes print/, step/, interface.json
                   ~/.local/share/temper/cadenv/bin/python cad.py --render   also writes renders/
"""
import json, math, sys
from functools import cache
from pathlib import Path
from build123d import Box, Compound, Face, Plane, Polygon, Pos, RegularPolygon, Rot, Solid, Vector, Wire, extrude, export_step, export_stl

HERE = Path(__file__).resolve().parent
# ---- winding: (r start, r end, angle start, angle end) of each section, bundle centre
WIRE = 2.40                     # design bundle; the notches also take the 2.29 mm wire
INNER = (27.4, 82.6, -95.0, 75.0 + 14 * 360)
J2, J5 = (-9.0, -118.5), (-4.3, -88.0)          # where the outer and centre leads drop
OUT_END = 90.0 + 7 * 360 + ((math.degrees(math.atan2(J2[1], J2[0])) - 9.0) % 360 - 90.0)       # 9 degrees before J2, spare turn kept
PITCH_OUT = (114.8 - 93.4) / ((OUT_END - 90.0) / 360 - 1)
OUTER = (93.4, 114.8 + PITCH_OUT, 90.0, OUT_END)
SPOKES = [-113.0 + 36 * k for k in range(10)]
# ---- former and stack
ROOF, COMB_TOP, RIM_TOP, GLASS_Z = 6.0, 8.6, 7.4, 13.0
HUB, RIM, GAP = (22.0, 25.5), (120.0, 123.5), (84.0, 92.0)
LUGS, LUG_R, LUG_END = (45, 135, 225, 315), 127.0, 134.0
BAR = dict(n=10, r=(29.5, 119.5), w=15.0, t=5.0)
SLOT = 2.5                      # the winding sensor's slot: a 2.5 mm end mill from above
WEB = (84.2, 91.8, 1.5)          # closes the open ring between the sections from below: from, to, thick, its top at the winding's underside. The jets' air must go up between the turns (2026-12-29)
LEAD = dict(ray=-95.0, off=3.4, r=26.8, bend=12.0, dip=13.6, low=2.95, high=3.85)     # the centre lead under the winding: pocket, beside its ray (clear of the jets), start radius, bends, heights of its centre
SHORT, SHORT_R = -77.0, 44.5    # this one bar is cut to 75 long and starts here: the lead passes its inner end
SLEEVE = 3.6                    # largest outside diameter of a sleeved lead (solid PTFE tube AWG 11, standard wall: 3.0 to 3.53)
HOLD = (56.5, 62.5)             # block between two spokes that holds the lead, along its ray
# most AC resistance at 40 kHz, 25 C, coil alone: 9 % over the 96 expected; the DC limit of 100 and the 4 that 40 kHz adds. 149 mohm when working: times 1.266 for 100 C copper, and 16 for the box. 115 until 2026-12-29
AC_MAX = 105
# ---- jig
PLATE, FELT, BOARD = 8.0, 3.0, 18.0
Z_BOARD = -PLATE - FELT         # top of the board
GATE_Y, SPOOL_Y, BAR_D = 300.0, 620.0, 26.7


def P(r, a, z=0.0):
    return (r * math.cos(math.radians(a)), r * math.sin(math.radians(a)), z)


def cyl(x, y, z0, z1, d):
    return Solid.make_cylinder(d / 2, z1 - z0, Plane(origin=(x, y, z0)))


def ring(r0, r1, z0, z1):
    return cyl(0, 0, z0, z1, 2 * r1) - cyl(0, 0, z0 - 1, z1 + 1, 2 * r0)


def block(x0, x1, y0, y1, z0, z1):
    return Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * Box(x1 - x0, y1 - y0, z1 - z0)


def radial(a, r0, r1, w, z0, z1):
    return Rot(0, 0, a) * block(r0, r1, -w / 2, w / 2, z0, z1)


def turns(s):
    return (s[3] - s[2]) / 360


def pitch(s):
    return (s[1] - s[0]) / turns(s)


def crossings(s, a):
    """Radii at which a section crosses the ray at angle a."""
    k = math.ceil((s[2] - a) / 360)
    out = []
    while a + 360 * k <= s[3]:
        out.append(s[0] + pitch(s) * (a + 360 * k - s[2]) / 360)
        k += 1
    return out


def notches():
    """(spoke, section, radius) of every notch; the first turn has none, the second has one at every spoke from its start on."""
    return [(a, n, r) for a in SPOKES for n, s in (("inner", INNER), ("outer", OUTER)) for r in crossings(s, a) if r > 31]


def centre_lead(down=30.0):
    """The centre lead's own line from the winding's start: down and back beside the hub, outward between two bars, along the pocket, down at J5."""
    L, zt = LEAD, ROOF + WIRE / 2
    b = math.asin((L["bend"] + L["off"]) / (L["r"] + L["bend"]))                              # where the outward bend begins, from the ray
    ramp = math.sqrt(4 * L["dip"] * (zt - L["low"]) - (zt - L["low"]) ** 2)
    out, n = [], 24
    for i in range(n + 1):                                                                     # two arcs down, wider than 12 because the way round the hub bends too
        s = ramp * i / n
        q = lambda x: L["dip"] - math.sqrt(L["dip"] ** 2 - x * x)
        out.append(P(L["r"], L["ray"] + math.degrees(b + (ramp - s) / L["r"]), zt - q(s) if s < ramp / 2 else L["low"] + q(ramp - s)))
    at = lambda u, v, z: (u * math.cos(math.radians(L["ray"])) - v * math.sin(math.radians(L["ray"])), u * math.sin(math.radians(L["ray"])) + v * math.cos(math.radians(L["ray"])), z)
    u1, v1 = L["r"] * math.cos(b) + L["bend"] * math.cos(b), L["off"]
    for i in range(1, n + 1):
        t = (math.pi / 2 - b) * (1 - i / n)
        out.append(at(u1 - L["bend"] * math.sin(t), v1 + L["bend"] * (1 - math.cos(t)), L["low"]))
    end = J5[0] * math.cos(math.radians(L["ray"])) + J5[1] * math.sin(math.radians(L["ray"]))
    out += [at(u, v1, L["low"] + (L["high"] - L["low"]) * min(1, max(0, (u - 63) / 11))) for u in (46, 51, 56, 63, 66, 69, 72, end - L["bend"])]
    out += [at(end - L["bend"] + L["bend"] * math.sin(t), v1, L["high"] - L["bend"] * (1 - math.cos(t))) for t in (math.pi / 2 * i / n for i in range(1, n + 1))]
    return out + [(out[-1][0], out[-1][1], out[-1][2] - down)]


def start_angle():
    """Where the wire leaves the winding's plane."""
    x, y, _ = centre_lead()[0]
    return math.degrees(math.atan2(y, x))


def bar(a):
    return radial(a, SHORT_R if a == SHORT else BAR["r"][0], BAR["r"][1], BAR["w"], 0, BAR["t"])


def slot(pts, w, z0, z1, taper=0):
    """The solid a cutter of width w leaves along pts, from z0 to z1. taper: degrees by which it widens upward."""
    from shapely.geometry import LineString
    q = LineString([p[:2] for p in pts]).simplify(0.01).buffer(w / 2, quad_segs=8).simplify(0.01)
    f = Face(Wire.make_polygon([Vector(x, y, z0) for x, y in q.exterior.coords[:-1]], close=True))
    f = f if f.normal_at().Z > 0 else -f
    return extrude(f, amount=z1 - z0, dir=(0, 0, 1), taper=-taper).solids()


@cache
def former(wire=WIRE, clearance=0.2):
    top = ROOF + wire + 0.2
    add = [ring(*HUB, 0, ROOF), ring(*RIM, 0, RIM_TOP)]
    add += [radial(a, RIM[0] + 0.2, LUG_END, 12, 0, 2) for a in LUGS]
    cut = [cyl(*P(LUG_R, a)[:2], -1, 10, 3.4) for a in LUGS] + [cyl(*J2, -1, 20, 4.4)]
    for a in SPOKES:
        # from r 32 as the study has it; further in only as far as a tooth is wanted inside the second turn: a taut wire would cut the corner there and lie on the lead
        comb = radial(a, {-113.0: 28.0, -77.0: 28.0}.get(a, 29.7), GAP[0], 4, ROOF, top) + radial(a, GAP[1], RIM[0] + 0.5, 4, ROOF, top)
        for s in (INNER, OUTER):
            for r in crossings(s, a):
                comb -= radial(a, r - (wire + clearance) / 2, r + (wire + clearance) / 2, 6, ROOF - 0.01, top + 1)
        add += [radial(a, 27.5, RIM[0] + 0.5, 19.2, 0, 5), radial(a, HUB[1] - 0.5, RIM[0] + 0.5, 19.2, 5, ROOF), comb]
        cut.append(radial(a, (SHORT_R if a == SHORT else BAR["r"][0]) - 0.1, BAR["r"][1] + 0.1, BAR["w"] + 0.2, -1, 5))
    lead_way = slot([p for p in centre_lead() if math.hypot(*p[:2]) > 74 and p[2] > -1], SLEEVE + 1.5, -1, ROOF + 0.01)
    web = ring(WEB[0], WEB[1], ROOF - WEB[2], ROOF)
    for s in lead_way: web -= s
    add.append(web)
    # way for the centre lead: from below, 5.0 deep, under the 1 mm roof; open to the top where the lead comes down
    wide = SLEEVE + 0.5
    add.append(Rot(0, 0, LEAD["ray"]) * block(*HOLD, -0.6, 10.0, 0, ROOF))                       # holds the lead: joined to the -77 degree spoke, clear of the jets
    way = [p for p in centre_lead() if math.hypot(*p[:2]) < HOLD[1] + 4 and p[2] > 0]
    open_ = [p for p in way if p[2] > LEAD["low"] + 0.05]
    open_ = [p for p in open_ if math.hypot(*p[:2]) < 30]
    cut += slot(way, wide, -1, 5) + slot(open_, wide, -1, 20) + slot(open_, wide, ROOF - 0.5, ROOF, 45)      # its upper edge is broken 0.5, or it would cut the wire
    # pad for the winding temperature sensor on the -41 degree spoke
    # A slot milled from above, open at one end: a drilled bore here (the study's) cannot be made, the rim stands in the drill's way 51 mm out
    a, tilt = -41.0, math.radians(15)
    rc = max(crossings(INNER, a))
    add.append(radial(a, rc + 1.25, GAP[1] - 1, 19.2, ROOF - 0.01, top))
    er, et = Vector(*P(1, a)), Vector(*P(1, a + 90))
    d = et * -math.cos(tilt) + er * math.sin(tilt)
    c = er * (rc + 1.2 + 2.0 + SLOT / 2 + 2.5 * math.sin(tilt)) + Vector(0, 0, ROOF)
    line = Plane(origin=c, x_dir=d, z_dir=(0, 0, 1))
    cut += [line * block(-2.5 + SLOT / 2, 9.6 / math.cos(tilt) + 2, -SLOT / 2, SLOT / 2, 0, 10), line * cyl(-2.5 + SLOT / 2, 0, 0, 10, SLOT)]
    return add[0].fuse(*[s for b in add[1:] for s in b.solids()]).cut(*[s for b in cut for s in b.solids()])


# ---- jig parts, in place ------------------------------------------------------------------------------------------------
def tail():
    """The centre lead's spare length while winding: from the pocket down through the platter, then once round in a groove in its underside, so that nothing stands in the feeding wire's way."""
    L, n, zl, r = LEAD, 16, -PLATE + 2.5, 98.0
    a = math.radians(L["ray"]); at = lambda u, v, z: (u * math.cos(a) - v * math.sin(a), u * math.sin(a) + v * math.cos(a), z)
    h, u0 = L["low"] - zl, 63.0
    run = math.sqrt(4 * L["bend"] * h - h * h)
    q = lambda x: L["bend"] - math.sqrt(L["bend"] ** 2 - x * x)
    out = [at(u0 + run * i / n, L["off"], L["low"] - q(run * i / n) if i <= n / 2 else zl + q(run * (1 - i / n))) for i in range(n + 1)]
    R, v = 14.0, L["off"]                                                                      # a 14 mm bend into the circle of 98
    u1 = math.sqrt((r - R) ** 2 - (v + R) ** 2)
    e = math.pi / 2 + math.atan2(v + R, u1) * -1 + math.pi / 2 * 0
    out += [at(u1 + R * math.sin(e * i / n), v + R - R * math.cos(e * i / n), zl) for i in range(n + 1)]
    b = math.atan2(out[-1][1], out[-1][0])
    return out + [(r * math.cos(b + t), r * math.sin(b + t), zl) for t in (math.radians(3 * i) for i in range(1, 109))]


@cache
def platter(way=True):                                                     # way: the slot and groove for the centre lead; check.py --break leaves them out
    p = block(-123, 123, -123, 123, -PLATE, 0) & cyl(0, 0, -PLATE, 0, 284)
    p += cyl(0, 0, -PLATE, 40, 43.6)                                          # boss, 0.2 clear all round in the former's hub
    for a in LUGS:
        for s in (-1, 1):                                                     # two walls hold each lug sideways
            p += Rot(0, 0, a) * block(125, 137, s * 7.7 - 1.5, s * 7.7 + 1.5, -0.01, 3)
        p -= cyl(*P(LUG_R, a)[:2], -PLATE - 1, 1, 3.4)
        p -= Pos(*P(LUG_R, a, -PLATE - 1)) * Rot(0, 0, a) * extrude(RegularPolygon(5.8 / 2, 6, major_radius=False), 4.0)
    p += cyl(*J2, -0.01, 3, 3.6)                                              # key: only one of the four ways round fits
    p -= cyl(0, 0, -PLATE - 1, 41, 30.6)
    q = tail()
    for s in [] if not way else slot([x for x in q if x[2] > -PLATE + 2.6 or math.hypot(*x[:2]) < 88], 4.6, -PLATE - 1, 1) + slot(q[16:], 4.6, -PLATE - 1, -PLATE + 5):
        p -= s
    p -= radial(85, 20.6, 23, 4.4, ROOF, 41)                                  # groove for the first-turn ring's key
    p -= Rot(0, 0, -57) * extrude(Pos(0, 0, -1) * Polygon((139, 0), (128, 5), (128, -5), align=None), 2)
    return p                                                                  # arrow on one corner: the turn mark


RING = 270                      # degrees; it ends before the tooth on the -113 degree spoke


def first_turn_ring(turned=0):
    """Holds the first turn, which has no comb: an outside that follows the wire, open over the lead's slot."""
    n = 60
    a0 = start_angle() + 4 + turned                                                    # clear of the lead's slot
    pts = [P(INNER[0] + pitch(INNER) * (a0 - INNER[2] + RING * i / n) / 360 - WIRE / 2 - 0.15, a0 + RING * i / n, ROOF) for i in range(n + 1)]
    pts += [P(22.05, a0 + RING * i / n, ROOF) for i in range(n, -1, -1)]
    r = Solid.extrude(Face(Wire.make_polygon([Vector(*q) for q in pts], close=True)), Vector(0, 0, 5))
    return r + radial(85, 20.9, 23, 3.8, ROOF, ROOF + 5)


def pivot():
    return cyl(0, 0, Z_BOARD, Z_BOARD + 2, 60) + cyl(0, 0, Z_BOARD, 22, 30) - cyl(0, 0, -30, 30, 6.4) - cyl(0, 0, 10, 30, 13)


def gate_post(x=0.0, y=0.0):
    zc = 14 + BAR_D / 2                                                       # the wire passes under the bar at z 14
    p = block(0, 24, -35, 85, Z_BOARD, Z_BOARD + 5) + block(0, 24, -20, 20, Z_BOARD, zc + 20)
    p -= Solid.make_cylinder((BAR_D + 0.7) / 2, 30, Plane(origin=(-1, 0, zc), z_dir=(1, 0, 0)))
    for i in range(3):
        for j in range(7):
            p -= cyl(5 + 7 * i, 26 + 7 * j, Z_BOARD + 1, Z_BOARD + 6, 2.3)
    p -= cyl(12, -29, Z_BOARD - 1, 0, 4) + cyl(12, 80, Z_BOARD - 1, 0, 4)
    return Pos(x, y, 0) * p


@cache
def cone():
    """Centres any spool bore from 14 to 58 mm. Underside at z = 0; the pocket clears the nut that locks the rod."""
    c = cyl(0, 0, 0, 5, 70) + Solid.make_cone(30, 6.5, 23.5, Plane(origin=(0, 0, 5)))
    return c - cyl(0, 0, -1, 40, 8.6) - cyl(0, 0, -1, 10, 24)


def tamper():
    """Flat fork: straddles a comb and presses the wire home beside it. Shown standing on the wire at the 103 degree spoke."""
    t = block(-8, 8, -1.2, 1.2, 0, 60) + block(-14, 14, -1.2, 1.2, 55, 110)
    return t - block(-2.5, 2.5, -2, 2, -1, 5)


def spool_stack():
    z = Z_BOARD + 3
    return {"cone_lower": Pos(0, SPOOL_Y, z) * cone(), "cone_upper": Pos(0, SPOOL_Y, z + 90) * Rot(180, 0, 0) * cone()}


def jig():
    return {"platter": platter(), "first_turn_ring": first_turn_ring(), "pivot": pivot(), "gate_post_1": gate_post(-12, GATE_Y),
            "gate_post_2": gate_post(125, GATE_Y), **spool_stack()}


def bought():
    """Things that are not printed, for the picture and the clash check."""
    z = Z_BOARD
    spool = cyl(0, SPOOL_Y, z + 11.8, z + 16.8, 100) + cyl(0, SPOOL_Y, z + 16.8, z + 79.2, 60) + cyl(0, SPOOL_Y, z + 79.2, z + 84.2, 100) - cyl(0, SPOOL_Y, z, z + 99, 52.5)
    d = {"board": block(-150, 150, -150, 750, z - BOARD, z) - cyl(0, 0, z - 30, z + 1, 6.5) - cyl(0, SPOOL_Y, z - 30, z + 1, 8.5),
         "battens": block(-150, 150, -150, -110, z - 2 * BOARD, z - BOARD) + block(-150, 150, 710, 750, z - 2 * BOARD, z - BOARD),
         "gate_bar": Solid.make_cylinder(BAR_D / 2, 170, Plane(origin=(-15, GATE_Y, 14 + BAR_D / 2), z_dir=(1, 0, 0))),
         "rod": cyl(0, SPOOL_Y, z - 27, z + 130, 8), "nylon_bolt": cyl(0, 0, z - 25, 10, 6) + cyl(0, 0, 10, 14, 10), "spool": spool,
         "ferrite": Compound([bar(a) for a in SPOKES])}
    pads = [P(128, a) for a in LUGS] + [P(112, a) for a in (0, 90, 180, 270)]
    # the corner pads sit beside the screw holes, not over them
    pads[:4] = [P(120, a - 8) for a in LUGS]
    d["felt"] = Compound([cyl(x, y, z, z + FELT, 16) for x, y, _ in pads])
    return d


# ---- interface for the enclosure and the glass --------------------------------------------------------------------------
def interface():
    lead_top = LEAD["high"] + SLEEVE / 2
    return {
        "status": "Calculated and drawn. No coil has been wound or measured.",
        "frame": "mm. Coil axis at the origin, z = 0 at the underside of the bars and former, angles counter-clockwise from above. World Z of enclosure R43 = z + 93; its coil centre is at (0, 261)",
        "outer_diameter": {"winding_copper": round(2 * OUTER[1] + WIRE, 1), "former_rim": 2 * RIM[1], "over_lugs": 2 * LUG_END, "note": "over_lugs is the circle through the lug ends on the diagonals; the square box is 247"},
        "height_stack_z": {"bars": [0, 5], "former_roof": [5, ROOF], "winding": [ROOF, ROOF + WIRE], "comb_top": COMB_TOP, "rim_top": RIM_TOP, "centre_lead_top": lead_top, "glass_underside": GLASS_Z, "glass_top_and_pan": 17.0},
        "tallest_point": {"what": "the plastic teeth of the comb; the winding lies 0.2 lower and no lead is above it", "z": COMB_TOP, "above_winding_top": round(COMB_TOP - ROOF - WIRE, 2), "clear_to_glass": round(GLASS_Z - COMB_TOP, 2), "rule": "the glass needs its own support at z 13 or higher"},
        "mounting_holes": {"count": 4, "diameter": 3.4, "radius": LUG_R, "angles": list(LUGS), "lug_z": [0, 2], "lug_width": 12, "screw": "M3, nylon on the bench; the lug underside is flush with the bar undersides"},
        "lead_exits": {"outer_lead_J2": {"xy": list(J2), "winding_ends_at": [round(OUTER[1], 2), round((OUT_END + 180) % 360 - 180, 1)], "goes": "down just inside the rim", "hole_in_support": 12},
                       "centre_lead_J5": {"xy": list(J5), "goes": "leaves the winding at -42 degrees, down and back beside the hub, out under the winding between the -113 and -77 degree bars, down", "hole_in_support": 12},
                       "length_from_winding": {"outer": 300, "centre": 430, "source": "../enclosure/layout.py"}, "leave_when_winding": {"outer": 400, "centre": 600},
                       "smallest_bend_radius": 12},
        "ferrite_bars": {"count": BAR["n"], "size": [90, 15, 5], "radius": list(BAR["r"]), "angles": SPOKES, "material": "PC95 or similar MnZn, not verified until measured"},
        "sensor_pocket": {"pan_sensor_eye": {"bore": 2 * HUB[0], "keep_from_winding": 10, "note": "a sensor up to 32 mm across at z 6 or higher keeps 10 mm from the first turn"},
                          "winding_sensor": {"spoke": -41, "slot": SLOT, "wall_to_winding": 2.0, "glass_bead": "104GT-2"}},
        "no_metal_zone": {"radius": 158, "z": [-82, 17], "note": "The nearest metal the inductance study included (enclosure R43): seat ring at r 158, base at z -82. Closer metal is allowed only as solved in ../enclosure/stack_field.txt: the earthed flat shield 21 below the bars, and the heatsink beside the coil at 144"},
        "electrical": {"live": "all of it, including the ferrite bars and both leads", "coil_volts_rms_max": 393, "coil_volts_peak_max": 850, "winding_heat_max_W": 129, "ac_resistance_max_mohm": AC_MAX, "winding_limit_C": 130}}


# ---- pictures -----------------------------------------------------------------------------------------------------------
def render():
    import numpy as np, pyvista as pv
    pv.OFF_SCREEN = True

    def mesh(s, tol=0.1):
        v, t = s.tessellate(tol, 0.3)
        return pv.PolyData(np.array([tuple(p) for p in v]), np.hstack([[3, *q] for q in t]))

    def spiral(s, z=ROOF + WIRE / 2, a1=None):
        a = np.radians(np.linspace(start_angle() if s is INNER else s[2], a1 or s[3], 3000))          # the wire leaves the inner spiral where the lead's slot is
        r = s[0] + pitch(s) * (np.degrees(a) - s[2]) / 360
        return np.c_[r * np.cos(a), r * np.sin(a), np.full_like(a, z)]

    tube = lambda pts, d=WIRE: pv.lines_from_points(np.array(pts, float)).tube(radius=d / 2, n_sides=12)
    smooth = lambda pts: pv.Spline(np.array(pts, float), 200).points
    fm = mesh(former(clearance=0.3))
    J, B = jig(), bought()
    grey = {"board": "#d9b98c", "battens": "#c9a97c", "gate_bar": "#f4f4f4", "rod": "#888888", "nylon_bolt": "#eeeeee", "ferrite": "#3a3a3a", "felt": "#557755", "spool": "#9a9ab0"}
    link = [P(INNER[1], 75, 7.2), P(OUTER[0], 90, 7.2)]
    winding = [tube(spiral(INNER)), tube(spiral(OUTER)), tube(link)]

    def shot(name, items, cam, text, size=(1500, 1100)):
        p = pv.Plotter(off_screen=True, window_size=size)
        p.set_background("white")
        for m, c in items:
            p.add_mesh(m, color=c, smooth_shading=False)
        p.camera_position = cam
        p.add_text(text, font_size=11, color="black")
        p.screenshot(HERE / "renders" / name)
        p.close()
    jm = [(mesh(s), "#4f86c6" if k != "first_turn_ring" else "#e07b39") for k, s in J.items()]
    bm = [(mesh(s), grey[k]) for k, s in B.items()]
    lay = (118, 0, 7.2)
    feed = tube([lay, (118, 130, 10.5), (110, GATE_Y, 12.6), (25, SPOOL_Y, 30)])
    shot("jig.png", jm + bm + [(fm, "#e8dfc0"), (feed, "#b87333")] + [(w, "#b87333") for w in winding], [(620, -520, 520), (20, 250, 0), (0, 0, 1)],
         "Winding jig: blue and orange are printed, the rest is bought. Steel only at the gate screws and the spool rod")
    part = tube(spiral(INNER, a1=-95 + 360 * 3))
    shot("jig_start.png", jm[:3] + [(fm, "#e8dfc0"), (part, "#b87333"), (tube(centre_lead(0)[:44], SLEEVE), "#f2f2f2"), (mesh(Pos(*P(crossings(INNER, -77)[2], -77, 8.4)) * Rot(0, 0, 13) * tamper()), "#3a9d5d")],
         [(-150, -200, 210), (0, 0, 14), (0, 0, 1)], "Start: the wire comes up out of the lead's slot, first turn against the orange ring, fork straddling a comb")
    lead5 = centre_lead()
    lead2 = smooth([P(OUTER[1], OUT_END, 7.2), P(118.1, -98.5, 5.5), P(118.05, -95.2, 0), P(118.05, -94.6, -10), P(118.05, -94.4, -30)])
    shot("coil.png", [(fm, "#e8dfc0"), (mesh(B["ferrite"]), "#3a3a3a"), (tube(lead5, SLEEVE), "#f2f2f2"), (tube(lead2, 3.4), "#f2f2f2")] + [(w, "#b87333") for w in winding],
         [(-120, -330, 260), (0, -10, 0), (0, 0, 1)], "Finished coil: 14.47 + 7.46 turns, every notch full; both leads sleeved (white)")
    under = [(mesh(former()), "#e8dfc0"), (mesh(B["ferrite"]), "#3a3a3a"), (tube(spiral(INNER)), "#b87333"), (tube(centre_lead(12), SLEEVE), "#d03030")]
    shot("lead.png", under, [(-30, -110, -170), (0, -45, 0), (0, 1, 0)], "The centre lead's way, seen from below: slot beside the hub, past the short bar, through the block, down at J5")
    flat = []
    for i, (k, s) in enumerate(print_parts().items()):
        flat.append((mesh(s).translate(((i % 3) * 170 - 170 if k not in ("platter", "former_practice") else (-150 if k == "platter" else 150), 0 if k in ("platter", "former_practice") else -230 - 90 * (i // 3), 0)), "#4f86c6"))
    shot("printed_parts.png", flat, [(0, -760, 620), (0, -110, 0), (0, 0, 1)], "Printed parts as they lie on the bed")


def print_parts():
    """Each printed part, flat side down with its lowest point at z = 0."""
    d = {"platter": platter(), "former_practice": former(clearance=0.3), "first_turn_ring": first_turn_ring(), "pivot": pivot(), "gate_post_x2": gate_post(), "spool_cone_x2": cone(),
         "tamper": Rot(90, 0, 0) * tamper()}
    return {k: Pos(0, 0, -s.bounding_box().min.Z) * s for k, s in d.items()}


if __name__ == "__main__":
    for k, s in print_parts().items():
        assert len(s.solids()) == 1, (k, len(s.solids()))
        export_stl(s.solids()[0], str(HERE / f"print/{k}.stl"), tolerance=0.05, angular_tolerance=0.2)
    parts = {**jig(), "tamper": Pos(0, 200, Z_BOARD) * Rot(90, 0, 0) * tamper()}
    for k, s in parts.items():
        s.label = k
    export_step(Compound(children=[Compound(children=list(s.solids()), label=k) for k, s in parts.items()], label="winding_jig"), str(HERE / "step/jig.step"))
    export_step(former(), str(HERE / "step/former_g11.step"))
    (HERE / "interface.json").write_text(json.dumps(interface(), indent=1) + "\n")
    if "--render" in sys.argv:
        render()
