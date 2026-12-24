#!/usr/bin/env python3
"""The cooker box in 3D: every custom part, the boards and the bought parts, in place. Run with ~/.local/share/temper/cadenv/bin/python:
box.py            checks every pair for overlap, then writes print/*.stl, step/*.step and box.step
box.py --check    checks only and compares the volumes in print/volumes.json
box.py --break    moves one part and must fail
Flat parts are read back from cut/*.dxf, so what is checked is what would be cut. Boards come from board3d/*.brep (board3d.py says how).
World axes for the files: X = left to right (layout.py's y), Y = front to rear (its x), Z up."""
import json, math, os, sys
sys.dont_write_bytecode = True
import build123d as bd
import ezdxf
import dims as D
import machined
from dims import F, AX, AY, X0, X1, Y0, Y1, W, OUT, DZ, DT, TOP, PLATE

HERE = os.path.dirname(os.path.abspath(__file__))
CHECK, BREAK = "--check" in sys.argv, "--break" in sys.argv


def B(x0, x1, y0, y1, z0, z1):
    return bd.Pos((y0 + y1) / 2, (x0 + x1) / 2, (z0 + z1) / 2) * bd.Box(y1 - y0, x1 - x0, z1 - z0)


def C(x, y, z0, z1, r, r2=None):
    c = bd.Cylinder(r, z1 - z0) if r2 is None else bd.Cone(r, r2, z1 - z0)
    return bd.Pos(y, x, (z0 + z1) / 2) * c


def Cx(y, z, x0, x1, r):                            # axis front to rear
    return bd.Pos(y, (x0 + x1) / 2, z) * bd.Rot(90, 0, 0) * bd.Cylinder(r, x1 - x0)


def Cy(x, z, y0, y1, r):                            # axis left to right
    return bd.Pos((y0 + y1) / 2, x, z) * bd.Rot(0, 90, 0) * bd.Cylinder(r, y1 - y0)


def prism(pts, z0, z1):                             # pts in (x, y)
    return bd.extrude(bd.Pos(0, 0, z0) * bd.make_face(bd.Polyline(*[(y, x) for x, y in pts], close=True)), z1 - z0)


def wallpath(pts, t, z0, z1):
    """An upright wall of thickness t along a line of points."""
    from shapely.geometry import LineString
    q = list(LineString(pts).buffer(t / 2, cap_style="flat", join_style="mitre").exterior.coords)[:-1]
    return prism(q, z0, z1)


def fuse(parts):
    s = parts[0]
    return s.fuse(*parts[1:]).clean() if len(parts) > 1 else s


def flat(name, z0, t):
    """A part from its cutting file."""
    msp = ezdxf.readfile(os.path.join(HERE, "cut", name + ".dxf")).modelspace()
    loops, holes = [], []
    for e in msp:
        if e.dxf.layer != "CUT":
            continue
        if e.dxftype() == "LWPOLYLINE":
            loops.append([(-p[1], p[0]) for p in e.get_points()])
        elif e.dxftype() == "CIRCLE":
            holes.append((-e.dxf.center.y, e.dxf.center.x, e.dxf.radius))
    size = lambda q: abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(q, q[1:] + q[:1])))
    loops.sort(key=size, reverse=True)
    face = bd.make_face(bd.Polyline(*loops[0], close=True))
    cut = [bd.make_face(bd.Polyline(*q, close=True)) for q in loops[1:]] + [bd.Pos(x, y) * bd.Circle(r) for x, y, r in holes]
    if cut:
        face = face.cut(*[c.face() for c in cut])
    return bd.extrude(bd.Pos(0, 0, z0) * face, t)


SLOT, SLAT, TILT, POST, STEP = 3.0, 1.0, 20.0, 1.2, 46.0
PITCH = (SLOT + SLAT) / math.cos(math.radians(TILT))


def grille(side, a0, a1, z0, z1):
    """What fills a grille's opening: slats that fall to the outside, and thin posts. side: front, rear, left, right."""
    n = max(1, round((a1 - a0) / STEP))
    out = []
    m = math.ceil((z1 - z0) / PITCH - 0.02)          # even steps, so no sliver is left at either end; the end slats run into the wall
    for i in range(m + 1):
        s = bd.Box(a1 - a0 + 2, W + 6, SLAT)
        if i in (0, m):
            s = bd.Pos(0, 0, -2 if i == 0 else 2) * bd.Box(a1 - a0 + 2, W + 6, SLAT + 4)
        out.append((z0 + i * (z1 - z0) / m, s))
    ang = {"front": TILT, "rear": -TILT, "left": TILT, "right": -TILT}[side]
    c = {"front": X0 - W / 2, "rear": X1 + W / 2, "left": Y0 - W / 2, "right": Y1 + W / 2}[side]
    m = (a0 + a1) / 2
    if side in ("front", "rear"):
        slats = [bd.Pos(m, c, z) * bd.Rot(ang, 0, 0) * s for z, s in out]
        box = B(c - W / 2, c + W / 2, a0, a1, z0, z1)
        posts = [B(c - W / 2, c + W / 2, a0 + (a1 - a0) * k / n - POST / 2, a0 + (a1 - a0) * k / n + POST / 2, z0, z1) for k in range(1, n)]
    else:
        slats = [bd.Pos(c, m, z) * bd.Rot(0, -ang, 0) * bd.Rot(0, 0, 90) * s for z, s in out]
        box = B(a0, a1, c - W / 2, c + W / 2, z0, z1)
        posts = [B(a0 + (a1 - a0) * k / n - POST / 2, a0 + (a1 - a0) * k / n + POST / 2, c - W / 2, c + W / 2, z0, z1) for k in range(1, n)]
    body = bd.Compound([q for s in slats for q in (s & box).solids()])
    return [q for q in body.solids()] + posts, box


