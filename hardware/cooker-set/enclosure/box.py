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
import air, dims as D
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


def tube(a, b, r):
    """A round bar from a to b, both (x, y, z)."""
    p, q = (a[1], a[0], a[2]), (b[1], b[0], b[2])
    d = [v - u for u, v in zip(p, q)]
    return bd.Plane(tuple((u + v) / 2 for u, v in zip(p, q)), z_dir=tuple(d)) * bd.Cylinder(r, math.dist(p, q))


def prism(pts, z0, z1):                             # pts in (x, y)
    return bd.extrude(bd.Pos(0, 0, z0) * bd.make_face(bd.Polyline(*[(y, x) for x, y in pts], close=True)), z1 - z0)


def wallpath(pts, t, z0, z1):
    """An upright wall of thickness t along a line of points."""
    from shapely.geometry import LineString
    q = list(LineString(pts).buffer(t / 2, cap_style="flat", join_style="mitre").exterior.coords)[:-1]
    return prism(q, z0, z1)


def prism_y(x0, x1, yz):
    """A bar along x with the profile yz."""
    f = bd.make_face(bd.Polyline(*[(y, x0, z) for y, z in yz], close=True))
    return bd.extrude(f, x1 - x0, dir=(0, 1, 0))


def prism_x(y0, y1, xz):
    """A bar along y with the profile xz."""
    f = bd.make_face(bd.Polyline(*[(y0, x, z) for x, z in xz], close=True))
    return bd.extrude(f, y1 - y0, dir=(1, 0, 0))


def oval(q, size, z0, z1, size1=None):
    """Upright, rounded at both ends, longer along x: size (along x, along y) at z0, and size1 at z1."""
    sec = lambda s, z: bd.Pos(q[1], q[0], z) * bd.Rot(0, 0, 90) * (bd.SlotOverall(*s) if s[0] > s[1] else bd.Circle(s[1] / 2))
    return bd.extrude(sec(size, z0), z1 - z0) if size1 is None else bd.loft([sec(size, z0), sec(size1, z1)])


def fuse(parts):
    s = parts[0]
    return s.fuse(*parts[1:]).clean() if len(parts) > 1 else s


def flat(name, z0, t, root=HERE):
    """A part from its cutting file."""
    msp = ezdxf.readfile(os.path.join(root, "cut", name + ".dxf")).modelspace()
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


def grille(side, a0, a1, z0, z1, low=0.0):
    """low: how much lower than z0 the opening is cut, so that the end slat's slope makes its whole floor.
    What fills a grille's opening: slats that fall to the outside, and thin posts. side: front, rear, left, right."""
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
        box = B(c - W / 2, c + W / 2, a0, a1, z0 - low, z1)
        posts = [B(c - W / 2, c + W / 2, a0 + (a1 - a0) * k / n - POST / 2, a0 + (a1 - a0) * k / n + POST / 2, z0, z1) for k in range(1, n)]
    else:
        slats = [bd.Pos(c, m, z) * bd.Rot(0, -ang, 0) * bd.Rot(0, 0, 90) * s for z, s in out]
        box = B(a0, a1, c - W / 2, c + W / 2, z0 - low, z1)
        posts = [B(a0 + (a1 - a0) * k / n - POST / 2, a0 + (a1 - a0) * k / n + POST / 2, c - W / 2, c + W / 2, z0, z1) for k in range(1, n)]
    body = bd.Compound([q for s in slats for q in (s & box).solids()])
    return [q for q in body.solids()] + posts, box


