#!/usr/bin/env python3
"""The sprung pan sensor of record, S1: titanium cap on a cast silicone ring, two platinum chips, put in from below. Every part as a solid.
~/.local/share/temper/cadenv/bin/python sensor.py       writes step/ and stl/ (parts, jigs)       check.py tries it in the box
Own frame: axis Z, Z 0 = the glass's underside. Sizes in mm. Everything one may want to change is in the first block."""
import math, os
import build123d as bd
HERE = os.path.dirname(os.path.abspath(__file__))

T, TG, TC = .127, .08, .25                           # foil, cement, chip
FLAT, RC, ROLL = 4.0, 4.5, .3                        # cap: flat to here, its radius, how far the rim is rolled down
PROUD, STROKE = 1.0, 3.5
WEB = -10.2                                          # underside of the head's web round the stem: the stem stops against it
SHIM = .5                                            # rings of 0.127 polyimide film between head and shell, 4 for 4.0 glass; 2 for 3.8, 6 for 4.3
HOLE = 9.0                                           # the glass's hole, radius, least
BOND, RT = .6, .5                                    # ring: its top edge at the hole's wall under the glass's top; its thickness
OUT = 8.70                                           # ring's outer edge as glued
DIP = .7                                             # its middle is pressed down by this while the glue sets, cap level with the glass
DX = .27                                             # chips stand off by this, so that the pin is on the axis and clear of their lead beads
LEAD, SHORT, SPLAY = 1.8, 1.0, .3                    # length the chips' leads are cut to: Pt100's outer and Pt1000's inner one long, the other two short; the outer long one is bent out by this
CW, CT = .77, .45                                    # a 0.6 tube pressed flat grows to 0.69 wide at 0.45 thick, 0.77 at 0.30 (study/hand.py): drawn at its widest and its thickest
NEAR, FAR = .6, 1.44                                 # the crimps' middles along the leads. Neighbours never side by side
FILM = 3.55                                          # radius of the polyimide film under leads and crimps; the ring's glue begins at 3.6
EAR, POCKET, BEAD, NIP = -3.15, -5.4, 2.75, .3       # rim bead: its ear's top, floor of the pocket under it, the bead's length (pick 2.5 to 3.0), and how far its tip stands over the glass's underside before the glass presses it down
KEYH = 210                                           # degrees: a tongue on the head's foot goes into a notch in the shell, there and nowhere else
SLACK = 10.0                                         # wire laid up and down beside the spring: for taking the lid off, and for two new splices
PIN, DOME = .6, 1.5                                  # stem: radius of its pin, radius of the dome on its end
SPLICE = 4.0                                         # length of wire inside a splice
CABLE = 330.0                                        # degrees: toward the front once turned by the box's EYE_TURN
KEY = 60.0
SEAT = -27.7                                         # spring's lower end: 16.0 long at rest


def cyl(r, z0, z1, x=0, y=0): return bd.Pos(x, y, (z0 + z1) / 2) * bd.Cylinder(r, z1 - z0)
def ring(ro, ri, z0, z1): return cyl(ro, z0, z1) - cyl(ri, z0 - .01, z1 + .01)
def rbox(a, r0, r1, w, z0, z1): return bd.Rot(0, 0, a) * bd.Pos((r0 + r1) / 2, 0, (z0 + z1) / 2) * bd.Box(r1 - r0, w, z1 - z0)
def rev(p):
    if sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(p, p[1:] + p[:1])) < 0: p = p[::-1]
    return bd.revolve(bd.Plane.XZ * bd.Polygon(*p, align=None), axis=bd.Axis.Z)
def one(s): return max(s.solids(), key=lambda q: q.volume) if len(s.solids()) > 1 else s


def under(r, z):
    """height of the cap's underside at radius r, its top at z"""
    return z - T - (ROLL * (r - FLAT) / (RC - FLAT) if r > FLAT else 0)