def openness(a0, a1, z0, z1):
    n = max(1, round((a1 - a0) / STEP))
    return SLOT / PITCH * (1 - (n - 1) * POST / (a1 - a0)) * 1.0


G = F["GRILLES"]
VENTS = {"front": [G["front grille (board fans in)"][2:], G["front grille (heatsink fan in)"][2:]],
         "rear": [G["rear grille (board out)"][2:], G["rear grille (coil out)"][2:]],
         "left": [(*G[k][:2], *G[k][4:]) for k in ("left grille (heatsink out)", "left grille (board out)", "left grille (coil out)")], "right": []}
RET, R = 22.0, 8.0                                  # front wall's returns; outer corner radius
JOIN = X0 + RET - W                                 # x where the side walls begin
LAP = 10.0


def insert(x, y, z, up):
    """Hole for an M4 brass insert, 5.6 x 8."""
    return C(x, y, z, z + 8.5, 2.8) if up else C(x, y, z - 8.5, z, 2.8)


def walls():
    x0, x1, y0, y1 = OUT
    shell = bd.extrude(bd.Pos((y0 + y1) / 2, (x0 + x1) / 2, 0) * bd.RectangleRounded(y1 - y0, x1 - x0, R), DZ) - B(X0, X1, Y0, Y1, -1, DZ + 1)
    rear_at = X1 - 6.0                              # the rear wall takes the corners from here
    block = bd.extrude(bd.Pos((y0 + y1) / 2, (x0 + x1) / 2, 0) * bd.RectangleRounded(y1 - y0, x1 - x0, R), DZ)
    pieces = {"front": shell & B(x0, JOIN, y0, y1, 0, DZ), "rear": shell & B(rear_at, x1, y0, y1, 0, DZ)}
    for side, (a, b) in {"left": (y0, Y0), "right": (Y1, y1)}.items():
        pieces[side] = shell & B(JOIN + 0.15, rear_at - 0.15, a, b, 0, DZ)
    # lap joints: the inner half of the front and rear walls goes on behind the side walls
    for side, (i0, i1) in {"left": (Y0 - W / 2, Y0), "right": (Y1, Y1 + W / 2)}.items():
        t0, t1 = (i0 + 0.1, i1) if side == "left" else (i0, i1 - 0.1)
        pieces["front"] = fuse([pieces["front"].solid(), B(JOIN - 1, JOIN + LAP, t0, t1, 0, DZ)])
        pieces["rear"] = fuse([pieces["rear"].solid(), B(rear_at - LAP, rear_at + 1, t0, t1, 0, DZ)])
        pieces[side] = pieces[side] - B(JOIN - 1, JOIN + LAP + 0.2, i0, i1, -1, DZ + 1) - B(rear_at - LAP - 0.2, rear_at + 1, i0, i1, -1, DZ + 1)
    adds = {k: [] for k in pieces}; cuts = {k: [] for k in pieces}
    for side, vents in VENTS.items():
        for v in vents:
            body, box = grille(side, *v)
            cuts[side].append(box); adds[side] += body
    where = lambda x, y: "front" if x < JOIN else "rear" if x > rear_at else "left" if y < 100 else "right"
    late = {k: [] for k in pieces}
    for x, y in D.DECK_SCREWS:
        s = where(x, y)
        bx = [x - 5.5, x + 5.5, y - 5.5, y + 5.5]
        if s == "front": bx[0] = X0 - 0.5
        if s == "rear": bx[1] = X1 + 0.5
        if y < Y0 + 10: bx[2] = Y0 - 0.5 if s != "front" else Y0 - 0.5
        if y > Y1 - 10: bx[3] = Y1 + 0.5
        if s == "front": bx[1] = -68.7
        if s == "rear": bx[0] = 300.8
        if s == "left": bx[2] = y0
        adds[s].append(B(*bx, DZ - 9.6, DZ) & block); late[s].append(insert(x, y, DZ, False))
    for x, y in D.WALL_FEET:
        s = where(x, y)
        bx = [x - 5.5, x + 5.5, y - 5.5, y + 5.5]
        if s == "front": bx[0], bx[1] = x0, -68.7     # right through the wall: a grille has no skin left over behind it
        if s == "rear": bx[0], bx[1] = 300.8, x1
        if y < Y0 + 10: bx[2] = Y0 - 0.5 if s != "left" else y0
        if y > Y1 - 10: bx[3] = Y1 + 0.5
        h = 12.0 if y < Y0 + 10 and s == "left" else 16.0 if s == "front" else 14.0
        adds[s].append(B(*bx, 0, h) & block); late[s].append(insert(x, y, 0, True))
    # ledge that carries the tray's right edge; a fin between the heatsink's outlet and the board's; a ledge under the coil air's duct
    for a, b in ((-24, 48), (72, 200)):              # it leaves room for the jack
        adds["right"].append(prism_y(a, b, [(Y1 + 0.5, 54), (Y1 + 0.5, 62), (285, 62), (285, 60)]))
    adds["left"].append(B(204, 206, Y0 - W + 0.01, -38.5, 0, 82))
    adds["left"].append(prism_y(140, 252, [(Y0 - 0.5, 83.2), (Y0 - 0.5, 85.9), (Y0 + 3, 85.9)]))
    iy, iz = D.INLET_YZ
    cuts["rear"] += [bd.Pos(iy, X1 + W / 2, iz) * bd.Rot(90, 0, 0) * bd.extrude(bd.RectangleRounded(32.5, 24.5, 3), W, both=True)]
    cuts["rear"] += [Cx(iy + s * 21, iz, X1 - 1, OUT[1] + 1, 1.75) for s in (-1, 1)]
    cuts["right"].append(Cy(*D.JACK_XZ, Y1 - 1, OUT[3] + 1, 5.75))
    cuts["left"].append(B(HS[0] - 2, HS[1] + 2, Y0 - F["RECESS"], Y0 + 1, HS[4] - 2, HS[5] - 6))
    py, pz = D.PROBE_YZ
    cuts["front"].append(Cx(py, pz, X0 - W - 1, X0 + 1, 3.2))
    out = {}
    for k, s in pieces.items():
        s = s.solid() if hasattr(s, "solid") and len(s.solids()) == 1 else s
        if cuts[k]:
            s = s.cut(*cuts[k])
        s = bd.Solid(s.solid().wrapped) if len(s.solids()) == 1 else s
        s = s.fuse(*adds[k])
        out["wall_" + k] = s.cut(*late[k]) if late[k] else s
    return out