def vanes():
    """Before the right fan, in place of louvres: upright vanes from the wall's face to 1.9 behind it, each half leaning away from the fan's middle. Nothing flies straight in, and the air, drawn in toward the middle, has to turn back between them, so that drops in it hit them (drops.py). The water runs down them, across the air, to a floor that falls to the outside.
    A dam behind the floor stops the air there, which would push the water in. Ties: a few slats across, sloping out, which stiffen the vanes and shed the water on the way."""
    a0, a1, z0, z1 = VENTS["front"][0]
    v = F["VANES"]
    x0, x1 = X0 - W, X0 - W + v["deep"]
    (o0, o1), (i0, i1), n, (dz, dt), (step, tt) = (v[k] for k in ("out", "in", "n", "dam", "ties"))
    p, h, mid = (o1 - o0) / n, v["thick"] / 2 / math.cos(math.radians(v["turn"])), (i0 + i1) / 2
    fl = lambda x: z0 + SLAT / 2 / math.cos(math.radians(TILT)) + (x - X0 + W / 2) * math.tan(math.radians(TILT))      # the floor, as a louvre's lowest slat
    out = [prism_x(a0 - 0.01, a1 + 0.01, [(x0 + 0.01, z0 - 0.5), (x1, z0 - 1.5), (x1, fl(x1)), (x0 + 0.01, max(fl(x0), z0 + 0.01))]),
           B(x1 - dt, x1, a0 - 1.2, a1 + 1.2, z0 - 1.5, dz)] + [B(X0 - 0.05, x1, a, b, z0 - 1.5, dz) for a, b in ((a0 - 1.2, a0), (a1, a1 + 1.2))]
    for k in range(n // 2 + 1):
        for s in (-1, 1):
            u, w = mid + s * ((o1 - o0) / 2 - k * p), mid + s * ((i1 - i0) / 2 - k * p)
            q = prism([(x0, u - h), (x0, u + h), (x1, w + h), (x1, w - h)], z0 - 0.2, z1 + 0.2)
            out.append(q)
    out += [prism([(x0, a), (x0, u), (x1, w), (x1, a)], z0 - 0.2, z1 + 0.2) for a, u, w in ((a0 - 0.15, o0, i0), (a1 + 0.15, o1, i1))]      # beside the end vanes: solid
    out.append(prism([(x0 + 1, mid - h), (x1, mid - (i1 - i0 - o1 + o0) / 2), (x1, mid + (i1 - i0 - o1 + o0) / 2), (x0 + 1, mid + h)], z0 - 0.2, z1 + 0.2))      # and between the middle two
    for k in range(1, int((z1 - z0) / step) + 1):
        out.append(prism_x(a0 - 0.2, a1 + 0.2, [(x, z0 + k * step + (x - X0 + W / 2) * math.tan(math.radians(TILT)) + e * tt / 2 / math.cos(math.radians(TILT))) for x, e in ((x0, -1), (X0, -1), (X0, 1), (x0, 1))]))
    keep = B(x0, X0, a0 - 0.2, a1 + 0.2, z0 - 0.2, z1 + 0.2) + B(X0 - 0.05, x1, a0 - 1.2, a1 + 1.2, z0 - 1.5, z1 + 0.2)
    return [q for s in out for q in (s & keep).solids()], B(X0 - W, X0, a0, a1, z0, z1)


def openness(a0, a1, z0, z1):
    n = max(1, round((a1 - a0) / STEP))
    return SLOT / PITCH * (1 - (n - 1) * POST / (a1 - a0)) * 1.0


G = F["GRILLES"]
FLOOR_LOW = (SLAT / 2 / math.cos(math.radians(TILT)) + W / 2 * math.tan(math.radians(TILT))) + D.OUT_DROP      # the end slat's middle lies this much under its upper edge inside
COIL_OUT = (PLATE + F["SILL"] - FLOOR_LOW, PLATE + F["SILL"] - FLOOR_LOW + 2 * PITCH)       # two slots, the lower one with the wall's sloping floor for its lower side
VENTS = {"front": [G["front grille (right fan in)"][2:], G["front grille (left fan in)"][2:]],
         "rear": [G["rear grille (board out)"][2:], (*G["rear grille (coil out)"][2:4], *COIL_OUT)],
         "left": [(*G[k][:2], *G[k][4:]) for k in ("left grille (heatsink out)", "left grille (board out)")] + [(*G["left grille (coil out)"][:2], *COIL_OUT)], "right": []}
RET, R = 22.0, 8.0                                  # front wall's returns; outer corner radius
JOIN = X0 + RET - W                                 # x where the side walls begin
LAP = 10.0


def insert(x, y, z, up):
    """Hole for an M4 brass insert, 5.6 x 8."""
    return C(x, y, z, z + 8.5, 2.8) if up else C(x, y, z - 8.5, z, 2.8)


def rope(path, r):
    """A lead, drawn round, along its middle line."""
    return fuse([seg for a, b in zip(path, path[1:]) for seg in (tube(a, b, r), bd.Pos(b[1], b[0], b[2]) * bd.Sphere(r))])


def eye(x0, x1, y0, y1, z0, z1, way):
    """A bar, sticking out of a printed part along `way` (x or y), with a groove under it and a slot beside its root: a 2.5 mm tie goes round it and the lead that lies across it. The root is at x1 or y0 or, for a negative way, at the other end."""
    b = B(x0, x1, y0, y1, z0, z1)
    m = (y0 + y1) / 2 if way[-1] == "x" else (x0 + x1) / 2
    g = {"-x": (x0 - 1, x1 - 2.0, m - 1.6, m + 1.6), "x": (x0 + 2.0, x1 + 1, m - 1.6, m + 1.6), "y": (m - 1.6, m + 1.6, y0 + 2.0, y1 + 1), "-y": (m - 1.6, m + 1.6, y0 - 1, y1 - 2.0)}[way]
    k = {"-x": (x1 - 3.7, x1 - 2.0, *g[2:]), "x": (x0 + 2.0, x0 + 3.7, *g[2:]), "y": (*g[:2], y0 + 2.0, y0 + 3.7), "-y": (*g[:2], y1 - 3.7, y1 - 2.0)}[way]
    return b - B(*g, z0 - 1, z0 + 1.3) - B(*k, z0 - 1, z1 + 1)


def ring(a, b, z0, z1):
    """What lies between a and b inside the box's outline."""
    x0, x1, y0, y1 = OUT
    f = lambda d: bd.RectangleRounded(y1 - y0 - 2 * d, x1 - x0 - 2 * d, R - d)
    return bd.extrude(bd.Pos((y0 + y1) / 2, (x0 + x1) / 2, z0) * (f(a) - f(b)), z1 - z0)


def no_lap():
    a, b = D.NO_LAP["left"], D.NO_LAP["rear"]
    return bd.Compound([B(*a, OUT[2] - 1, Y0, DZ - 9, DZ), B(X1, OUT[1] + 1, *b, DZ - 9, DZ)])


def seal_ring(a, z0, z1):
    """From a inside the box's outline to the inner edge of the foam under the deck: narrower where the wall's top has its full thickness and no ledge."""
    s = D.SEAL
    return ring(a, s["to"], z0, z1) - (ring(s["slim"], s["to"] + 1, z0 - 1, z1 + 1) & slim_zone(z0 - 1, z1 + 1))


def slim_zone(z0, z1):
    a, b = D.SLIM["left"], D.SLIM["rear"]
    return bd.Compound([B(*a, OUT[2] - 1, Y0 + 9, z0, z1), B(X1 - 9, OUT[1] + 1, *b, z0, z1)])


def beside_overflow(more, z0, z1):
    """The strip along the box's outside where the rail has an overflow, and a little more at each end."""
    x0, x1, y0, y1 = OUT
    s = []
    for side, a, b in [(side, a - more, b + more) for side, spans in D.DEEP.items() for a, b in spans]:
        s.append(B(a, b, y0 - 1, Y0, z0, z1) if side == "left" else B(a, b, Y1, y1 + 1, z0, z1) if side == "right" else B(X1, x1 + 1, a, b, z0, z1))
    return bd.Compound(s)


def drips():
    """Under the hem beside the overflows the wall's step slopes to the outside."""
    x0, x1, y0, y1 = OUT
    z, w, s = DZ - D.DEEP_HEM - 0.2, D.LAP_WALL, []
    for side, a, b in [(side, a - 4.3, b + 4.3) for side, spans in D.DEEP.items() for a, b in spans]:
        e = {"left": y0, "right": y1, "rear": x1}[side]; k = 1 if side == "left" else -1
        p = [(e - k * 0.5, z - D.DRIP - 0.5), (e + k * w, z), (e - k * 0.5, z)]
        s.append(prism_x(a, b, p) if side == "rear" else prism_y(a, b, p))
    return s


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
    lap = ring(0, D.LAP_WALL, DZ - D.LAP_Z - 0.2, DZ + 1) - no_lap()        # the rail hangs over the deck's edge into this
    for side, vents in VENTS.items():
        for v in vents:
            body, box = vanes() if side == "front" and v is VENTS["front"][0] else grille(side, *v, low=0.4 if v[2] == COIL_OUT[0] else 0.0)
            cuts[side].append(box); adds[side] += body
    where = lambda x, y: "front" if x < JOIN else "rear" if x > rear_at else "left" if y < 100 else "right"
    deep = ring(0, D.LAP_WALL, DZ - D.DEEP_HEM - 0.2, DZ + 1) & beside_overflow(4.3, DZ - 12, DZ + 1)
    # the wall's top is wider to the inside, so that the foam and beside it the deck lie on it; not over the coil's outlets, whose earthed strips lift past it. 45 degrees under it, but 1.2 thick where a grille comes close
    t = D.LEDGE
    ledge = fuse([ring(W - 0.05, W + t * (1 - j / 6), DZ - 1.2 - t * (j + 1) / 6, DZ - 1.2 - t * j / 6 + 0.01) for j in range(6)] + [ring(W - 0.05, W + t, DZ - 1.2, DZ)])
    q = R - W                                       # rear left: the walls' inside is square, only 3.3 thick across the corner, and no screw's block fills it as in the other three
    ledge = (ledge + (B(X1 - q, X1 + 0.05, Y0 - 0.05, Y0 + q, DZ - 1.2 - t, DZ) - C(X1 - q, Y0 + q, DZ - 9, DZ + 1, q - 0.02))) - slim_zone(DZ - 9, DZ + 1)
    a, b = JOIN + LAP, rear_at - LAP                # the front and rear walls carry it as far as their laps go
    adds["front"].append(ledge & B(x0, a, y0, y1, DZ - 9, DZ)); adds["rear"].append(ledge & B(b, x1, y0, y1, DZ - 9, DZ))
    adds["left"].append(ledge & B(a + 0.2, b - 0.2, y0, 100, DZ - 9, DZ)); adds["right"].append(ledge & B(a + 0.2, b - 0.2, 100, y1, DZ - 9, DZ))
    late = {k: [lap, deep] + drips() for k in pieces}
    late_front = []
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
    # ledge that carries the tray's right edge; a fin between the heatsink's outlet and the board's
    for a, b in ((-24, 48), (72, 200)):              # it leaves room for the jack
        adds["right"].append(prism_y(a, b, [(Y1 + 0.5, 54), (Y1 + 0.5, 62), (283.4, 62), (283.4, 59.6)]))
    adds["left"].append(B(204, 206, Y0 - W + 0.01, -38.5, 0, 82))
    iy, iz = D.INLET_YZ
    cuts["rear"] += [bd.Pos(iy, X1 + W / 2, iz) * bd.Rot(90, 0, 0) * bd.extrude(bd.RectangleRounded(32.5, 24.5, 3), W, both=True)]
    cuts["rear"] += [Cx(iy + s * 21, iz, X1 - 1, OUT[1] + 1, 1.75) for s in (-1, 1)]
    cuts["right"].append(Cy(*D.JACK_XZ, Y1 - 1, OUT[3] + 1, 5.75))
    cuts["left"].append(B(HS[0] - 2, HS[1] + 2, Y0 - F["RECESS"], Y0 + 1, HS[4] - 2, HS[5] - 6))
    py, pz = D.PROBE_YZ                              # the BNC socket in its pocket: a cup, wider at the face, so that its floor falls to the outside
    pr = D.PROBE; (b0, b1), seat = pr["bore"], x0 + pr["deep"]
    cone = lambda a, b, r0, r1: bd.Pos(py, (a + b) / 2, pz) * bd.Rot(90, 0, 0) * bd.Cone(r0, r1, b - a)
    adds["front"].append(Cx(py, pz, x0 + 2, seat + pr["web"], b1 + pr["wall"] - 0.3))
    late_front = [cone(x0 - 0.01, seat, b0, b1), Cx(py, pz, seat - 1, seat + 9, pr["hole"] / 2) & B(seat - 2, seat + 10, py - 9, py + 9, pz - pr["hole"] / 2 + (pr["hole"] - pr["flat"]), pz + 9)]
    sy, sz = D.SOUND_YZ; so = D.SOUND; (sw, sh), (br, bl, fr, fl), (span, et) = so["open"], so["body"], so["ears"]      # the sounder: louvres, and two posts for its ears, over and under it
    body, hole = grille("front", sy - sw / 2, sy + sw / 2, sz - sh / 2, sz + sh / 2)
    cuts["front"].append(hole); adds["front"] += body
    back = X0 + so["foam"] + bl - et
    for k in (-1, 1):
        q = B(X0 - 0.5, back, sy - 4.5, sy + 4.5, *sorted((sz + k * (br + 0.6), sz + k * (br + 8.0))))
        adds["front"].append(q); late_front.append(Cx(sy, sz + k * span / 2, back - 10, back + 1, 1.25))
    jx, jz = D.PROG_XZ; pg = D.PROG
    cuts["right"] += [Cy(jx, jz, Y1 - 1, y1 + 1, pg["hole"]), Cy(jx, jz, Y1 + pg["web"], y1 + 1, pg["recess"])]
    for y in D.EYES_R:                               # eyes for the leads on the base: along the rear wall, and at the left one for the air bead
        adds["rear"].append(eye(302.0, X1 + 0.4, y - 3, y + 3, 0, 4.0, "-x"))
    (ax, ay), (cx_, cy_) = D.AIR_BEAD["eyes"]
    adds["left"] += [B(ax - 2.5, ax + 2.5, Y0 - 0.4, ay + 3, 0, 3.0) - B(ax - 3, ax + 3, ay - 1.6, ay + 1.6, -1, 1.3), eye(cx_ - 3, cx_ + 3, Y0 - 0.4, cy_ + 3.5, 0, 3.0, "y")]
    out = {}
    for k, s in pieces.items():
        s = s.solid() if hasattr(s, "solid") and len(s.solids()) == 1 else s
        if cuts[k]:
            s = s.cut(*cuts[k])
        s = bd.Solid(s.solid().wrapped) if len(s.solids()) == 1 else s
        s = s.fuse(*adds[k])
        out["wall_" + k] = s.cut(*late[k], *(late_front if k == "front" else [])) if late[k] else s
    return out


def deck():
    s = flat("deck", DZ, DT)
    x0, x1, y0, y1 = D.LENS
    s -= B(x0, x1, y0, y1, TOP - D.LENS_T - 0.2, TOP + 1)
    x0, x1, y0, y1 = D.TAB_POCKET
    s -= B(x0, x1, y0, y1, DZ - 1, TOP - D.WEB)
    x0, x1, y0, y1 = D.BUTTON_PAD
    s -= B(x0, x1, y0, y1, TOP - D.PAD_DEEP, TOP + 1)
    s -= seal_ring(0, DZ - 1, DZ + D.SEAL["deep"])                 # the step for the foam
    for x, y in D.DECK_SCREWS:
        s -= C(x, y, TOP - 2.4, TOP + 0.01, 2.25, 4.6)
    for x, y in D.HANG:
        s -= C(x, y, DZ - 0.1, DZ + 5, 1.65)
    for x, y in [q[:2] for q in D.UI_POSTS] + D.TAB_SCREWS:
        s -= C(x, y, DZ - 0.1, DZ + 5, 1.25)
    return s


def rail(right, rear):
    """Raised edge on the deck, one quarter, down to the deck at the overflows (dims.py: rail_top). Its outside hangs down over the deck's edge and the wall's top, so that water drips off outside the joint.
    The quarters meet in half-laps, so that no gap goes straight through."""
    x0, x1, y0, y1 = OUT
    t, tr, h = D.RAIL_T["left"], D.RAIL_T["right"], F["RAIL"]
    outer = bd.extrude(bd.Pos((y0 + y1) / 2, (x0 + x1) / 2, TOP) * bd.RectangleRounded(y1 - y0, x1 - x0, R), h)
    inner = bd.extrude(bd.Pos((y0 + t + y1 - tr) / 2, (x0 + x1) / 2, TOP) * bd.RectangleRounded(y1 - tr - y0 - t, x1 - x0 - 2 * t, 5), h)
    s = outer - inner
    s = s - bd.Compound([C(*q, TOP - 1, TOP + 9, 5.0) for q in D.DECK_SCREWS])      # scallops: the screws come out with the rail on
    s = s - bd.Compound([B(a, b, y0 - 1, y0 + t + 1, TOP, TOP + 9) for a, b in D.OVERFLOW["left"]] + [B(a, b, y1 - tr - 1, y1 + 1, TOP, TOP + 9) for a, b in D.OVERFLOW["right"]] + [B(x1 - t - 1, x1 + 1, a, b, TOP, TOP + 9) for a, b in D.OVERFLOW["rear"]])
    if rear and not right:                                                  # room for the trough over the inlet, and its way out round the corner
        g = D.TROUGH
        (a, b), c, xa, (sa, sb) = g["y"], g["corner"], x1 - t + g["inner"], g["shelf"]
        s -= prism_x(c - 1, b - g["lip"][0], [(xa, TOP + sa), (x1 + 1, TOP + sb - (sa - sb) / (t - g["inner"])), (x1 + 1, TOP + 9), (xa, TOP + 9)])
        s -= ring(0, t - g["inner"], TOP + sb, TOP + 9) & B(x1 - 8, x1 + 1, y0 - 1, c, TOP, TOP + 9)
    hem = (ring(0, D.SKIN, DZ - D.LAP_Z, TOP) - no_lap()) + (ring(0, D.SKIN, DZ - D.DEEP_HEM, TOP) & beside_overflow(4.0, DZ - 12, TOP))
    s = s.fuse(*hem.solids())
    if rear and not right:
        (a, b), (za, zb), h, o, (w, top), (pa, pb, pz) = (g[k] for k in ("y", "z", "thick", "out", "lip", "apron"))
        bar = lambda xa, xb, lo, hi, hz=None: bd.extrude(bd.make_face(bd.Polyline((a, xa, za + lo), (b, xa, zb + lo), (b, xa, zb + hi if hz is None else hz), (a, xa, za + hi if hz is None else hz), close=True)), xb - xa, dir=(0, 1, 0))
        deep = bd.extrude(bd.Pos((y0 + y1) / 2, (x0 + x1) / 2, DZ - 1) * bd.RectangleRounded(y1 - y0 - 2 * D.SKIN, x1 - x0 - 2 * D.SKIN, R - D.SKIN), TOP - DZ + 1)      # the deck's place
        s = s.fuse(*(bar(x1 - 2.8, x1 + o, -h, 0) - deep).solids(), bar(x1 + o - w, x1 + o, -h, 0, TOP + top), B(x1 - 0.5, x1 + o, b - w, b, zb - h, TOP + top),
                   prism_x(a, b, [(x1 + pa, pz), (x1 + pb, pz), (x1 + pb, za - h + 0.3), (x1 + pa, za - h + 0.3)]))
        s = s.fuse(bar(x1 + pa, x1 + pb, -h - 0.01, -h + 0.5), bd.extrude(bd.make_face(bd.Polyline((a, x1 + pa, pz + 1), (b, x1 + pa, pz + 1), (b, x1 + pa, zb - h + 0.1), (a, x1 + pa, za - h + 0.1), close=True)), pb - pa, dir=(0, 1, 0)))
    n, g = D.RAIL_LAP / 2, 0.1
    end, sd = ("rear" if rear else "front"), ("right" if right else "left")
    jy, jx = D.RAIL_JOINT[end], D.RAIL_JOINT[sd]
    e = max(D.RAIL_T[end] / 2, 1.7); xm = x1 - e if rear else x0 + e                    # the joint's two halves meet here
    f = max(D.RAIL_T[sd] / 2, 1.7); ym = y1 - f if right else y0 + f
    out_x, in_x = ((xm, x1 + 9), (x0 - 9, xm)) if rear else ((x0 - 9, xm), (xm, x1 + 9))
    out_y, in_y = ((ym, y1 + 9), (y0 - 9, ym)) if right else ((y0 - 9, ym), (ym, y1 + 9))
    zz = (DZ - 12, TOP + 9)
    off = [B(*q, y0 - 9, jy + k + g, *zz) if right else B(*q, jy + k - g, y1 + 9, *zz) for q, k in ((out_x, n), (in_x, -n))]
    off += [B(x0 - 9, jx + k + g, *q, *zz) if rear else B(jx + k - g, x1 + 9, *q, *zz) for q, k in ((out_y, n), (in_y, -n))]
    return s.cut(*off).clean()


BF = F["BOX"]["right fan"]
HF = F["BOX"]["left fan"]
HS = F["HEATSINK"]


def fan(b, r, pitch, hole):
    x0, x1, y0, y1, z0, z1 = b
    cy, cz = (y0 + y1) / 2, (z0 + z1) / 2
    s = B(*b) - Cx(cy, cz, x0 - 1, x1 + 1, r) + Cx(cy, cz, x0 + 6, x1 - 6, r * 0.5)
    s += B(x0 + 6, x0 + 9, cy - r - 0.5, cy + r + 0.5, cz - 3, cz + 3) + B(x0 + 6, x0 + 9, cy - 3, cy + 3, cz - r - 0.5, cz + r + 0.5)
    return s.cut(*[Cx(cy + a * pitch / 2, cz + b_ * pitch / 2, x0 - 1, x1 + 1, hole) for a in (-1, 1) for b_ in (-1, 1)])


def hood():
    """From the heatsink's fan to its fins. Its right side is also the left side of the space behind the right fan."""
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
    """Carries the right fan and closes the front: a wall with the fan's hole, 6 behind the lining's front edge line, and slots that let a set share of the air over the board."""
    x0 = BF[1]
    y0, y1, z0, z1 = BF[2:]
    cy, cz = (y0 + y1) / 2, (z0 + z1) / 2
    s = [B(x0, x0 + 2.5, 20.3, 204.4, 0, 61.5), B(x0, x0 + 2.5, y0, y1, 0, z1)]
    r = fuse(s) - Cx(cy, cz, x0 - 1, x0 + 3, 38.5)
    r = r + fuse([B(x0, x + 5, y - 5, y + 5, 0, 8) for x, y, who in D.FLOOR if who == "duct"] + [B(x0, x0 + 2.5, 20.3, 204.4, 0, 2.5)])
    return r.cut(*[C(x, y, -1, 7, 2.0) for x, y, who in D.FLOOR if who == "duct"], *[Cx(cy + p * 35.75, cz + q * 35.75, x0 - 1, x0 + 3, 2.25) for p in (-1, 1) for q in (-1, 1)])


BAFFLE_SLOTS = [(30 + 26 * i, 3.8) for i in range(7)]          # to the board's top: left edge and width, 11.5 tall. With the holes round the clamp bar and the fits they make air.py's SLOTS
BAFFLE_LOW = [(46.4 + 14.6 * i, 12.2) for i in range(10)]        # to the gap under the board, 7.5 tall: air.py's LOW_SLOTS


def baffle():
    """Between the front space and the board: shares the air out. It stands on the base; low slots let a set share under the board, high ones over it, and only the lane's mouth (y under 24) is open. A shelf reaches to 0.5 from the board's edge."""
    s = fuse([B(-12, -10, 0.2, 204.0, 10.4, 61.5), B(-12, -10, 24.8, 204.0, 0, 11), B(-12, -0.5, 0.2, 204.0, 10.4, 12.0)] + [B(x - 3, -10, y - 5, y + 5, 0, 8) for x, y, who in D.FLOOR if who == "baffle"])
    s = s.cut(B(-13, -9, 11.0, 21.7, 17.0, 43.6), B(-13, -9, 0, 26.7, 25.2, 35.4), B(-10.6, -9, 0, 6, 46, 57.2))        # the clamp bar's end, its screw, a dent for the thermostat
    return s.cut(*[B(-13, -9, y, y + w, 24, 35.5) for y, w in BAFFLE_SLOTS], *[B(-13, -9, y, y + w, 1.5, 9.0) for y, w in BAFFLE_LOW], C(*F["POSTS"]["P2"], 0, 70, 5.2),
                 *[C(x, y, -1, 7, 1.25) for x, y, who in D.FLOOR if who == "baffle"],
                 B(-13, -9, air.GUIDE_Y[0] - 1.2, air.GUIDE_Y[1] + 1.2, 12.0, 17.4))                      # top_guide goes in here


def top_guide():
    """A flat tunnel on the power board along the transistors' pins: two walls and a lid, open below. The right fan's space blows through it over the copper that is hottest. It stands on the board on six small feet, its lid 0.6 under
    the clamp bar, and its front end sits in the baffle. Being an insulator between the live board and that bar, it takes nothing from the distance between them: for that its lid goes on as a tongue over W1. Lay it on the board before the bar goes on.
    Fits: a print is good to 0.3 (send.py) and the transistors stand up to 0.35 out of place, so 0.55 to them, BR1, the film capacitors and the clamp bar; tape on the lid takes up what is left there (README.md, step 5)."""
    (x0, x1), (y0, y1), T = air.GUIDE_X, air.GUIDE_Y, 0.8
    x0 += 0.05; z, lid = D.TOP_CU, D.TOP_CU + 1e3 * air.GUIDE_H; low = z + 1e3 * air.GUIDE_SLIT; step, off = 78.0, 0.5      # behind it the left wall stands 0.5 further in: bridge BR1 reaches to y 7.0
    s = [B(x0, x1, y1, y1 + T, low, lid + 1), B(x0, step, y0 - T, y0, low, lid + 1), B(step - T, x1, y0 - T + off, y0 + off, low, lid + 1), B(x0, step, y0 - T, y1 + T, lid, lid + 1), B(step - T, D.GUIDE_TONGUE, y0 - T + off, y1 + T, lid, lid + 1)]
    s += [B(x - 1, x + 1, *((y1, y1 + T) if right else (y0 - T, y0) if x < step else (y0 - T + off, y0 + off)), z, low + 0.5) for x, right in D.GUIDE_FEET]
    return fuse(s).cut(B(x0 - 1, 0.5, y0 - 2, y1 + 2, 0, 12.4),                                                # over the baffle's shelf
                       *[B(x - 2, x + 2, y1 - 1, y1 + 0.3, 0, z + 1.6) for x in D.GUIDE_POCKET], *[B(a, b, c, d, 0, z + 2.0) for a, b, c, d in D.GUIDE_NOTCH])                            # over three of the board's copper bars


def mouth(x0, x1, grow=0.0):
    """The opening in the skirt's front, with its sloping sill, as a solid from x0 to x1."""
    a, b, za, zb, zt = F["MOUTH"]
    k = (zb - za) / (b - a)
    return prism_y(x0, x1, [(a - grow, za - k * grow), (b + grow, zb + k * grow), (b + grow, zt), (a - grow, zt)])


def coil_duct():
    """From the fan's top 18 mm, over the lining and the shield, to the opening in the skirt. Bonded to the tray. In front it has no floor: there the scoop in the lining's edge lets more air up from the fan's space.
    Behind that its floor climbs to the opening's sill, so that spilled water runs to a drain before it gets here (spill.py)."""
    m0, m1, za, zb, z1 = F["MOUTH"]
    y0, y1 = BF[2], BF[3]
    xa, xb, t = BF[1] + 2.7, 14.3, 1.6
    sc = F["SCOOP"]
    way = lambda d, e: [(xa - e, y0 + 3.6 - d), (xa - e, y1 - 3.6 + d), (xb + e, m1 + d), (xb + e, m0 - d)]
    k = (zb - za) / (m1 - m0)
    p, q = m0 - 10, m1 + 10
    end = [(p, za - 10 * k), (q, zb + 10 * k), (q, 60), (p, 60)]
    sec = lambda x, a: bd.make_face(bd.Polyline(*[(y, x, z) for y, z in a], close=True))
    low = [(p, F["SLICE_Z"]), (q, F["SLICE_Z"]), (q, 60), (p, 60)]
    ways = [i / 8 for i in range(9)]                                    # its floor is twisted: in eight strips, or the STL makes two flat triangles of it, up to 0.3 off
    ramp = bd.loft([sec(sc[1] + (11 - sc[1]) * w, [(u, a + (b - a) * w) for (u, a), (_, b) in zip(low, end)]) for w in ways], ruled=True) + prism_y(11, xb + 2, end)
    s = prism(way(t, 0), 63.7, z1 + t) - (prism(way(0, 1), F["SLICE_Z"], z1) - ramp)
    return (s - B(xa - 1, sc[1], sc[2], sc[3], 60, 66)).cut(B(11.5, 20, m0 - 5, m1 + 5, 60, 65.15))


def lane_rail():
    """Makes the fast lane under the transistors' copper; the dam is its other side. 0.6 under the board, between the pins, 1.0 beside the bars W11 and W12. Held by nylon screws."""
    y = D.RAIL_Y
    s = [B(-9.5, 95, y - 0.8, y + 0.8, 0, 9.4), B(-9.5, 95, y - 0.8, y + 3, 0, 1.6)] + [B(x - 5, x + 5, y, yy + 4, 0, 6) for x, yy, who in D.FLOOR if who == "lane"]
    return fuse(s).cut(*[C(x, yy, -1, 7, 1.25) for x, yy, who in D.FLOOR if who == "lane"])


def rear_dam():
    """Closes most of the gap under the board's rear edge, so that more of its air leaves past relay K1. 0.6 under the board, as the lane rail; nothing of the board is soldered over it."""
    (a, b), x = air.REAR_DAM, 288.4
    s = [B(x, x + 1.6, a, b, 0, 9.4)] + [B(x, px + 5, y - 5, y + 5, 0, 6) for px, y, who in D.FLOOR if who == "rear dam"]
    return fuse(s).cut(*[C(px, y, -1, 7, 1.25) for px, y, who in D.FLOOR if who == "rear dam"])


def dam():
    """Keeps the board's air and the heatsink's apart: under the heatsink's edge, round its rear end and along the board's left side. Its lip reaches 1.2 under the board, 0.6 below it, and closes the lane; the pins start at 1.97.
    The window in its rear wall is for the spanner on the heatsink's inner rear foot, both nuts; tape over it afterwards."""
    low = wallpath([(-27, 19.3), (-11.5, -2.8), (125.8, -2.8)], 1.6, 0, 13.8)
    s = [low, B(-9.5, 125, -2.4, 1.2, 7.8, 9.4), B(125, 126.6, -38.6, -1.4, 0, 61.5), B(125, 203.8, -38.6, -37.2, 0, 61.5)]
    for x, y, who in D.FLOOR:
        if who == "dam":
            s.append(B(x - 5, x + 5, min(y, -38) - 5 if y < -20 else y - 5, -2.8 if y > -20 else -37.9, 0, 8))
    return fuse(s).cut(*[C(x, y, -1, 7, 1.25) for x, y, who in D.FLOOR if who == "dam"], B(124, 128, -35, -5, 12.5, 26.5))      # tapped M3: no brass this near the live board


CB = F["BOX"]["controller"]                         # the board's edges: x -25..181, y 207..283
HOOKS, CLAMPS = [(-17, -5), (18, 30), (87.5, 92)], [-8, 118, 168]
PEGS = [117.6, 153.8]                               # the fan headers' plastic pegs, J15 and J10 (Molex 47053), stand 0.7 out of the board's underside over the rail: a notch 3 wide and 1.5 deep for each


def cradle(pegs=PEGS):
    """The controller has no screw holes: it slides under three hooks at one edge and three washers hold the other. Its long side keeps the board's air in; a shelf on it closes the gap beside the power board as far as its rear edge, so the air under that board stays there: air.py counts that edge as closed. Rearward of x 226 the wall is only as high as the shelf.
    On its rail beside J11: a post with a bar (prog_bar) that presses the programming plug on, and under the board a notch for the plug's pins. Eyes: for the leads that lie along it."""
    x0, x1, y0, y1 = CB[:4]
    s = [B(-27.4, 226, 204.6, 206.2, 0, 61.5), B(0.3, 290, 190.5, 204.8, 10.0, 11.6), B(225.9, 290, 204.6, 206.2, 0, 11.6), B(x0 - 2.4, x1 + 2, 206.2, 209.2, 0, 9.9), B(x0 - 2.4, x1 + 2, y1 - 2.2, y1 + 0.2, 0, 9.9)]
    for x in (-20, 73, 168):
        s.append(B(x - 5 if x > -20 else x - 5, x + 9, 206.2, y1, 0, 2.5))
    for a, b in HOOKS:
        s.append(B(a, b, 206.0, 208.6, 11.9, 14.5))
    for x in CLAMPS:
        s.append(C(x, y1 + 3.3, 0, 11.4, 3.1))
        s.append(B(x - 3, x + 3, y1 - 1, y1 + 3, 0, 9.9))
    for x, y, who in D.FLOOR:
        if who == "cradle":
            s.append(C(x, y, 0, 7.5, 4.6) if y > 215 else B(x - 5, x + 5, 206, y + 5, 0, 8) if y > 206 else B(x - 5, x + 5, y - 4.5, 204.8, 0, 10.2))
    s += [eye(x - 3, x + 3, 206.0, 211.6, 31.6, 35.0, "y") for x in D.EYES_C]
    s += [B(x - 3, x + 3, y1 - 1, Y1 - 0.3, 0, 9.9) + B(x - 3, x + 3, y1 + 0.6, Y1 - 0.3, 0, 31.0) - B(x - 1.6, x + 1.6, y1, y1 + 3.6, 24, 25.8) - B(x - 1.6, x + 1.6, Y1 - 1.6, Y1, 24, 32) for x in D.EYES_P.values()]
    px0, px1, py0 = BAR_POST
    s += [B(px0, px1, y1 - 1, Y1 - 0.3, 0, 9.9), B(px0, px1, py0, Y1 - 0.3, 0, PLUG_TOP - 1.0)]
    r = fuse(s).cut(C((px0 + px1) / 2, (py0 + Y1 - 0.3) / 2, PLUG_TOP - 14, PLUG_TOP, 1.25), B(D.J11[0] - 2.2, D.J11[0] + 2.2, y1 - 2.3, y1 + 0.3, 7.4, 10))
    return r.cut(*[C(x, y, -1, 6.5, 2.0) for x, y, who in D.FLOOR if who == "cradle"], *[C(x, y1 + 3.3, 4, 12, 1.3) for x in CLAMPS], *[B(x - 1.5, x + 1.5, 206.2, 209.3, 8.4, 10) for x in pegs], *[C(*F["POSTS"][p], 0, 70, 5.2) for p in ("P2", "P3")], *[oval(q, OUTSIDE(2.0), 0, 70) for q in D.DRAINS[:2]], B(*D.J4_NOTCH[:2], 204, 207, D.J4_NOTCH[2], 62))


PLUG_TOP = D.PLUG["z"] + D.PLUG["nose"][2] + D.PLUG["body"][2]
BAR_POST = (157.6, 165.0, 283.6)                    # beside J11, clear of its plug and of C91


def prog_bar():
    """Presses the programming plug (it has no legs of its own) onto the controller's J11: one M3 x 12 into the post, 1.0 of play under the bar taken up by a pad of silicone foam on the plug's end. Its slot is open to the front: the wires come out there."""
    px0, px1, py0 = BAR_POST; (x, y), (a, b, _) = D.J11, D.PLUG["body"]
    s = B(x - a / 2, px1, y - b / 2 - 1, Y1 - 0.4, PLUG_TOP, PLUG_TOP + 3.5)
    return s - B(x - a / 2 - 1, x + 2.4, y - 4.6, y + 4.6, PLUG_TOP - 1, PLUG_TOP + 5) - C((px0 + px1) / 2, (py0 + Y1 - 0.3) / 2, PLUG_TOP - 1, PLUG_TOP + 5, 1.7)


OUTSIDE = lambda more=0.0: tuple(v + 2 * D.PIPE["wall"] + more for v in D.PIPE["bore"])     # of a drain pipe, and the holes for it


def drain_pipe(q):
    """Lies in the shield's hole with its flange on the lining, sealed to both; goes up with the tray. Its bottom end narrows to the nozzle, under the base and clear of the table."""
    k = D.PIPE
    b, w, fl = k["bore"], k["wall"], k["flange"]
    zf, ze = 63.5, k["end"]
    zt = ze + k["taper"]; n = k["nozzle"]
    s = fuse([oval(q, fl, zf, zf + k["rim"]), oval(q, OUTSIDE(), zt, zf + 0.1), oval(q, (n + 2 * w + 7, n + 2 * w), ze, zt, OUTSIDE())])      # longer than round at the end: a round one left only 0.7 of wall on the way
    s -= oval(q, b, zf + k["rim"] - k["edge"], zf + k["rim"] + 0.001, (fl[0] - 2, fl[1] - 2))
    s -= oval(q, b, zt - 0.001, zf + k["rim"])
    s -= B(q[0] - 12, q[0] + 12, q[1] - k["notch"][0] / 2, q[1] + k["notch"][0] / 2, ze - 1, ze + k["notch"][1])
    return s - oval(q, (n, n), ze, zt, b) - oval(q, (n, n), ze - 1, ze + 0.01)


SKIRT = D.SKIRT


def skirt():
    """Closes the air space between shield and jet plate and keeps spilled water on the shield, over its drain. Sealed to the shield with silicone; a 3 mm foam strip on top, squeezed to 2 by the jet plate. The G10 sheet on the shield ends inside it. The sensors' wires pass through the notch at the front, under the foam; it is open at the top, so they lift out with the top."""
    pts = [(y, x) for x, y in SKIRT[:-1]]
    f = bd.make_face(bd.Polyline(*pts, close=True))
    ring = bd.offset(f, 1.2, kind=bd.Kind.INTERSECTION) - bd.offset(f, -1.2, kind=bd.Kind.INTERSECTION)
    way = mouth(0, 25) - bd.Compound([B(0, 25, y - F["MULLION"] / 2, y + F["MULLION"] / 2, 60, 90) for y in F["MULLIONS"]])
    return bd.extrude(bd.Pos(0, 0, 65.05) * ring, D.SKIRT_TOP - 65.05).cut(B(0, 40, *D.WIRE_GAP[:2], D.SKIRT_TOP - D.WIRE_GAP[2], PLATE), way)


def post_fence(n):
    """Stands on the lining round a live post and its block, as high as the post's top: glued at its foot, it keeps the tray's water off the post, the block's slots and the hole under it. No jet hole lies over it."""
    (x, y), (r, t) = F["PILLARS"][n], F["FENCE"]
    return C(x, y, 63.5, 63.5 + F["POST_UP"], r) - C(x, y, 60, 90, r - t)


DRIP_RIM = [(-27, 22), (-9.5, 22), (-9.5, 9), (126.5, 9), (126.5, -36)]


def drip_rim():
    """Glued on the lining along its open edge at the heatsink, so water that leaves the shield there does not fall on the transistors' leads."""
    return fuse([wallpath(DRIP_RIM, 1.6, 63.5, 68.5), B(-9, 126, 9, 15.5, 63.5, 65)])


def sensor_dish():
    """Sits in the coil former's middle on the jet plate and holds a 30 mm disc of extra-soft silicone foam that presses the pan sensor and the rim bead to the glass. It stands on the rim of the jet plate's middle hole (the later sprung sensor's), sealed there with silicone. Wires drop down the notch at its edge and straight on through that hole."""
    z = PLATE
    s = C(AX, AY, z, z + 3.2, 21.5) + C(AX, AY, z, z + 9.5, 17.2) - C(AX, AY, z + 3.2, z + 12, 15.4)
    return s.cut(B(AX - 18.6, AX - 14.2, AY - 3.5, AY + 3.5, z - 1, z + 12))      # toward the front, as the wires leave


def loose():
    """Made with the rest but not part of the box: four props that stand on the walls' tops and hold the raised top 100 mm up while its two lead screws are undone."""
    p = B(0, 28, 0, 28, 0, 110) - B(2.5, 25.5, 2.5, 25.5, 14, 111) - B(11.4, 16.6, -1, 29, -1, 10)
    # and a sample of the front wall with the right fan's vanes, to spray and blow through before the wall is ordered (README.md, build order 1)
    v = walls()["wall_front"] & B(OUT[0], X0 + 2.5, 29, 159, 0, 92)
    v = max(v.solids(), key=lambda s: s.volume) if hasattr(v, "solids") else v
    # and plain louvres as before 2026-12-27, the same size, to be sprayed beside it: a sprayer's drops are not known, so only the two together say what the vanes are worth
    a0, a1, z0, z1 = VENTS["front"][0]
    body, hole = grille("front", a0, a1, z0, z1)
    u = (B(OUT[0], X0, 29, 159, 0, 92) - hole).fuse(*body)
    u = max(u.solids(), key=lambda s: s.volume) if hasattr(u, "solids") else u
    return {"prop": p, "vane_sample": v, "louvre_sample": u}


FOAM = 3.0                                          # the 5 x 5 foam strip, squeezed between these two parts and the wall


def air_duct():
    """Takes the coil's warm air, and water if the glass leaks, from the jet plate's left edge out through the left wall, above everything else. A foam strip on its end, held by the lip below, closes it to the wall."""
    y0, y1 = Y0 + 0.3, 13.4
    ye = Y0 + FOAM
    s = fuse([B(138, 255, ye, y1, PLATE, PLATE + F["SILL"]), B(138, 255, ye, ye + 1.6, 82.9, PLATE + 0.1), B(138, 139.6, y0, y1, PLATE, 94.1), B(253.4, 255, y0, y1, PLATE, 94.1),
                 B(138, 139.6, y0, D.STRIPS["left"][2] - 0.3, PLATE, DZ - 0.4), B(253.4, 255, y0, D.STRIPS["left"][2] - 0.3, PLATE, DZ - 0.4), B(138, 139.6, y0, ye + 1.6, 82.9, PLATE + 0.1), B(253.4, 255, y0, ye + 1.6, 82.9, PLATE + 0.1)])
    e = F["EARTH"]["left"]
    return s.cut(B(139.6, 253.4, y0 - 1, e[3] + 0.1, PLATE + F["SILL"] - D.STRIP_IN, PLATE + 5), C(*F["EARTH_SCREW"]["left"], 80, 95, 1.7))


REAR = (299.2, 8.4, 191.8)                          # the rear sill: its front edge, its two ends


def rear_sill():
    """The same at the rear: a floor on the jet plate's rear edge, as high as the lower edge of the outlet in the wall, with a cheek at each end. The foam on the plate's edge carries it across to the wall, so what runs off the plate leaves by the outlet."""
    x, a, b = REAR
    x1 = X1 - 0.4
    s = fuse([B(x, D.F["JET"][1], a, b, PLATE, PLATE + F["SILL"])] + [q for y in (a, b - 1.6) for q in (B(x, x1, y, y + 1.6, PLATE, D.SZ - 0.3), B(D.F["JET"][1] + 0.1, x1, y, y + 1.6, 82.9, PLATE + 0.1))])
    e = F["EARTH"]["rear"]
    return s.cut(*[C(*q, PLATE - 1, PLATE + 5, 4.2) for q in D.HANG if q[0] > x and a < q[1] < b], B(e[0] - 0.1, 320, a + 1.6, b - 1.6, PLATE + F["SILL"] - D.STRIP_IN, PLATE + 5), C(*F["EARTH_SCREW"]["rear"], 80, 95, 1.7))


def bar_shims():
    return bd.Compound([bd.Pos(0, 0, D.SZ - 1) * bd.extrude(s.faces().sort_by(bd.Axis.Z)[-1].moved(bd.Pos(0, 0, 1 - D.SZ)), 1) for s in bars().values()])


def bars():
    """Spacers between jet plate and seat strips, 1 mm short of the 8.2 there: shims (bar_shims) make up the rest and set the coil's gap. Closed bars where the coil's air must not leave.
    They meet to 0.3 at the corners, filled with silicone: with the rear sill and the air duct they are a closed dam round the jet plate, so that no water runs off its edge into the box (wet.py)."""
    z0, z1 = PLATE, D.SZ - 1
    out = {"bar_front": B(14.2, 21.8, 14.3, 287, z0, z1), "bar_right": B(22.1, 298.9, 275.2, 282.8, z0, z1), "bar_rear": B(299.2, 306.8, 192.1, 277, z0, z1),
           "bar_left_front": B(14.2, 137.7, 8.5, 14.0, z0, z1), "bar_left_rear": B(255.3, 298.9, 8.5, 13.5, z0, z1),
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
        out[f"button_{i + 1}"] = C(x, y, DZ - 0.6, TOP - 2.6, 6.1) + C(x, y, TOP - 2.6, D.UI_TOP + D.SWITCH + D.BUTTON_L, D.BUTTON_TIP) + C(x, y, DZ - 2.1, DZ - 0.6, 7.5) + C(x, y, D.UI_TOP + D.SWITCH, DZ - 2.1, 2.5)      # rests on its switch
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


def seals():
    """Bought parts that keep water in: the tray's supports with their nuts, and the foam at the coil air's two outlets."""
    out = {}
    st, po = F["STACK"], F["POSTS"]
    top = lambda n: 65 if n in F["ONMETAL"] else 63.5
    cov = F["COVER"]
    z = lambda n, q: top(n) + (1.6 if cov[0] < q[0] < cov[1] and cov[2] < q[1] < cov[3] else 0)
    cap = lambda q, z, r, plain, dome: C(*q, z, z + 1, r + 1) + C(*q, z + 1, z + 1 + dome, r) if D.in_skirt(q) else C(*q, z, z + plain, r)      # where water can stand: a closed cap nut on a silicone washer
    out["tray_stacks"] = bd.Compound([C(*q, 11.8, 62, 3.2) for q in st.values()] + [cap(q, z(n, q), 3.2, 2.6, 6.0) for n, q in st.items()])
    out["tray_posts"] = bd.Compound([C(*q, 0, 62, 4.6) for q in po.values()] + [cap(q, z(n, q), 4.6, 3.4, 8.0) for n, q in po.items()])
    out["rear_foam"] = B(D.F["JET"][1], X1, REAR[1] + 1.7, REAR[2] - 1.7, 82.9, PLATE + F["SILL"] - D.STRIP_IN)
    out["post_pads"] = bd.Compound([C(x, y, 63.5, 63.5 + F["PAD"], D.BLOCK_R) - C(x, y, 60, 70, F["PILLAR_R"]) for x, y in F["PILLARS"].values()])      # silicone 1.6, its 7 mm hole stretched round the post
    out["deck_foam"] = seal_ring(D.DECK_EDGE, DZ, DZ + D.SEAL["deep"])
    out["side_foam"] = B(139.7, 253.3, Y0, Y0 + FOAM, 82.9, PLATE + F["SILL"] - D.STRIP_IN)
    return out


def bought():
    """Bought and assembled parts, simplified; boards from their own STEP files."""
    out = {}
    out["right_fan"], out["left_fan"] = fan(BF, 38, 71.5, 2.2), fan(HF, 38, 71.5, 2.2)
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
    out["winding"] = C(AX, AY, PLATE + ci["winding"][0], PLATE + ci["winding"][1], 119.3) - C(AX, AY, 0, 200, 26.2)
    th = [B(*b) for b in F["THERMO"].values()]
    out["thermo_sink"], out["thermo_coil"], out["thermo_relay"] = bd.Compound([th[0], B(*F["CUTOFF"])]), th[1], th[2]
    for n, (x, y) in F["PILLARS"].items():
        out["post_" + n] = C(x, y, 16.7, 63.5 + F["POST_UP"], 4.0)
        out["lug_" + n] = C(x, y, 63.5 + F["POST_UP"], 63.5 + F["POST_UP"] + 5, 5)
    out.update(seals())
    e = F["EARTH_SCREW"]
    out["earth_screws"] = bd.Compound([C(*q, z, PLATE + F["SILL"], 1.5) + C(*q, PLATE + F["SILL"], PLATE + F["SILL"] + 2.4, 2.8) + C(*q, lo - 4.0, lo, 4.0) for q, z, lo in ((e["rear"], 77.0, 82.8), (e["left"], 80.0, PLATE))])      # stainless M3 x 12 and x 8; below: the lug, a washer, the nut
    out["cable_J4"] = rope(D.J4_PATH, D.J4_R)
    out["cable_J14_J16"], out["lead_air_bead"] = rope(D.J14_PATH, D.J14_R), rope(D.BEAD_PATH[:-2], D.BEAD_R)
    out["air_bead"] = rope(D.BEAD_PATH[-3:], D.AIR_BEAD["r"])                    # in its double sleeve; the end closed
    (a, b, h), (na, nb, nh), (x, y) = D.PLUG["body"], D.PLUG["nose"], D.J11
    zn = D.PLUG["z"]
    out["prog_plug"] = B(x - a / 2, x + a / 2, y - b / 2, y + b / 2, zn + nh, zn + nh + h) + B(x - na / 2, x + na / 2, y - nb / 2, y + nb / 2, zn, zn + nh)
    out["prog_pins"] = bd.Compound([C(x + u, y + v, zn - D.PLUG["pins"], zn, 0.45) for u, v in ((0, 3.81), (-1.02, -3.81), (1.02, -3.81))])
    out["prog_lead"], out["sound_lead"] = rope(D.PROG_PATH, 1.6), rope(D.SOUND_PATH, 1.2)
    x, z = D.PROG_XZ; a, b, h = D.PROG["body"]
    out["prog_socket"] = B(x - a / 2, x + a / 2, Y1 - h, Y1, z - b / 2, z + b / 2) + Cy(x, z, Y1 - 0.1, Y1 + 3.6, 3.0) + Cy(x, z, Y1 + D.PROG["web"], Y1 + D.PROG["web"] + 1.6, 4.0)
    y, z = D.SOUND_YZ; (r_, l_, rf, lf), (span, et), xf = D.SOUND["body"], D.SOUND["ears"], X0 + D.SOUND["foam"]
    ear = B(xf + l_ - et, xf + l_, y - 3.5, y + 3.5, z - 19.75, z + 19.75) - Cx(y, z - span / 2, X0, X0 + 40, 1.5) - Cx(y, z + span / 2, X0, X0 + 40, 1.5)
    out["sounder"] = Cx(y, z, xf, xf + lf, rf) + Cx(y, z, xf + lf - 0.1, xf + l_, r_) + ear
    out["board_standoffs"] = bd.Compound([C(*q, 0, 10, 3.2) for q in F["board_holes"].values()])
    x, y = F["STUD"]
    out["earth_stud"] = C(x, y, 65, 76, 4) + C(x, y, 59, 62, 4)
    iy, iz = D.INLET_YZ
    out["inlet"] = B(OUT[1], OUT[1] + 3, iy - 26.35, iy + 26.35, iz - 14.8, iz + 14.8) + bd.Pos(iy, OUT[1] - 9.4, iz) * bd.Rot(90, 0, 0) * bd.extrude(bd.RectangleRounded(32.1, 24, 3), 9.4, both=True) + B(OUT[1] - 28.8, OUT[1] - 18, iy - 11, iy + 11, iz - 9, iz + 9)
    x, zj = D.JACK_XZ
    out["jack_15V"] = Cy(x, zj, 276, Y1, 7) + Cy(x, zj, Y1, OUT[3], 5.5) + Cy(x, zj, OUT[3], OUT[3] + 2, 7)
    y, zj = D.PROBE_YZ; xs = OUT[0] + D.PROBE["deep"]                              # Amphenol 31-7059: 12.0 before its flange's back, 14.7 behind; nut and washer inside
    out["probe_socket"] = Cx(y, zj, xs - 1.2, xs, 6.35) + Cx(y, zj, xs - 12, xs - 1.1, 4.8) + ((Cx(y, zj, xs - 0.1, xs + 7.9, 4.7) - B(xs, xs + 9, y - 6, y + 6, zj - 6, zj - 3.95)) + Cx(y, zj, xs + D.PROBE["web"], xs + D.PROBE["web"] + 3.2, 7.0) + Cx(y, zj, xs + 7.8, xs + 10.2, 2.7) + Cx(y, zj, xs + 10.1, xs + 14.7, 1.05))
    out["magnet"] = C(*D.KNOB, D.MAGNET_Z, D.MAGNET_Z + 5, 5)
    x0, x1, y0, y1 = D.OLED
    zf = DZ - 0.2
    out["display"] = B(x0, x1, y0, y1, zf - 3.5, zf - 2.5) + B(x0 + 6.6, x0 + 36.2, y0 + 0.1, y1 - 0.1, zf - 2.5, zf) + B(x0 + 9, x0 + 34, y0 + 10, y1 - 10, zf - 6, zf - 3.5)
    x0, x1, y0, y1 = D.LENS
    x0, x1, y0, y1 = D.BUTTON_PAD
    out["button_seal"] = B(x0 + 0.2, x1 - 0.2, y0 + 0.2, y1 - 0.2, TOP - D.PAD_DEEP, TOP - D.PAD_DEEP + D.PAD_T)
    s = os.path.join(HERE, "board3d")
    turn = bd.Rot(0, 0, 90)                          # KiCad's STEP has y up: (x, -y) there is (y, x) here
    out["board_power"] = bd.Pos(0, 0, 10) * turn * bd.import_brep(s + "/section.brep")
    out["board_controller"] = bd.Pos(207 - 20, -25 - 20, 10) * turn * bd.import_brep(s + "/controller.brep")
    out["board_panel"] = bd.Pos(22 - 20, 7 + 20, D.UI_TOP - 1.6) * bd.import_brep(s + "/ui.brep")
    out["board_tab"] = bd.Pos(206 - 204, -30 + 47, TOP - D.WEB - 0.35 - 2.9) * bd.import_brep(s + "/tab.brep")
    return out


FLATS = {"base": (-3.2, 3.2), "lining": (62, 1.5), "shield": (63.5, 1.5), "cover": (65, 1.6), "jet_plate": (PLATE - 3.2, 3.2),
         **{"seat_" + n: (D.SZ, 3.2) for n in D.STRIPS}, **{"earth_strip_" + n: (PLATE + F["SILL"] - F["EARTH_T"], F["EARTH_T"]) for n in F["EARTH"]}}


def custom():
    out = {n: flat(n, *q) for n, q in FLATS.items()}
    out["jet_plate"] = out["jet_plate"].cut(*[C(*q, PLATE - 3.21, PLATE - 0.8, 4.5, 2.25) for q in D.HANG],      # heads flush below
                                          C(AX + D.EYE_DIMPLE[0] * math.sin(math.radians(D.EYE_TURN)), AY + D.EYE_DIMPLE[0] * math.cos(math.radians(D.EYE_TURN)), PLATE - 3.21, PLATE - 3.2 + D.EYE_DIMPLE[2], D.EYE_DIMPLE[1] / 2))
    x, y = AX, AY
    out["mica"] = bd.Pos(y, x) * bd.Rot(0, 0, 0) * flat("mica", D.GZ - 0.5, 0.5) if False else (B(AX - 126.5, AX + 126.5, AY - 126.5, AY + 126.5, D.GZ - 0.5, D.GZ) - C(AX, AY, 0, 200, D.MICA_HOLE / 2))
    x0, x1, y0, y1 = D.LENS
    out["lens"] = B(x0 + 0.2, x1 - 0.2, y0 + 0.2, y1 - 0.2, TOP - 3.1, TOP - 0.1)
    for n, (x, y) in F["PILLARS"].items():
        out["post_block_" + n] = bd.Pos(y, x) * flat("post_block", 63.5 + F["PAD"], F["BLOCK"])
    out["deck"] = deck()
    return out


def printed():
    out = walls()
    out.update(**{f"rail_{a}_{b}": rail(a == "right", b == "rear") for a in ("left", "right") for b in ("front", "rear")}, hood=hood(), duct=duct(), dam=dam(), cradle=cradle(), prog_bar=prog_bar(), baffle=baffle(), coil_duct=coil_duct(), lane_rail=lane_rail(), top_guide=top_guide(), rear_dam=rear_dam(), skirt=skirt(), drip_rim=drip_rim(), air_duct=air_duct(), rear_sill=rear_sill(), **{"post_fence_" + n: post_fence(n) for n in F["PILLARS"]}, sensor_dish=sensor_dish(), **{f"drain_pipe_{i + 1}": drain_pipe(q) for i, q in enumerate(D.DRAINS)})
    out.update(bars()); out.update(panel_parts())
    return out


def board_copies(root=HERE):
    """Which of board3d/*.brep are not from the board on file, and which carry no note of their board at all."""
    import hashlib
    sha = lambda f: hashlib.sha256(open(f, "rb").read()).hexdigest() if os.path.exists(f) else "missing"
    d = os.path.join(root, "board3d"); note = json.load(open(d + "/from.json"))
    old = [f"{n} is not from {q['board']} as it is now" for n, q in note.items() if sha(os.path.join(HERE, "..", q["board"])) != q["board_sha256"] or sha(os.path.join(d, n)) != q["copy_sha256"]]
    return old, sorted(f for f in os.listdir(d) if f.endswith(".brep") and f not in note)


def assembly():
    c, p, b = custom(), printed(), bought()
    if BREAK:
        p["cradle"] = bd.Pos(0, 0, 3) * p["cradle"]
    return c, p, b


if __name__ == "__main__":
    import boxcheck
    sys.exit(boxcheck.run(*assembly(), CHECK, BREAK, HERE))