def ring_path(z, zo, grow=1.0, n=16):
    """middle line of the ring's free part, cap's top at z: a parabola that keeps its length and hangs down"""
    dz = lambda top: (under(RC, top) - RT / 2 - .03) - (zo - RT / 2)
    span = OUT - RC - .05; c0 = math.hypot(span, dz(zo + BOND)); L = (c0 + 8 / 3 * DIP ** 2 / c0) * grow
    c = math.hypot(span, dz(z)); d = math.sqrt(max(3 / 8 * c * (L - c), 0))
    return [(RC + .05 + span * i / n, (under(RC, z) - RT / 2 - .03) - dz(z) * i / n - 4 * d * (i / n) * (1 - i / n)) for i in range(n + 1)], d, c / L - 1


def wire(h=0.):
    """the longest thin wire, cap at rest: from its joint through the window, down stem and spring, out by the lid's groove, slack, into its splice. Returns its corners, the way to the edge of the lid's spigot, and the length to cut"""
    zl = 5.0 + h - T - TG - TC - .125; zs = 5.0 + h - T - TG - TC - .5 - 4.0; c, s = math.cos(math.radians(CABLE)), math.sin(math.radians(CABLE)); f = lambda r, z: (r * c, r * s, z)
    p = [(DX + .8 + LEAD, .96 + SPLAY, zl), (0, 2.0, zs - 1.5), (0, .8, zs - 1.5), (0, .8, SEAT), f(3.4, -28.2), f(5.2, -28.0), f(5.2, -28.0 + SLACK / 2), f(5.2, -28.0), f(6.6, -27.3)]
    L = [math.dist(a, b) for a, b in zip(p, p[1:])]; return p, sum(L[:4]), sum(L) + SPLICE


def rubber(z, zo, grow=1.0):
    p, _, _ = ring_path(z, zo, grow)
    r0 = 3.6; top = [(r0, under(r0, z) - .03)] + [(r, q + RT / 2) for r, q in p]; low = [(r, q - RT / 2) for r, q in p][::-1] + [(r0, under(r0, z) - .03 - RT)]
    return rev(top + low)


SOFT = ("ring_RTV106", "bead_at_glass", "bead_at_rim", "lap_glue", "blanket", "lip_strip", "bead_pillow", "rim_bead_104GT2", "plate_washer")