def prism_y(x0, x1, yz):
    """A bar along x with the profile yz."""
    f = bd.make_face(bd.Polyline(*[(y, x0, z) for y, z in yz], close=True))
    return bd.extrude(f, x1 - x0, dir=(0, 1, 0))


def deck():
    s = flat("deck", DZ, DT)
    x0, x1, y0, y1 = D.LENS
    s -= B(x0, x1, y0, y1, TOP - D.LENS_T - 0.2, TOP + 1)
    x0, x1, y0, y1 = D.TAB_POCKET
    s -= B(x0, x1, y0, y1, DZ - 1, TOP - D.WEB)
    for x, y in D.DECK_SCREWS:
        s -= C(x, y, TOP - 2.4, TOP + 0.01, 2.25, 4.6)
    for x, y in D.HANG:
        s -= C(x, y, DZ - 0.1, DZ + 5, 1.65)
    for x, y in [q[:2] for q in D.UI_POSTS] + D.TAB_SCREWS:
        s -= C(x, y, DZ - 0.1, DZ + 5, 1.25)
    return s


def rail(right, rear):
    """Raised edge on the deck, one quarter; the gap between the right-hand two is the overflow."""
    x0, x1, y0, y1 = OUT
    t, tr = 5.5, 3.0
    outer = bd.extrude(bd.Pos((y0 + y1) / 2, (x0 + x1) / 2, TOP) * bd.RectangleRounded(y1 - y0, x1 - x0, R), F["RAIL"])
    inner = bd.extrude(bd.Pos((y0 + t + y1 - tr) / 2, (x0 + x1) / 2, TOP) * bd.RectangleRounded(y1 - tr - y0 - t, x1 - x0 - 2 * t, 5), F["RAIL"])
    s = outer - inner
    m = AY
    s = s & (B(x0, x1, m + 0.1, y1, TOP, TOP + 9) if right else B(x0, x1, y0, m - 0.1, TOP, TOP + 9))
    s = s - bd.Compound([C(*q, TOP - 1, TOP + 9, 5.0) for q in D.DECK_SCREWS])      # scallops: the screws come out with the rail on
    a, b = D.NOTCH_RAIL if right else (109.9, 110.1)
    return s & (B(b, x1, y0, y1, TOP, TOP + 9) if rear else B(x0, a, y0, y1, TOP, TOP + 9))


BF = [F["BOX"][f"board fan {i}"] for i in (1, 2, 3)]
HF = F["BOX"]["heatsink fan"]
HS = F["HEATSINK"]


def fan(b, r, pitch, hole):
    x0, x1, y0, y1, z0, z1 = b
    cy, cz = (y0 + y1) / 2, (z0 + z1) / 2
    s = B(*b) - Cx(cy, cz, x0 - 1, x1 + 1, r) + Cx(cy, cz, x0 + 6, x1 - 6, r * 0.5)
    s += B(x0 + 6, x0 + 9, cy - r - 0.5, cy + r + 0.5, cz - 3, cz + 3) + B(x0 + 6, x0 + 9, cy - 3, cy + 3, cz - r - 0.5, cz + r + 0.5)
    return s.cut(*[Cx(cy + a * pitch / 2, cz + b_ * pitch / 2, x0 - 1, x1 + 1, hole) for a in (-1, 1) for b_ in (-1, 1)])


def hood():
    """From the heatsink's fan to its fins. Its right side is also the left side of the board fans' duct."""
    x0, x1 = HF[1], HS[0] - 0.5
    y0, y1, z0, z1 = HF[2:]
    t = 2.0
    sec = lambda x, a: bd.Plane((0, x, 0), x_dir=(1, 0, 0), z_dir=(0, -1, 0)) * bd.make_face(bd.Polyline(*[(y, z) for y, z in a], close=True))
    # plane with z_dir -Y: local x = X, local y = Z
    fanin = [(y0 + 1.5, z0 + 1.5), (y1 - 1.5, z0 + 1.5), (y1 - 1.5, z1 - 1.5), (y0 + 1.5, z1 - 1.5)]
    sinkin = [(-63.5, 16.5), (-5.0, 16.5), (-5.0, 92.5), (-63.5, 92.5)]
    grow = lambda a, d: [(y + (d if y > -30 else -d), z + (d if z > 50 else -d)) for y, z in a]
    clip = lambda a: [(max(y, -65.5), min(z, 95.5)) for y, z in a]
    outer = bd.loft([sec(x0 + 3, clip(grow(fanin, t))), sec(x1, clip(grow(sinkin, t)))])
    inner = bd.loft([sec(x0 + 3, fanin), sec(x1, sinkin)])
    flange = B(x0, x0 + 3, y0, y1, z0, z1)
    lid = prism([(x0, 20.1), (x0 + 2.8, 20.1), (x0 + 2.8, 21.5), (x1, 21.5), (x1, -4), (x0, 15)], 59.8, 61.6)     # closes the corner the lining leaves open here
    s = flange + outer + lid - inner - Cx((y0 + y1) / 2, (z0 + z1) / 2, x0 - 1, x0 + 3, 38.5)
    s = s - B(x0, x0 + 3.01, y0 + 6, y1 - 6, z0 + 6, z1 - 6) if False else s
    cy, cz = (y0 + y1) / 2, (z0 + z1) / 2
    return s.cut(*[Cx(cy + a * 35.75, cz + b * 35.75, x0 - 1, x0 + 8, 2.25) for a in (-1, 1) for b in (-1, 1)])


def duct():
    """Holds the three board fans; a bar and three flaps of film behind each."""
    x0 = BF[0][1]
    s = [B(x0, x0 + 2.5, 20.3, 206.4, 0, 61.5)]
    for b in BF:
        cy, cz = (b[2] + b[3]) / 2, (b[4] + b[5]) / 2
        s[0] = s[0] - B(x0 - 1, x0 + 3, cy - 27.0, cy + 27.0, cz - 27.0, cz + 27.0) + (B(x0, x0 + 2.5, cy - 30, cy + 30, 1, 61.5) - Cx(cy, cz, x0 - 1, x0 + 3, 28.5))
        s[0] = s[0].cut(*[Cx(cy + p * 25, cz + q * 25, x0 - 1, x0 + 3, 2.2) for p in (-1, 1) for q in (-1, 1)])
        for z in (cz + 9.5, cz - 9.5):
            s.append(B(x0, x0 + 2.5, cy - 29, cy + 29, z - 0.8, z + 0.8))
    for x, y, who in D.FLOOR:
        if who == "duct":
            s.append(B(x0, x + 5, y - 5, y + 5, 0, 8))
    r = fuse(s)
    return r.cut(*[C(x, y, -1, 7, 2.0) for x, y, who in D.FLOOR if who == "duct"])


def dam():
    """Keeps the board's air and the heatsink's apart: under the heatsink's edge, round its rear end and along the board's left side."""
    low = wallpath([(-27, 19.3), (-11.5, -2.8), (125.8, -2.8)], 1.6, 0, 13.8)
    s = [low, B(125, 126.6, -38.6, -1.4, 0, 61.5), B(125, 203.8, -38.6, -37.2, 0, 61.5)]
    for x, y, who in D.FLOOR:
        if who == "dam":
            s.append(B(x - 5, x + 5, min(y, -38) - 5 if y < -20 else y - 5, -2.8 if y > -20 else -37.9, 0, 8))
    return fuse(s).cut(*[C(x, y, -1, 7, 1.25) for x, y, who in D.FLOOR if who == "dam"])      # tapped M3: no brass this near the live board


CB = F["BOX"]["controller"]                         # the board's edges: x -25..181, y 207..283
HOOKS, CLAMPS = [(-17, -5), (18, 30), (87.5, 92)], [-8, 118, 168]


def cradle():
    """The controller has no screw holes: it slides under three hooks at one edge and three washers hold the other. Its long side keeps the board fans' air in."""
    x0, x1, y0, y1 = CB[:4]
    s = [B(-27.4, 226, 204.6, 206.2, 0, 61.5), B(x0 - 2.4, x1 + 2, 206.2, 209.2, 0, 9.9), B(x0 - 2.4, x1 + 2, y1 - 2.2, y1 + 0.2, 0, 9.9)]
    for x in (-20, 73, 168):
        s.append(B(x - 5 if x > -20 else x - 5, x + 9, 206.2, y1, 0, 2.5))
    for a, b in HOOKS:
        s.append(B(a, b, 206.0, 208.6, 11.9, 14.5))
    for x in CLAMPS:
        s.append(C(x, y1 + 3.3, 0, 11.4, 3.1))
        s.append(B(x - 3, x + 3, y1 - 1, y1 + 3, 0, 9.9))
    for x, y, who in D.FLOOR:
        if who == "cradle":
            s.append(C(x, y, 0, 7.5, 4.6) if y > 215 else B(x - 5, x + 5, 206, y + 5, 0, 8))
    r = fuse(s)
    return r.cut(*[C(x, y, -1, 6.5, 2.0) for x, y, who in D.FLOOR if who == "cradle"], *[C(x, y1 + 3.3, 4, 12, 1.3) for x in CLAMPS])


CF = F["COIL_FAN"]
FX, FY, FR = F["FAN_HOLE"]