def parts(p=0.0, tg=4.0, sink=0.0, hot=False):
    """p: pressed down from rest; tg: glass; sink: how far the glass's middle has gone down; hot: ring 210 K warmer"""
    z, h = tg + PROUD - p, tg - 4.0                  # top of the cap; how much higher the head sits (ring shims)
    q = {}
    q["cap_Ti2"] = rev([(0, z), (FLAT, z), (RC, z - ROLL), (RC - .036, z - ROLL - T), (FLAT - .02, z - T), (0, z - T)])
    zc = z - T - TG; zl = zc - TC - .125
    for n, y, d in (("Pt100", .66, .25), ("Pt1000", -.66, .20)):
        q["cement_" + n] = bd.Pos(DX, y, zc + TG / 2) * bd.Box(1.6, 1.2, TG)
        q["chip_" + n] = bd.Pos(DX, y, zc - TC / 2) * bd.Box(1.6, 1.2, TC) + bd.Pos(DX + .55, y, zc - TC - .175) * bd.Box(.5, 1.2, .35)
        s = DX + .8
        q["leads_" + n], q["joints_" + n] = [], []
        for e in (.3, -.3):
            far = e > 0; L, out = (LEAD if far else SHORT), (SPLAY if y + e > .9 else -SPLAY * SHORT / LEAD if y + e < -.9 else 0)
            v = bd.Vector(L, out, 0); lead = bd.Plane(origin=(s, y + e, zl), z_dir=v) * bd.Pos(0, 0, v.length / 2) * bd.Cylinder(d / 2, v.length)
            x = FAR if far else NEAR; at = bd.Pos(s + x, y + e + out * x / L, zl)
            q["leads_" + n].append(lead); q["joints_" + n].append(at * bd.Box(.7, CW, CT) - bd.Plane(origin=(s, y + e, zl), z_dir=v) * bd.Pos(0, 0, 1) * bd.Cylinder(d / 2 + .001, 4))
    q["film_under_leads"] = bd.Pos((DX + .85 + FILM) / 2, 0, z - T - .0125) * bd.Box(FILM - DX - .85, 7, .025) & cyl(FILM, z - 1, z)
    q["mica_bar"] = bd.Pos(0, 0, zc - TC - .25) * bd.Box(1.0, 2.5, .5)
    zt = zc - TC - .5; zs = zt - 4.0; zp = WEB + h - p                     # pin's end, shaft's top, piston's top
    dome = rev([(0, zt)] + [(PIN * i / 8, zt - DOME + math.sqrt(DOME ** 2 - (PIN * i / 8) ** 2)) for i in range(1, 9)] + [(PIN, zs - .1), (0, zs - .1)])
    stem = dome + cyl(2.0, zp - .1, zs) + cyl(4.0, zp - 1.5, zp) + ring(4.0, 3.25, zp - 8.5, zp - 1.4) - cyl(1.3, zp - 2, zs - .8)
    for a in (90, 270):
        stem -= rbox(a, .9, 2.3, .8, zs - 2.2, zs - .8)                            # windows: the wires go in from the side
    q["stem_PEEK"] = stem                                                         # one 8 mm rod: turned down with a file in a drill, two bores, two windows
    zo = tg - sink - BOND; grow = 1 + 2.7e-4 * 210 if hot else 1.0
    q["ring_RTV106"] = rubber(z, zo, grow)
    q["bead_at_glass"] = rev([(OUT, zo + .05), (HOLE - .01, zo + .1), (HOLE - .01, zo - .9), (8.35, zo - .9), (OUT, zo - .52)]) - q["ring_RTV106"]
    pm = ring_path(z, zo, grow)[0][4]
    q["bead_at_rim"] = rev([(RC, under(RC, z) - .03), (pm[0], pm[1] + RT / 2 - .02), (pm[0], pm[1] + RT / 2), (RC, z - ROLL)]) - q["ring_RTV106"] - q["cap_Ti2"]
    q["blanket"] = ring(7.9, 3.5, -5.88 + h, 1.4 + h) + ring(4.4, 3.5, 1.3 + h, 2.5 + h)
    q["lip_strip"] = rev([(14.0, -5.5 + h), (14.5, -5.5 + h), (14.5, -4.0 + h), (15.6, -sink - .2), (15.1, -sink - .2), (14.0, -4.0 + h)]) - bd.Pos(0, 15.3, -2.5) * bd.Box(4.4, 5, 8)
    head = ring(14.0, 12.0, -13.4, -4.0) + ring(13.0, 2.15, -8.4, -5.9) + ring(5.9, 4.15, -13.4, WEB + .1) + ring(5.9, 2.15, WEB, -8.3) + ring(3.4, 2.15, -6.0, -5.4)
    for a in (30, 150, 270):
        head -= cyl(1.75, -9, -5, 10.1 * math.cos(math.radians(a)), 10.1 * math.sin(math.radians(a)))        # what gets past the ring falls through here, clear of the shell's lower collar
    head += rbox(90, 13.0, 16.8, 3.6, -9.4, EAR) - cyl(13.0, -20, 0) - cyl(.5, -10, -3, 0, 15.0)            # ear for the rim bead: up to 220 C there, so PEEK, not the shell's nylon
    head -= cyl(.9, POCKET, 0, 0, 15.0)                                            # room under the bead: it is pushed down by the glass, 2 in a drop, and must not meet hard plastic
    head += rbox(KEYH, 13.5, 15.3, 3.0, -13.4, -11.2)                              # its tongue: the drains cannot be turned shut
    q["head_PEEK"] = bd.Pos(0, 0, h) * head
    zj = -13.4 - SHIM                                                              # the shell's seat
    q["ring_shims"] = ring(13.9, 12.1, zj, -13.4 + h)
    s = ring(14.0, 12.0, -18.6, zj) + ring(18.9, 14.15, -16.7, -9.8) + ring(23.5, 13.0, -18.6, -16.6) + ring(12.5, 7.5, -18.6, -17.4) + ring(8.0, 4.15, -21.5, zj) + ring(7.7, 6.15, zj - .1, -11.6) + ring(8.0, 7.0, -24.0, -21.5) + ring(9.2, 7.0, -30.0, -23.6)
    for a in (0, 120, 240):
        s += rbox(a, 17.9, 21.3, 8.0, -12.95, -9.8)                                # rests on the jet plate
        s -= rbox(a + 30, 8.6, 11.9, 4.0, -19, -17)                                # drain, onto the earthed shield's cover
    s -= rbox(KEYH, 13.95, 15.7, 3.6, zj, -9.7)                                    # notch for the head's tongue
    s -= cyl(.6, -20.0, -9.0, 0, 15.0)                                             # the rim bead's two wires go down here
    s -= rbox(KEY, 19.0, 21.8, 8.9, -19, -16)                                      # slot for the key
    k = math.radians(KEY); s -= cyl(1.05, -18.7, -11.2, 16.4 * math.cos(k), 16.4 * math.sin(k))              # its screw: M2.5 nylon cuts its own thread in the print
    s += rbox(CABLE, 8.8, 14.9, 6.0, -30.0, -28.6)                                 # tongue: the copper cable is tied to it, past the splices
    for y in (-2.4, 2.4):
        s -= bd.Rot(0, 0, CABLE) * bd.Pos(13.2, y * 1.05, -29) * bd.Box(1.8, .9, 4)
    s -= rbox(CABLE, 6.0, 9.3, 5.0, -28.6, -25.4)
    for a in (KEY, KEY + 180):                                                     # lid: two tabs go up here, then 40 degrees round
        s -= rbox(a, 6.5, 8.3, 3.4, -30.1, -27.6)
        s -= (ring(8.3, 6.9, -29.1, -27.6) & bd.Pos(0, 0, -28.4) * bd.extrude(bd.Polygon((0, 0), *[(14 * math.cos(math.radians(a - 14 + 10 * i)), 14 * math.sin(math.radians(a - 14 + 10 * i))) for i in range(8)], align=None), 2, both=True))
    q["shell_PA12"] = s
    q["key_PA12"] = rbox(KEY, 19.2, 21.5, 8.4, -18.7, -13.4) + rbox(KEY, 14.6, 23.0, 12.0, -20.2, -18.6) - cyl(1.35, -21, -18, 16.4 * math.cos(k), 16.4 * math.sin(k))
    q["key_screw"] = cyl(1.25, -20.2, -12.2, 16.4 * math.cos(k), 16.4 * math.sin(k)) + cyl(2.4, -21.7, -20.2, 16.4 * math.cos(k), 16.4 * math.sin(k)) & cyl(40, -40, 0)
    lid = cyl(6.8, -30.0, -28.4) + cyl(3.3, -28.5, SEAT) + ring(2.5, 1.5, SEAT - .1, SEAT + 1)
    for a in (KEY + 40, KEY + 220):
        lid += rbox(a, 6.0, 8.05, 3.0, -29.05, -28.1) - cyl(5.8, -31, -20)
    q["lid_PA12"] = lid - rbox(CABLE, 0, 7.5, 2.0, -29.4, -26) - rbox(0, -5, 5, 1.2, -31, -29.2)        # the wires' way under the spring; a slot for a coin
    q["spring"] = ring(3.05, 2.64, SEAT, zp - 1.5)
    q["plate_washer"] = ring(23.4, 22.0, -16.6, -16.2)
    tip = min(-sink, NIP)                                                          # the glass presses it down, unless it was set too low
    q["bead_pillow"] = bd.Pos(0, 15.0, 0) * ring(1.5, .69, EAR + h, tip - .5) - cyl(14.02, -4, 0)
    q["rim_bead_104GT2"] = cyl(.68, tip - BEAD, tip, 0, 15.0)
    q["wires_slack"] = rbox(CABLE, 4.4, 6.0, 3.0, -28.0, -22.8)                    # six thin wires, 5 up and 5 down
    q["splices"] = rbox(CABLE, 6.6, 12.0, 4.0, -28.2, -26.4)                       # out of the spring, at 85 C: common solder will do; in PTFE sleeves
    q["cable"] = rbox(CABLE, 12.0, 14.9, 4.0, -28.2, -26.6)
    if p > 3.2 and not sink:
        del q["bead_at_glass"], q["bead_at_rim"]                                  # pulled out of shape there: not drawn
    return {n: bd.Compound(children=s) if isinstance(s, list) else s for n, s in q.items()}