def halfplane(r, z0, z1):
    """Everything farther than r from the coil's axis, on the coil fan's side."""
    a = math.atan2(FX - AX, FY - AY)
    return bd.Pos(AY, AX, (z0 + z1) / 2) * bd.Rot(0, 0, math.degrees(a)) * bd.Pos(r + 100, 0, 0) * bd.Box(200, 400, z1 - z0)


def fan_stand():
    """Carries the coil fan over the hole in the base; bars keep fingers out of it."""
    x0, x1, y0, y1 = CF[0], CF[1], CF[2], CF[3]
    z = CF[4]
    s = [C(FX, FY, 0, z, 40.0) - C(FX, FY, -1, z + 1, 38.0), B(x0, x1, y0, y1, z - 2.5, z) - C(FX, FY, 0, z + 1, 38.5)]
    for a in (-1, 1):
        for b in (-1, 1):
            s.append((C(FX + a * 35.75, FY + b * 35.75, 0, z, 5.0) & B(X0 + 0.4, X1 - 0.4, Y0 + 0.4, Y1 - 0.4, 0, z)) - C(FX, FY, -1, z + 1, 38.0))
    for i in range(-8, 9):
        q = i * 4.5
        h = math.sqrt(39 ** 2 - q * q)
        s.append(B(FX + q - 0.75, FX + q + 0.75, FY - h, FY + h, 0, 3))
    s.append(B(FX - 39, FX + 39, FY - 1, FY + 1, 0, 3))
    return fuse(s).cut(*[C(FX + a * 35.75, FY + b * 35.75, q0, q1, 2.8) for a in (-1, 1) for b in (-1, 1) for q0, q1 in ((-1, 8.5), (z - 8.5, z + 1))], *[B(x - 6, x + 6, y - 5.8, y + 5.8, -1, 14.4) for x, y in D.WALL_FEET])   # brass inserts at both ends; clear of the walls' feet


def fan_collar():
    """From the coil fan up through the lining and the shield, and 10 mm above it, so a spill does not run into the fan."""
    z = 62 - 1.8                                        # its plate is bonded under the lining; a foam strip on the fan closes the gap
    tube = (C(FX, FY, z, 75, FR - 0.3) & halfplane(F["HOLE_FLAT"] + 0.3, z, 75)) - (C(FX, FY, z - 1, 76, FR - 1.5) & halfplane(F["HOLE_FLAT"] + 1.5, z - 1, 76))
    plate = (B(CF[0], CF[1], CF[2], CF[3], z, z + 1.8)) - (C(FX, FY, z - 1, z + 3, FR - 1.5) & halfplane(F["HOLE_FLAT"] + 1.5, z - 1, z + 3))
    s = tube + plate - B(299.5, 311, 277.5, 290, z - 1, z + 3)
    return s.cut(*[C(FX + a * 35.75, FY + b * 35.75, z - 1, z + 3, 4.6) for a in (-1, 1) for b in (-1, 1)], *[B(*sorted((FX + a * 34, FX + a * 45)), *sorted((FY + b * 34, FY + b * 45)), z - 1, z + 3) for a in (-1, 1) for b in (-1, 1)], C(*D.DRAIN, z - 1, z + 3, 5.5))


SKIRT = [(15.7, 20.2), (15.7, 285.6), (290, 285.6), (303.8, 272), (303.8, 92), (292.8, 84), (292.8, 20.2), (15.7, 20.2)]


def skirt():
    """Closes the air space between shield and jet plate and keeps spilled water on the shield, over its drain. Sealed to the shield with silicone; a 5 mm foam strip on top, squeezed to 3.5 by the jet plate. The sensors' wires pass through the notch at the front, under the foam; it is open at the top, so they lift out with the top."""
    pts = [(y, x) for x, y in SKIRT[:-1]]
    f = bd.make_face(bd.Polyline(*pts, close=True))
    ring = bd.offset(f, 1.2, kind=bd.Kind.INTERSECTION) - bd.offset(f, -1.2, kind=bd.Kind.INTERSECTION)
    c = F["COVER"]
    return bd.extrude(bd.Pos(0, 0, 65.05) * ring, PLATE - 3.2 - 3.5 - 65.05).cut(B(c[0] - 0.5, c[1] + 0.5, c[2] - 0.5, c[3] + 0.5, 64, 66.7), C(*D.DRAIN, 64, 66.8, 7.5),
                                                                                B(0, 40, *D.WIRE_GAP[:2], PLATE - 6.7 - D.WIRE_GAP[2], PLATE))


def drip_rim():
    """Glued on the lining along its open edge at the heatsink, so water that leaves the shield there does not fall on the transistors' leads."""
    return fuse([wallpath([(-27, 22), (-9.5, 22), (-9.5, 9), (126.5, 9), (126.5, -36)], 1.6, 63.5, 68.5), B(-9, 126, 9, 15.5, 63.5, 65)])


def sensor_dish():
    """Sits in the coil former's middle on the jet plate and holds a 30 mm disc of extra-soft silicone foam that presses the pan sensor and the rim bead to the glass. It stands on the rim of the jet plate's middle hole (the later sprung sensor's), sealed there with silicone. Wires drop down the notch at its edge and straight on through that hole."""
    z = PLATE
    s = C(AX, AY, z, z + 3.2, 21.5) + C(AX, AY, z, z + 9.5, 17.2) - C(AX, AY, z + 3.2, z + 12, 15.4)
    return s.cut(B(AX - 18.6, AX - 14.2, AY - 3.5, AY + 3.5, z - 1, z + 12))      # toward the front, as the wires leave


def loose():
    """Made with the rest but not part of the box: four props that stand on the walls' tops and hold the raised top 100 mm up while its two lead screws are undone."""
    p = B(0, 28, 0, 28, 0, 110) - B(2.5, 25.5, 2.5, 25.5, 14, 111) - B(11.4, 16.6, -1, 29, -1, 10)
    return {"prop": p}


def air_duct():
    """Takes the coil's warm air from the jet plate's left edge to the left wall, above everything else."""
    y0, y1 = Y0 + 0.5, 13.4
    return fuse([B(138, 255, y0, y1, PLATE, PLATE + 1.8), B(138, 139.6, y0, y1, PLATE, 94.1), B(253.4, 255, y0, y1, PLATE, 94.1),
                 B(138, 139.6, y0, D.STRIPS["left"][2] - 0.3, PLATE, DZ - 0.4), B(253.4, 255, y0, D.STRIPS["left"][2] - 0.3, PLATE, DZ - 0.4)])


def bar_shims():
    return bd.Compound([bd.Pos(0, 0, D.SZ - 1) * bd.extrude(s.faces().sort_by(bd.Axis.Z)[-1].moved(bd.Pos(0, 0, 1 - D.SZ)), 1) for s in bars().values()])


def bars():
    """Spacers between jet plate and seat strips, 1 mm short of the 8.2 there: shims (bar_shims) make up the rest and set the coil's gap. Closed bars where the coil's air must not leave."""
    z0, z1 = PLATE, D.SZ - 1
    out = {"bar_front": B(14.2, 21.8, 14.5, 287, z0, z1), "bar_right": B(33.5, 298.5, 275.2, 282.8, z0, z1), "bar_rear": B(299.2, 306.8, 192, 267.5, z0, z1),
           "bar_left_front": B(33.5, 137.5, 8.5, 13.5, z0, z1), "bar_left_rear": B(255.5, 286.5, 8.5, 13.5, z0, z1),
           "spacer_rear_1": C(303, 25, z0, z1, 4), "spacer_rear_2": C(303, 141, z0, z1, 4)}
    return {k: s.cut(*[C(*q, z0 - 1, z1 + 1, 2.25) for q in D.HANG]) for k, s in out.items()}


def panel_parts():
    out = {}
    for i, (x, y, d) in enumerate(D.UI_POSTS):
        s = C(x, y, D.UI_TOP, DZ, 5.0 if d > 5 else 3.6)
        if d > 5:
            s += C(x, y, D.UI_TOP - 1.8, D.UI_TOP, 3.3)
        out[f"panel_post_{i + 1}"] = s - C(x, y, D.UI_TOP - 3, DZ + 1, 1.7)
    for i, (x, y) in enumerate(D.BUTTONS):
        out[f"button_{i + 1}"] = C(x, y, DZ - 0.6, TOP + 0.8, 6.1) + C(x, y, DZ - 2.1, DZ - 0.6, 7.5) + C(x, y, D.UI_TOP + 3.7, DZ - 2.1, 2.5)
    a, b = D.TAB_SCREWS
    x = a[0]
    s = [B(x - 5, x + 5, a[1] - 5, b[1] + 5, 90.5, 92.5)]
    for x_, y in (a, b):
        s.append(C(x_, y, 90.5, DZ, 4.5))
    zt = TOP - D.WEB - 0.35 - 1.3 - 1.5              # underside of the tab's board
    s += [B(-59, -33, 221, 224, 90.5, zt - 0.1), B(-59, -33, 260, 263, 90.5, zt - 0.1), B(-51, -41, 221, 263, 90.5, 92.5)]
    out["tab_bracket"] = fuse(s).cut(*[C(x_, y, 90, DZ + 1, 1.7) for x_, y in (a, b)])
    kx, ky = D.KNOB
    out["knob_ring"] = C(kx, ky, TOP, TOP + 2.5, 20) - C(kx, ky, TOP - 1, TOP + 4, 17)
    k = C(kx, ky, TOP + 0.4, TOP + 18, 25) + C(kx, ky, TOP + 18, TOP + 20, 25, 23)
    k -= C(kx, ky, TOP + 0.3, TOP + 3.1, 20.4) - C(kx, ky, TOP, TOP + 4, 16.6)
    k -= C(kx, ky, D.MAGNET_Z, TOP + 21, 5.1)
    k -= bd.Compound([bd.Pos(ky, kx, 0) * bd.Rot(0, 0, i * 30) * bd.Pos(26.2, 0, TOP + 12) * bd.Cylinder(2.2, 30) for i in range(12)])
    k -= bd.Pos(ky, kx + 18, TOP + 20) * bd.Box(2, 8, 1.2)
    out["knob"] = k
    out["knob_plug"] = C(kx, ky, D.MAGNET_Z + 5.1, TOP + 20, 5.0)
    return out