# ---------------------------------------------------------------- jigs, printed at home in PLA
PINTOP, NOSE = 10.0, 9.8                             # cap form: end of its steel pin, 0.34 over the cone at the cap's edge; lower edge of the collar's bore, under the disc that lies on the pin
def jigs():
    q = {}
    # 1 cap form: an 8.0 ground steel pin, 15 to 21 long, both ends flat, is glued into it with its end at PINTOP. `pin_gauge` sets that depth: gauge on the table, form upside down on it,
    #   pin dropped in from behind until it stands on the gauge's boss, glue at the back. Then the disc lies on the pin with the collar's nose round it: the nose's cone sits in the form's cone, which
    #   centres it without play, and reaches below the disc. Presser on, collar up, and the rim is rubbed down onto the cone round the pin
    q["cap_form"] = rev([(4.05, -12), (15, -12), (15, 12), (8, 12), (6.5, 9.4), (4.933, 9.4), (4.05, 9.93)])
    q["pin_gauge"] = cyl(15, 12, 15) + cyl(3.6, PINTOP, 12.1)                      # drawn as it sits on the form; printed the other way up
    q["cap_collar"] = rev([(4.55, NOSE), (5.0, NOSE - .15), (6.5 + (NOSE - .15 - 9.4) * 1.5 / 2.6, NOSE - .15), (8, 12), (8, 18), (4.55, 18)])
    q["cap_presser"] = cyl(3.95, 0, 4) + cyl(4.45, 4, 24) + cyl(10, 24, 30)         # the thin end holds the foil's middle down on the pin while the rim is rubbed; the thick part keeps it on the axis in the collar
    # 2 chip jig: foil face down on glass, inside the collar; the window takes both chips
    s = cyl(12, 0, 3) - rev([(0, -1), (4.65, -1), (4.65, .45), (4.3, .75), (0, .75)])
    q["chip_jig"] = s - bd.Pos(DX + 2.2, 0, 1.5) * bd.Box(6.1, 2.62, 9) - bd.Pos(3.3, 0, 1.5) * bd.Box(4.1, 3.7, 9) - bd.Pos(9, 0, 3) * bd.Box(8, 3.7, 2)
    q["chip_weight"] = bd.Pos(0, 0, 3) * bd.Box(1.45, 2.4, 6) + cyl(9, 6, 9) + ring(9, 7.5, 9, 14)         # stands on the mica bar; 100 g of coins or nuts in its cup
    # 3 casting frame: lies on PTFE film on glass; filled and struck off level, open to the air
    s = bd.Box(140, 132, .5)
    for x in (-33, 33):
        for y in (-31, 31): s -= bd.Pos(x, y) * bd.Box(60, 56, 2)
    q["cast_frame"] = s                                                            # each window: ten strips 6 x 50, or six rings
    # 4 lap jig: the cap lies in it face down, the ring over it, both on one axis; the presser bends the ring onto the rolled rim
    q["lap_jig"] = cyl(14, -4, 3) - cyl(9.15, T + ROLL, 5) - cyl(4.65, 0, 5)
    q["lap_presser"] = rev([(3.45, T + RT + .1), (4.0, T + RT + .1), (4.6, T + RT + ROLL + .15), (5.0, T + RT + ROLL + .15), (5.0, 9), (10, 9), (10, 13), (3.45, 13)])
    # 4b the cap with its ring, turned face up, chips hanging free: only now can the step round the rim be reached and filled
    q["fillet_stand"] = cyl(14, 0, 9) - cyl(9.15, 8.4, 10) - cyl(5.6, -1, 10) - rbox(0, 0, 20, 3, -1, 3)
    # 5 gluing the ring into the hole. The locator's plug finds the hole; three stop blocks are taped against its outer ring; then the glue jig takes its place, is taped down, and the glass is turned face DOWN:
    #   the jig is now the floor of a well. Cap and ring are laid in from above, which is the sensor's underside: cap level with the glass, ring's middle dented by DIP, its edge on the shoulder, held there by the keeper
    arms = lambda: sum((rbox(a, 6.5, 32, 6.0, 0, 5) for a in (0, 120, 240)), ring(32, 27, 0, 5))
    q["locator"] = arms() + cyl(8.9, -3, 5) - cyl(4, -4, 6)
    d = -(BOND + ROLL + T) / 2 - .03 - DIP
    q["glue_jig"] = arms() + cyl(8.85, 0, 5) + ring(8.75, 8.45, -BOND + .02, .1) + rev([(6.1, .1), (6.1, d + .15), (6.6, d), (7.1, d + .15), (7.1, .1)]) - cyl(2.5, -1, 6) + sum((rbox(a, 4.7, 6.2, 1.6, -.22, .1) for a in (60, 180, 300)), ring(5.0, 4.75, 0, .1))
    q["ring_keeper"] = rev([(8.6, 0), (8.6, 14), (13, 14), (13, 17), (7.6, 17), (7.6, 1.2), (8.2, .5)]) + sum((rbox(a, 8.4, 8.85, 1.5, 1.8, 4) for a in (60, 180, 300)), rbox(0, 8.4, 8.85, 1.5, 1.8, 4))
    q["stop_block"] = bd.Pos(37, 0, 4) * bd.Box(10, 16, 8) - cyl(32.05, -1, 9)
    # 6 bench plate, in printed nylon as the shell: the jet plate's eye, and four steel M5 screws that carry a drilled 120 x 120 plate 13.0 over it
    s = bd.Pos(0, 0, -14.6) * bd.Box(126, 126, 3.2) - cyl(19.2, -20, -10)
    for a in (60, 180, 300): s -= rbox(a, 17.9, 21.9, 9, -20, -10)
    for x in (-52, 52):
        for y in (-52, 52): s -= cyl(2.65, -20, -10, x, y)
    q["bench_plate"] = s
    q["shim_template"] = ring(13.9, 12.1, 0, 2)                                    # knife round it: rings of 0.127 polyimide film. Powder printing cannot make them that thin
    # 6b centring plug: goes up through the jet plate's eye into the glass's hole when the glass is glued for good, so that the two are on one axis. Hollow: cap, ring and wires are already in the hole
    q["centre_plug"] = cyl(19.05, -18, -12.5) + cyl(21.5, -20, -18) + cyl(12, -13, -4) + cyl(8.85, -4.1, 1.3) - cyl(7.5, -21, 2)
    # 7 leak cup: glued on the glass round the hole, holds 25 mm of water
    q["leak_cup"] = ring(30, 28, 0, 30) + ring(34, 28, 0, 2)
    # 8 push guide, rig stage 1a: taped under the plate, its plug in the 18 mm hole. It keeps the 8 mm dowel on the hole's axis, so that marks the dowel leaves on the cap tell where the cap went: the plate is the reference, not the cap.
    #   Z 0 = the plate's underside. A nail through the dowel runs in the slot, whose top end sets the cap's rest height; the spring stands on a second nail, in one of six pairs of holes for the force
    s = ring(8.9, 7.9, -.1, 1.5) + ring(22, 4.1, -4, 0) + ring(7.5, 4.1, -54, -3.9)
    s -= rbox(0, -9, 9, 2.2, -22, -14)
    for i in range(6): s -= bd.Pos(0, 0, -33 - 3.5 * i) * bd.Rot(0, 90, 0) * bd.Cylinder(1.1, 30)
    q["push_guide"] = s
    return q