def bought():
    """Bought and assembled parts, simplified; boards from their own STEP files."""
    out = {}
    for i, b in enumerate(BF):
        out[f"board_fan_{i + 1}"] = fan(b, 28.5, 50, 2.2)
    out["heatsink_fan"] = fan(HF, 38, 71.5, 2.2)
    b = CF
    out["coil_fan"] = (B(*b) - C(FX, FY, b[4] - 1, b[5] + 1, 38) + C(FX, FY, b[4] + 3, b[5] - 3, 19)).cut(*[C(FX + p * 35.75, FY + q * 35.75, 0, 99, 2.2) for p in (-1, 1) for q in (-1, 1)])
    x0, x1, y0, y1, z0, z1 = HS
    fins = [B(x0, x1, y0, y0 + 54.2, z0 + 2.95 + 7.9 * n - 1, z0 + 2.95 + 7.9 * n + 1) for n in range(10)]
    s = fuse([B(x0, x1, y0 + 54.1, y0 + 59.7, z0, z1)] + fins)
    out["heatsink"] = s.cut(*[C(*q, 10, 20, 2.25) for q in F["SINK_FEET"]])
    out["sink_plate"] = B(x0, x1, y0 + 59.7, y0 + 65.7, z0, z1)
    out["back_plate"] = B(-2.5, 77, y0 + 65.7, y1, 16.6, 42.6)
    yb = y0 + 65.7 + 12
    out["clamp_bar"] = bd.Plane((yb + 9.525, machined.BAR_X1, machined.BAR_Z0), x_dir=(0, -1, 0), z_dir=(-1, 0, 0)) * machined.clamp_bar()
    out["bar_screws"] = bd.Compound([Cy(x0 + u, z0 + v + 0.1, y0 + 65.7, yb, 4) for u, v in ((5, 14.2), (127.5, 14.2))] + [Cy(x0 + u, z0 + v + 0.1, yb + 9.6, yb + 14.5, 4.5) for u, v in ((5, 14.2), (127.5, 14.2))])
    out["hang_screws"] = bd.Compound([C(*q, PLATE - 3.2, PLATE - 0.85, 4.2, 2.0) + C(*q, PLATE - 3.2, D.SZ + (2.4 if abs(q[0] - AX) < D.GY / 2 else 4.4), 1.6) for q in D.HANG])
    ringed = lambda q, a, b, r: C(*q, a, b, r) - C(*q, a - 1, b + 1, 2)
    fin = HS[4] + 2.95 - 1                                                       # underside of the lowest fin
    out["sink_feet"] = bd.Compound([C(*q, -5.2, 24.8, 2) for q in F["SINK_FEET"]]      # M4 x 30: pan head, 2 mm of washers 20 across, base, one more washer and nut, nut and washer each side of the fin
                                    + [ringed(q, *h) for q in F["SINK_FEET"] for h in ((-8.0, -5.2, 4), (-5.2, -3.2, 10), (0, 1.5, 10), (1.5, 4.7, 4.05), (fin - 4.0, fin - 0.8, 4.05), (fin - 0.8, fin, 4.5), (fin + 2, fin + 2.8, 4.5), (fin + 2.8, fin + 6.0, 4.05))])
    out["bar_shims"] = bar_shims()
    gx, gy = D.GX, D.GY
    out["glass"] = B(AX - gy / 2, AX + gy / 2, AY - gx / 2, AY + gx / 2, D.GZ, D.GZ + D.GT)
    out["pan_sensor"] = B(AX - 9.5, AX + 9.5, AY - 12.5, AY + 12.5, D.GZ - 0.3, D.GZ)      # Omega SA1-RTD pad
    out["sensor_sponge"] = C(AX, AY, PLATE + 3.2, D.GZ - 0.3, 15) - B(AX - 16, AX - 14, AY - 4, AY + 4, 0, 200)      # 12.7 thick, squeezed to 9.5
    out["silicone"] = B(AX - gy / 2, AX + gy / 2, AY - gx / 2, AY + gx / 2, D.GZ - 1.6, D.GZ) - B(AX - 127.5, AX + 127.5, AY - 127.5, AY + 127.5, 0, 200)
    coil = bd.import_step(os.path.join(HERE, "../coil/step/former_g11.step"))
    out["coil_former"] = bd.Pos(AY, AX, PLATE) * bd.Rot(0, 0, 180) * coil
    ci = json.load(open(os.path.join(HERE, "../coil/interface.json")))["height_stack_z"]
    out["winding"] = C(AX, AY, PLATE + ci["winding"][0], PLATE + ci["winding"][1], 119.3) - C(AX, AY, 0, 200, 32)
    th = [B(*b) for b in F["THERMO"].values()]
    out["thermo_sink"], out["thermo_coil"] = bd.Compound([th[0], B(*F["CUTOFF"])]), th[1]
    for n, (x, y) in F["PILLARS"].items():
        out["post_" + n] = C(x, y, 16.7, 63.5 + F["POST_UP"], 4.0)
        out["lug_" + n] = C(x, y, 63.5 + F["POST_UP"], 63.5 + F["POST_UP"] + 5, 5)
    nut = lambda q, r: C(*q, 65, 69, r)
    st, po = F["STACK"], F["POSTS"]
    top = lambda n: 65 if n in F["ONMETAL"] else 63.5
    cov = F["COVER"]
    z = lambda n, q: top(n) + (1.6 if cov[0] < q[0] < cov[1] and cov[2] < q[1] < cov[3] else 0)
    out["tray_stacks"] = bd.Compound([C(*q, 11.8, 62, 3.2) for q in st.values()] + [C(*q, z(n, q), z(n, q) + 2.6, 3.2) for n, q in st.items()])
    out["tray_posts"] = bd.Compound([C(*q, 0, 62, 4.6) for q in po.values()] + [C(*q, z(n, q), z(n, q) + 3.4, 4.6) for n, q in po.items()])
    out["board_standoffs"] = bd.Compound([C(*q, 0, 10, 3.2) for q in F["board_holes"].values()])
    x, y = F["STUD"]
    out["earth_stud"] = C(x, y, 65, 76, 4) + C(x, y, 59, 62, 4)
    iy, iz = D.INLET_YZ
    out["inlet"] = B(OUT[1], OUT[1] + 3, iy - 26.35, iy + 26.35, iz - 14.8, iz + 14.8) + bd.Pos(iy, OUT[1] - 9.4, iz) * bd.Rot(90, 0, 0) * bd.extrude(bd.RectangleRounded(32.1, 24, 3), 9.4, both=True) + B(OUT[1] - 28.8, OUT[1] - 18, iy - 11, iy + 11, iz - 9, iz + 9)
    x, zj = D.JACK_XZ
    out["jack_15V"] = Cy(x, zj, 276, Y1, 7) + Cy(x, zj, Y1, OUT[3], 5.5) + Cy(x, zj, OUT[3], OUT[3] + 2, 7)
    y, zj = D.PROBE_YZ
    out["probe_jack"] = Cx(y, zj, X0, X0 + 20, 5) + Cx(y, zj, X0 - W, X0, 3)
    out["magnet"] = C(*D.KNOB, D.MAGNET_Z, D.MAGNET_Z + 5, 5)
    x0, x1, y0, y1 = D.OLED
    zf = DZ - 0.2
    out["display"] = B(x0, x1, y0, y1, zf - 3.5, zf - 2.5) + B(x0 + 6.6, x0 + 36.2, y0 + 0.1, y1 - 0.1, zf - 2.5, zf) + B(x0 + 9, x0 + 34, y0 + 10, y1 - 10, zf - 6, zf - 3.5)
    x0, x1, y0, y1 = D.LENS
    out["drain"] = C(*D.DRAIN, 0.3, 66.5, 4.4) + C(*D.DRAIN, 65.0, 66.5, 7)
    s = os.path.join(HERE, "board3d")
    turn = bd.Rot(0, 0, 90)                          # KiCad's STEP has y up: (x, -y) there is (y, x) here
    out["board_power"] = bd.Pos(0, 0, 10) * turn * bd.import_brep(s + "/section.brep")
    out["board_controller"] = bd.Pos(207 - 20, -25 - 20, 10) * turn * bd.import_brep(s + "/controller.brep")
    out["board_panel"] = bd.Pos(22 - 20, 7 + 20, D.UI_TOP - 1.6) * bd.import_brep(s + "/ui.brep")
    out["board_tab"] = bd.Pos(206 - 204, -30 + 47, TOP - D.WEB - 0.35 - 2.9) * bd.import_brep(s + "/tab.brep")
    return out


FLATS = {"base": (-3.2, 3.2), "lining": (62, 1.5), "shield": (63.5, 1.5), "cover": (65, 1.6), "jet_plate": (PLATE - 3.2, 3.2),
         **{"seat_" + n: (D.SZ, 3.2) for n in D.STRIPS}}


def custom():
    out = {n: flat(n, *q) for n, q in FLATS.items()}
    out["jet_plate"] = out["jet_plate"].cut(*[C(*q, PLATE - 3.21, PLATE - 0.8, 4.5, 2.25) for q in D.HANG],      # heads flush below
                                          C(AX + D.EYE_DIMPLE[0] * math.sin(math.radians(D.EYE_TURN)), AY + D.EYE_DIMPLE[0] * math.cos(math.radians(D.EYE_TURN)), PLATE - 3.21, PLATE - 3.2 + D.EYE_DIMPLE[2], D.EYE_DIMPLE[1] / 2))
    x, y = AX, AY
    out["mica"] = bd.Pos(y, x) * bd.Rot(0, 0, 0) * flat("mica", D.GZ - 0.5, 0.5) if False else (B(AX - 126.5, AX + 126.5, AY - 126.5, AY + 126.5, D.GZ - 0.5, D.GZ) - C(AX, AY, 0, 200, D.MICA_HOLE / 2))
    x0, x1, y0, y1 = D.LENS
    out["lens"] = B(x0 + 0.2, x1 - 0.2, y0 + 0.2, y1 - 0.2, TOP - 3.1, TOP - 0.1)
    for n, (x, y) in F["PILLARS"].items():
        out["post_block_" + n] = bd.Pos(y, x) * flat("post_block", 63.5, F["BLOCK"])
    out["deck"] = deck()
    return out


def printed():
    out = walls()
    out.update(**{f"rail_{a}_{b}": rail(a == "right", b == "rear") for a in ("left", "right") for b in ("front", "rear")}, hood=hood(), duct=duct(), dam=dam(), cradle=cradle(), fan_stand=fan_stand(), fan_collar=fan_collar(), skirt=skirt(), drip_rim=drip_rim(), air_duct=air_duct(), sensor_dish=sensor_dish())
    out.update(bars()); out.update(panel_parts())
    return out


def assembly():
    c, p, b = custom(), printed(), bought()
    if BREAK:
        p["cradle"] = bd.Pos(0, 0, 3) * p["cradle"]
    return c, p, b


if __name__ == "__main__":
    import boxcheck
    sys.exit(boxcheck.run(*assembly(), CHECK, BREAK, HERE))