PRINTED = ("shell_PA12", "key_PA12", "lid_PA12")
if __name__ == "__main__":
    for d in ("step", "stl"):
        os.makedirs(os.path.join(HERE, d), exist_ok=True)
    q = parts()
    for n, s in q.items():
        if n.startswith(("cable", "splices", "wires")): continue
        s = s.solids()[0] if len(s.solids()) == 1 else s
        bd.export_step(s, f"{HERE}/step/{n}.step")
        if n in PRINTED: bd.export_stl(s, f"{HERE}/stl/{n}.stl", tolerance=.02, angular_tolerance=.15)
    bd.export_step(bd.Compound(children=[x for s in q.values() for x in s.solids()]), HERE + "/step/assembly.step")
    for n, s in jigs().items():
        k = len(s.solids()); print(f"{n:16s} {k} piece, {s.volume / 1000:.1f} cm3", "" if k == 1 and s.is_valid else "  <-- LOOK")
        bd.export_stl(s, f"{HERE}/stl/jig_{n}.stl", tolerance=.02, angular_tolerance=.15); bd.export_step(s, f"{HERE}/step/jig_{n}.step")
    for n, s in q.items(): print(f"{n:18s} {len(s.solids())} piece, {s.volume:.2f} mm3", "" if s.is_valid else " NOT VALID")
