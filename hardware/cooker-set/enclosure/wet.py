#!/usr/bin/env python3
"""The makers' files against what spill.py assumes: ~/.local/share/temper/cadenv/bin/python wet.py [--sent] [--prove] (1 to 3 min). Every part we have made is read from its STEP or DXF file, not from box.py's memory;
only bought parts (foam, nuts, nylon screws, shims) come from box.py. --sent reads the copies in ../SEND, zip files included. Shapes are measured, no water is.
1. The rail, its skin and the trough over the mains inlet; the walls' tops, the deck on them and the foam between; holes in deck and walls that are not drawn.
2. Water on the jet plate, past broken glass: is the plate's edge closed all round, are the two outlets open and their floor no higher than spill.py says, does all of it cross an earthed strip? Is the foam behind the outlets there?
3. The tray: skirt, the coil air inlet's sill, nuts, the live posts' fences, the drain pipes from end to end and through their walls.
4. Below each overflow: does the wall stand back under the hem?
5. The grilles: slats and vanes there, and the right way round.
6. Walls, deck edge, trough and air duct again by flooding cuts through them, for holes nobody thought of (flood.py). 7. Every flat part's outline.
--prove spoils copies of the files, one fault of faults.py at a time, and passes only if each is found by the check meant for it. Exit 1 on any FAIL."""
import contextlib, io, math, os, shutil, sys, tempfile, zipfile
sys.dont_write_bytecode = True
import build123d as bd, ezdxf
from shapely.geometry import LineString, Point, Polygon, box as rect
from shapely.ops import unary_union
import box as M, dims as D, flood
from dims import F, OUT, TOP, DZ, PLATE, X0, X1, Y0, Y1

fails = 0
SEAL = M.seals()
SHIMS = [M.bar_shims()] + [M.C(*q, PLATE - 3, PLATE + 8, 2.3) for q in D.HANG]                 # and the nylon screws
RAILS = [f"rail_{a}_{b}" for a in ("left", "right") for b in ("front", "rear")]
WALLS = ["wall_front", "wall_rear", "wall_left", "wall_right"]
KEPT, FLOODS = {}, {}
PLANE = {"z": (lambda v: bd.Plane.XY.offset(v), lambda p: (p.Y, p.X)), "x": (lambda v: bd.Plane((0, v, 0), x_dir=(1, 0, 0), z_dir=(0, -1, 0)), lambda p: (p.X, p.Z)), "y": (lambda v: bd.Plane((v, 0, 0), x_dir=(0, 1, 0), z_dir=(1, 0, 0)), lambda p: (p.Y, p.Z))}


def check(ok, text):
    global fails
    fails += not ok
    print(("PASS " if ok else "FAIL ") + text)


def section(parts, v, axis="z"):
    """All solids cut square to an axis at v, as flat shapes: in (x, y) for z, (y, z) for x, (x, z) for y."""
    out, (plane, flat) = [], PLANE[axis]
    for s in parts:
        for q in s.solids():
            b = q.bounding_box()
            lo, hi = {"z": (b.min.Z, b.max.Z), "x": (b.min.Y, b.max.Y), "y": (b.min.X, b.max.X)}[axis]
            if lo < v < hi:
                for f in bd.section(q, section_by=plane(v)).faces():
                    ring = lambda w: [flat(p) for e in w.order_edges() for p in ([e @ 0] if e.geom_type == bd.GeomType.LINE else [e @ (k / 60) for k in range(60)])]
                    out.append(Polygon(ring(f.outer_wire()), [ring(w) for w in f.inner_wires()]).buffer(0))
    return unary_union(out)


class Files:
    """The files under one folder, with its step/ and cut/."""
    def __init__(self, root):
        self.root = root

    def __getitem__(self, name):
        if name in M.FLATS:
            p = os.path.join(self.root, "cut", name + ".dxf")
        else:
            p = os.path.join(self.root, "step", name + ".step")
        k = (name, open(p, "rb").read())
        if k not in KEPT:
            KEPT[k] = M.flat(name, *M.FLATS[name], root=self.root) if name in M.FLATS else bd.import_step(p)
        return KEPT[k]

    def rounds(self, name):
        msp = ezdxf.readfile(os.path.join(self.root, "cut", name + ".dxf")).modelspace()
        return [(e.dxf.center.x, -e.dxf.center.y, e.dxf.radius) for e in msp if e.dxf.layer == "CUT" and e.dxftype() == "CIRCLE"]


def sent():
    """The same folders, filled from ../SEND."""
    t = tempfile.mkdtemp(); S = os.path.join(D.HERE, "../SEND")
    os.makedirs(t + "/step"); os.makedirs(t + "/cut")
    put = lambda n, data: open(os.path.join(t, "step" if n.endswith(".step") else "cut", n), "wb").write(data)
    for d in ("2-printed-parts-mjf", "3-laminate-g10-g11", "4-metal", "5-plastic-mica-film"):
        for f in sorted(os.listdir(os.path.join(S, d))):
            p = os.path.join(S, d, f)
            if f.endswith(".zip"):
                with zipfile.ZipFile(p) as z:
                    for n in z.namelist():
                        put(os.path.basename(n), z.read(n))
            elif f.endswith((".dxf", ".step")):
                put(f, open(p, "rb").read())
    return t


def pieces(g):
    return [q for q in getattr(g, "geoms", [g]) if not q.is_empty]


def top_at(shape, u, below=1e9):
    """Highest solid on the upright line at u in a section, under the height `below`."""
    c = shape.intersection(LineString([(u, -20), (u, min(below, 200))]))
    return max([q.bounds[3] for q in pieces(c)] + [-99.0])


def some(bad, n=3):
    return "".join("; not " + b for b in bad[:n]) + (f" and {len(bad) - n} more" if len(bad) > n else "")


def rail(P):
    print("1. The rail")
    rails = [P[n] for n in RAILS]
    cut = {h: section(rails, TOP + h) for h in (0.3, 3.0, 6.7)}
    wrong, n, through = [], 0, []
    for side, (a, b) in {"front": (OUT[2] + 9, OUT[3] - 9), "rear": (OUT[2] + 9, OUT[3] - 9), "left": (OUT[0] + 9, OUT[1] - 9), "right": (OUT[0] + 9, OUT[1] - 9)}.items():
        t = D.RAIL_T[side]
        at = {"front": lambda s, d: (OUT[0] + t - d, s), "rear": lambda s, d: (OUT[1] - t + d, s), "left": lambda s, d: (s, OUT[2] + t - d), "right": lambda s, d: (s, OUT[3] - t + d)}[side]
        ends = [e for q in D.OVERFLOW.get(side, []) for e in q]
        for k in range(int(b - a) + 1):
            s = a + k
            if min([abs(s - e) for e in ends] + [abs(s - D.RAIL_JOINT[side] - g) for g in (-4, 4)]) < 0.6:
                continue
            want = D.rail_top(side, s); n += 1
            got = max([h for h, q in cut.items() if any(q.contains(Point(at(s, d))) for d in (0.7, t / 2, t - 0.5))] + [0.0])
            if (got > 0) != (want > 0) or (want > 0 and got < want - 0.4):
                wrong.append(f"{side} at {s:.0f}: {got:.1f}, {want:.0f} wanted")
        j = D.RAIL_JOINT[side]
        for k in range(-120, 121):                                                            # looking straight across: something solid on every line
            s = j + k / 20
            across = LineString([at(s, 0.05), at(s, t - 0.05)])
            if not all(q.intersects(across) for q in cut.values()):
                through.append(side); break
    check(not wrong, f"rail as high as rail_top() says at {n} places" + some(wrong))
    check(not through, "no straight way through the four joints" + some(through))

    IN_ = (OUT[0] + D.RAIL_T["front"], OUT[1] - D.RAIL_T["rear"], OUT[2] + D.RAIL_T["left"], OUT[3] - D.RAIL_T["right"])      # the rail's inner outline; its corners have a radius of 5
    low = []
    for name, x, y, u, v in (("front left", IN_[0] + 5, IN_[2] + 5, -1, -1), ("front right", IN_[0] + 5, IN_[3] - 5, -1, 1), ("rear left", IN_[1] - 5, IN_[2] + 5, 1, -1), ("rear right", IN_[1] - 5, IN_[3] - 5, 1, 1)):
        for k in range(0, 91, 5):
            on = [Point(x + u * d * math.cos(math.radians(k)), y + v * d * math.sin(math.radians(k))) for d in (5.8, 7.4)]              # the screws' heads cut into its inner side
            if not all(any(c.contains(q) for q in on) for c in cut.values()):
                low.append(f"{name}, {k} degrees round"); break
    check(not low, "and round all four corners" + some(low))

    miss = []
    for z in (DZ - 1.2, DZ + 1.0, DZ + 4.5):                                                  # the skin that hangs over the seam: over the wall's top, the foam, the deck's edge
        q = section(rails, z); x0, x1, y0, y1 = OUT; e = 0.8; m = 8.0
        way = [("front", x0 + e, y) for y in range(int(y0 + m), int(y1 - m))] + [("rear", x1 - e, y) for y in range(int(y0 + m), int(y1 - m))] + [("left", x, y0 + e) for x in range(int(x0 + m), int(x1 - m))] + [("right", x, y1 - e) for x in range(int(x0 + m), int(x1 - m))]
        way += [("corner", cx + a * (m - e) * math.cos(math.radians(k)), cy + b * (m - e) * math.sin(math.radians(k))) for cx, cy, a, b in ((x0 + m, y0 + m, -1, -1), (x0 + m, y1 - m, -1, 1), (x1 - m, y0 + m, 1, -1), (x1 - m, y1 - m, 1, 1)) for k in range(0, 91, 6)]
        for side, x, y in way:
            along = y if side in ("front", "rear") else x
            if side in D.RAIL_JOINT and min(abs(along - D.RAIL_JOINT[side] - g) for g in (-4, 4)) < 0.6:
                continue
            if z < DZ and any(a - 1 < c < b + 1 for a, b, c, on in ((*D.NO_LAP["rear"], y, side == "rear" or (side == "corner" and x > x1 - m)), (*D.NO_LAP["left"], x, side == "left")) if on):
                continue
            if not q.contains(Point(x, y)):
                miss.append(f"{side} at {along:.0f}, {z - DZ:+.1f} from the wall's top")
    check(not miss, "its skin hangs before the seam all round, on all four sides, over the foam and the deck's edge, and past the wall's top everywhere but over the coil's outlets and the inlet" + some(miss))

    r, g = P["rail_left_rear"], D.TROUGH; o = D.OPENINGS["mains inlet"]; x1 = OUT[1]
    (a, b), (za, zb), (w, top), (sa, sb), (pa, pb, pz) = (g[k] for k in ("y", "z", "lip", "shelf", "apron"))
    xi = x1 - D.RAIL_T["rear"]; wide = D.RAIL_T["rear"] - g["inner"]
    at = {"deep part": x1 + (g["out"] - w) / 2, "shelf": xi + g["inner"] + wide / 2, "inner wall": xi + g["inner"] / 2, "outer wall": x1 + g["out"] - w / 2, "apron": x1 + (pa + pb) / 2}
    cuts = {k: section([r], x, "x") for k, x in at.items()}
    want = {"deep part": lambda y: za + (zb - za) * (y - a) / (b - a), "shelf": lambda y: TOP + (sa + sb) / 2, "inner wall": lambda y: TOP + D.RAIL, "outer wall": lambda y: TOP + top}
    bad = [f"{k} at {y}: {top_at(cuts[k], y + 0.01) - TOP:.1f} over the deck, {h(y + 0.01) - TOP:.1f} wanted" for k, h in want.items() for y in range(int(a) + (1 if k in ("deep part", "outer wall") else 7), int(b - w)) if abs(top_at(cuts[k], y + 0.01) - h(y + 0.01)) > 0.2]
    for k in ("deep part", "shelf"):                                            # closed at the right
        if top_at(cuts[k], b - w / 2) < TOP + top - 0.2:
            bad.append(f"{k}, not closed at its right end")
    for y in range(int(a) + 1, int(b)):                                         # no hole in its floor, and the apron under it
        c = [p.bounds for p in pieces(cuts["apron"].intersection(LineString([(y + 0.01, 0), (y + 0.01, 200)])))]
        if not c or abs(c[0][1] - pz) > 0.2 or len(c) != 1:
            bad.append(f"apron before the seam at {y}")
    end = section([r], a + 0.5, "y")
    if end.intersects(rect(x1 + 0.1, za + 0.2, x1 + g["out"] - w - 0.1, TOP + top)):
        bad.append("its left end, which is shut")
    check(not bad and pz - o[3] >= 3 and o[1] - a >= 4, f"the trough over the mains inlet is whole and open: floor {za - TOP:+.1f} to {zb - TOP:+.1f} from the deck's top, falling to the left end, {o[1] - a:.1f} beyond the inlet's flange; shelf, both walls and the closed end as spill.py takes them. Its apron hangs before the seam, {pz - o[3]:.1f} over the flange; 4 and 3 wanted" + some(bad))

    bad = []
    for n, axis, v, s0, s1 in (("wall_rear", "x", X1 + 0.8, OUT[2] + 9, OUT[3] - 9), ("wall_front", "x", X0 - 0.8, OUT[2] + 9, OUT[3] - 9), ("wall_left", "y", Y0 - 0.8, X0 + 30, X1 - 20), ("wall_right", "y", Y1 + 0.8, X0 + 30, X1 - 20)):
        q = section([P[n]], v, axis)
        miss = [s for s in range(int(s0), int(s1)) if abs(top_at(q, s + 0.5) - DZ) > 0.15] if not q.is_empty else [0]
        bad += [f"{n} at {miss[0]}, {len(miss)} mm of it"] if miss else []
    check(not bad, "the walls reach up to the deck all along, under the rail" + some(bad))

    a, b = D.SLIM["left"]; c, d = D.SLIM["rear"]; SLIM = [rect(a - 0.1, OUT[2] - 1, b + 0.1, OUT[2] + 12), rect(OUT[1] - 12, c - 0.1, OUT[1] + 1, d + 0.1)]      # the foam is narrower there
    dk, seat, step = [P["deck"]], [], []
    for side, axis, lo, hi in (("front", "x", OUT[2], OUT[3]), ("rear", "x", OUT[2], OUT[3]), ("left", "y", OUT[0], OUT[1]), ("right", "y", OUT[0], OUT[1])):
        e, k = {"front": (OUT[0], 1), "rear": (OUT[1], -1), "left": (OUT[2], 1), "right": (OUT[3], -1)}[side]
        for inside, z, out in ((D.SEAL["to"] + 0.5, DZ, seat), ((D.DECK_EDGE + D.SEAL["to"]) / 2, DZ + D.SEAL["deep"], step)):
            q = section(dk, e + k * inside, axis)
            for s in range(int(lo) + 10, int(hi) - 9):
                c = [p.bounds[1] for p in pieces(q.intersection(LineString([(s, 0), (s, 200)])))]
                if not c or abs(min(c) - z) > 0.15:
                    out.append(f"{side} at {s}, " + (f"{min(c) - z:+.1f}" if c else "no deck"))
    check(not seat, "the deck's underside lies on the walls' tops all round, within 0.15" + some(seat))
    ring_ = lambda d: rect(OUT[0] + d, OUT[2] + d, OUT[1] - d, OUT[3] - d).buffer(-(8 - d)).buffer(8 - d, 24)
    bears = section([P[n] for n in WALLS], DZ - 0.05); thin = []
    for side, axis, lo, hi in (("front", 0, OUT[2], OUT[3]), ("rear", 1, OUT[2], OUT[3]), ("left", 2, OUT[0], OUT[1]), ("right", 3, OUT[0], OUT[1])):
        for s in range(int(lo) + 12, int(hi) - 11):
            ray = lambda p, q: LineString([(OUT[axis] + (1 - 2 * axis) * p, s), (OUT[axis] + (1 - 2 * axis) * q, s)] if axis < 2 else [(s, OUT[axis] + (5 - 2 * axis) * p), (s, OUT[axis] + (5 - 2 * axis) * q)])
            slim = any(q.contains(ray(3, 3.1)) for q in SLIM); to = D.SEAL["slim"] if slim else D.SEAL["to"]
            f, k = bears.intersection(ray(D.DECK_EDGE, to)).length, bears.intersection(ray(to, 9)).length
            if any(math.dist(ray(9, 9.1).coords[0], q) < 6 for q in D.DECK_SCREWS):
                continue                                                        # beside a screw's insert
            if f < (1.9 if slim else 2.1) or k < (0.95 if slim else 2.0):
                thin.append(f"{side} at {s}: foam on {f:.1f}, deck on {k:.1f}")
    for name, cx, cy, u, v in (("front left", OUT[0] + 8, OUT[2] + 8, -1, -1), ("front right", OUT[0] + 8, OUT[3] - 8, -1, 1), ("rear left", OUT[1] - 8, OUT[2] + 8, 1, -1), ("rear right", OUT[1] - 8, OUT[3] - 8, 1, 1)):
        for k in range(3, 90, 3):
            at = lambda d: (cx + u * (8 - d) * math.cos(math.radians(k)), cy + v * (8 - d) * math.sin(math.radians(k)))
            slim = any(q.intersects(LineString([at(2.4), at(6.7)])) for q in SLIM)
            f = min(bears.intersection(LineString([at(D.DECK_EDGE), at(D.SEAL["slim" if slim else "to"])])).length, 9); k_ = bears.intersection(LineString([at(D.SEAL["to"]), at(7.9)])).length
            if f < (1.3 if slim else 2.1) or k_ < (0.0 if slim else 2.0):
                thin.append(f"{name} corner, {k} degrees round: foam on {f:.1f}, deck on {k_:.1f}")
    check(not thin, "all round, corners too, where the rail laps over the wall the foam lies on 2.1 of its top or more and the deck on 2.0 or more; over the coil's outlets and the inlet on 1.9 and 0.95" + some(thin))
    bed = ring_(D.DECK_EDGE + 0.1).difference(ring_(D.SEAL["to"] - 0.1)).difference(unary_union([ring_(D.SEAL["slim"] - 0.1).intersection(q) for q in SLIM]))
    void = bed.difference(section([SEAL["deck_foam"]], DZ + D.SEAL["deep"] / 2)).area
    check(not step and void < 2, f"in its underside's edge the step for the foam is {D.SEAL['deep']:.1f} deep all round, and foam fills it" + some(step) + ("" if void < 2 else f"; {void:.0f} mm2 without foam"))
    bad = []
    for z in (TOP - 1.0, DZ + 2.6):
        known = unary_union([rect(D.OPENING[0], D.OPENING[2], D.OPENING[1], D.OPENING[3]), rect(*[(D.LENS if z > TOP - 2 else D.WINDOW)[i] for i in (0, 2, 1, 3)]), *[Point(q).buffer(4.7) for q in D.DECK_SCREWS], *[Point(q).buffer(6.6) for q in D.BUTTONS]]
                            + ([rect(D.TAB_POCKET[0], D.TAB_POCKET[2], D.TAB_POCKET[1], D.TAB_POCKET[3])] + [Point(q[:2]).buffer(1.8) for q in [*D.HANG, *D.UI_POSTS, *D.TAB_SCREWS]] if z < TOP - 2 else [])).buffer(0.2)
        odd = ring_(D.DECK_EDGE + 0.2).difference(section(dk, z)).difference(known)
        bad += [f"{q.centroid.x:.0f}, {q.centroid.y:.0f}, {q.area:.1f} mm2" for q in pieces(odd) if q.area > 0.3]
    check(not bad, "no hole in the deck but those drawn: glass, window, buttons, screws; the display's and the knob's pockets have their floors" + some(bad))

    bad = []
    for side, axis, e, k, lo, hi in (("front", "x", OUT[0], 1, OUT[2], OUT[3]), ("rear", "x", OUT[1], -1, OUT[2], OUT[3]), ("left", "y", OUT[2], 1, OUT[0], OUT[1]), ("right", "y", OUT[3], -1, OUT[0], OUT[1])):
        known = []
        for a, b, z0, z1 in M.VENTS[side]:
            known.append(rect(a - 0.3, z0 - 2.6, b + 0.3, z1 + 0.3))
        if side == "rear":
            known.append(rect(D.INLET_YZ[0] - 26.35, D.INLET_YZ[1] - 14.8, D.INLET_YZ[0] + 26.35, D.INLET_YZ[1] + 14.8))      # its flange covers these
        if side == "right":
            known += [Point(D.JACK_XZ).buffer(7), Point(D.PROG_XZ).buffer(D.PROG["recess"] + 0.1)]      # the programming socket's nut and cap fill its recess
        if side == "front":
            (sy, sz), (sw, sh) = D.SOUND_YZ, D.SOUND["open"]
            known += [Point(D.PROBE_YZ).buffer(D.PROBE["bore"][1] + 0.1), rect(sy - sw / 2 - 0.3, sz - sh / 2 - 2.6, sy + sw / 2 + 0.3, sz + sh / 2 + 0.3)]      # the food probe's pocket, closed by its socket (below), and the sounder's louvres, closed behind by its face
        q = unary_union([section([P[n] for n in WALLS], e + k * d, axis) for d in (1.2, D.W - 1.2)]).buffer(0.12, join_style=2)      # the left wall has a recess for the heatsink on its inside
        odd = rect(lo + D.W + 1, 0.3, hi - D.W - 1, DZ - 0.3).difference(q).difference(unary_union(known))
        bad += [f"{side} at {p.centroid.x:.0f}, {p.centroid.y:.0f} up, {p.bounds[2] - p.bounds[0]:.1f} x {p.bounds[3] - p.bounds[1]:.1f}" for p in pieces(odd) if p.area > 0.3]
    check(not bad, "no hole in the four walls but the grilles and what inlet, 15 V jack, the two sockets and the sounder cover" + some(bad))
    bad = []
    pw, (b0, b1), seat = D.PROBE, D.PROBE["bore"], OUT[0] + D.PROBE["deep"]
    q = section([P["wall_front"]], seat + pw["web"] / 2, "x")                       # the pocket's floor: whole but for the socket's own hole
    gone = Point(D.PROBE_YZ).buffer(b1 + pw["wall"] - 0.4).difference(q.buffer(0.05)).difference(Point(D.PROBE_YZ).buffer(pw["hole"] / 2 + 0.1))
    bad += [f"its floor, {gone.area:.1f} mm2"] if gone.area > 0.3 else []
    low = lambda x: max(g.bounds[3] for g in pieces(section([P["wall_front"]], x, "x").intersection(rect(D.PROBE_YZ[0] - 0.5, D.PROBE_YZ[1] - 20, D.PROBE_YZ[0] + 0.5, D.PROBE_YZ[1]))))
    a, b = low(OUT[0] + 0.5), low(seat - 0.5)
    bad += [f"its floor falls inward, {a:.1f} at the face and {b:.1f} at the back"] if b < a + 0.5 else []
    check(not bad, f"the food probe's pocket has a whole floor behind the socket's flange and falls {b - a:.1f} to the outside" + some(bad))


def plate(P):
    print("2. Water on the jet plate")
    ring_ = ["bar_front", "bar_right", "bar_rear", "bar_left_front", "bar_left_rear", "spacer_rear_1", "spacer_rear_2", "air_duct", "rear_sill"] + WALLS
    dam = [P[n] for n in ring_] + [SEAL["rear_foam"], SEAL["side_foam"], P["earth_strip_rear"], P["earth_strip_left"]] + SHIMS
    start = Point(294, 60)
    edge = {"front edge": Point(13.3, 100), "right edge": Point(150, 285.5), "left edge, front part": Point(70, 8.1), "left rear corner": Point(303, 5), "right rear corner": Point(303, 281), "gap at the rear wall": Point(310.8, 100), "beside the rear outlet": Point(310.8, 196), "beside the left outlet": Point(100, -30), "behind the left outlet": Point(270, -30)}
    domain = rect(OUT[0] + 0.3, OUT[2] + 0.3, OUT[1] - 0.3, OUT[3] - 0.3)        # the box with its walls, not the room outside, or water would come back in by the mains inlet's hole
    for h in (0.3 + 0.5 * k for k in range(14)):
        free = domain.difference(section(dam, PLATE + h).buffer(0.25, join_style=2))
        lake = next((g for g in pieces(free) if g.contains(start)), Point(0, 0))
        low = h < F["SILL"]
        got = [n for n, q in edge.items() if lake.contains(q) and (low or n != "gap at the rear wall")]
        if low:
            got += [n for n, q in {"the rear outlet": rect(299.4, 11, X1, 189), "the left outlet": rect(141, Y0, 252, 7)}.items() if lake.intersects(q)]
        check(not got, f"{h:.1f} above the plate: " + ("closed all round" if low else "the only ways out are the two outlets in the walls") + ("; but it also reaches: " + ", ".join(got) if got else ""))

    for what, wall, floor in (("rear", "wall_rear", "rear_sill"), ("left", "wall_left", "air_duct")):
        g0, g1 = (F["GRILLES"][f"{what} grille (coil out)"][2:4] if what == "rear" else F["GRILLES"][f"{what} grille (coil out)"][:2])
        e = F["EARTH"][what]
        solid = [P[wall], P[floor], P["earth_strip_" + what], SEAL["rear_foam" if what == "rear" else "side_foam"]]
        line = (lambda s: LineString([(299.0, s), (OUT[1], s)])) if what == "rear" else (lambda s: LineString([(s, 13.6), (s, OUT[2])]))
        n = max(1, round((g1 - g0) / M.STEP))
        stands = [(g0 + (g1 - g0) * k / n, M.POST / 2 + 0.6) for k in range(1, n)]
        shut = []
        for h in (0.15, 0.5, 0.85):                                           # just over the floor: nothing across the way but the louvres' own posts
            q = section(solid, PLATE + F["SILL"] + h)
            shut += [f"{s:.0f}, {h} over the floor" for s in (g0 + 0.8 + 0.5 * k for k in range(int(2 * (g1 - g0) - 3))) if min(abs(s - c) - w for c, w in stands) > 0 and q.intersects(line(s))]
        crest, least, thru = -99.0, 99.0, []
        for s in (g0 + 7, (g0 + g1) / 2 + 9, g1 - 12):                          # upright cuts along the way out: the highest floor on it, and no hole in it
            q = section(solid + [P["jet_plate"]], s, "y" if what == "rear" else "x")
            for k in range(170 if what == "rear" else 850):
                u = 299.8 + 0.1 * k if what == "rear" else 13.2 - 0.1 * k
                if (u > OUT[1] - 0.05) if what == "rear" else (u < OUT[2] + 0.05):
                    break
                z = top_at(q, u, PLATE + F["SILL"] + 0.7)
                crest = max(crest, z - PLATE)
                if (u < X1 - 0.5) if what == "rear" else (u > Y0 + 0.5):
                    least = min(least, z - PLATE)
                if z < PLATE - 1 and not thru:
                    thru.append(f"{u:.1f}")
        thru = [t for t in thru if not (X1 - 0.45 < float(t) < X1 + 0.01 if what == "rear" else Y0 - 0.01 < float(t) < Y0 + 0.45)]                  # the strip ends 0.4 short of the wall, over the foam
        c = X1 + D.W / 2 if what == "rear" else Y0 - D.W / 2
        lo, hi = PLATE - 0.8, PLATE + F["OUTLET"]
        face = rect(g0, lo, g1, hi)
        q = section([P[wall]], c, "x" if what == "rear" else "y")
        open_ = face.difference(q).area / 100
        want = 0.65 * (F["OUTLET"] - F["SILL"]) * (g1 - g0) / 100
        check(not shut and not thru and crest <= F["SILL"] + 0.12 and least >= F["SILL"] - 0.35 and open_ >= want, f"{what} outlet: the way out is {open_:.1f} cm2 open in the wall's middle, {want:.1f} wanted, and its floor {least:.1f} to {crest:.1f} over the plate up to there; {F['SILL']} wanted, 0.3 less at the strip's edge" + some(shut) + some([f"closed under {t}" for t in thru]))
        strip = section([P["earth_strip_" + what]], PLATE + F["SILL"] - F["EARTH_T"] / 2)
        cheeks = section([P[floor]], PLATE + 3.0)
        side = [q.bounds for q in pieces(cheeks)]
        i = 1 if what == "rear" else 0
        a, b = min([q[i + 2] for q in side] or [0]), max([q[i] for q in side] or [0])              # faces of the two cheeks
        bad = [f"{s:.1f}" for s in (a + 0.05 + 0.25 * k for k in range(int(4 * (b - a)))) if strip.intersection(line(s)).length < 4 and min(s - a, b - s) > 0.6]
        rest = strip.intersection(section([P[floor]], PLATE + F["SILL"] - F["EARTH_T"] / 2)).area
        over = strip.bounds[2] - X1 if what == "rear" else Y0 - strip.bounds[1]
        check(b - a > 100 and not bad and rest < 1 and -0.6 <= over <= 0, f"{what} outlet: the earthed strip lies flush across all {b - a:.0f} of its floor, 0.6 or less from each cheek, and covers the foam to {-over:.1f} from the wall: nothing leaves without crossing it" + some(bad) + ("" if rest < 1 else "; its bed in the floor is not cut"))
        z = 84.4                                                                # through the foam, half way up
        q = section([P["rear_sill"], P["jet_plate"]] if what == "rear" else [P["air_duct"]], z)
        inner = X1 if what == "rear" else Y0
        gaps, empty = [], []
        foam = section([SEAL["rear_foam" if what == "rear" else "side_foam"]], z)
        for s in (g0 + 0.5 + k for k in range(int(g1 - g0))):
            ray = LineString([(inner - 9, s), (inner, s)]) if what == "rear" else LineString([(s, inner), (s, inner + 9)])
            hit = [p.bounds for p in pieces(q.intersection(ray))]
            gap = (inner - max(h[2] for h in hit) if what == "rear" else min(h[1] for h in hit) - inner) if hit else 9.0
            gaps.append(gap)
            if ray.intersection(foam).length < gap - 0.1:
                empty.append(f"at {s:.0f}")
        check(not empty and max(gaps) <= 3.2 and min(gaps) >= 2.5, f"{what} outlet: foam fills the slot of {min(gaps):.1f} to {max(gaps):.1f} between the wall and what stands before it, all along; 5 thick when free" + some(empty))
    holes = P.rounds("jet_plate")
    lid = section(dam, PLATE + 0.5)
    screw = F["EARTH_SCREW"]["rear"]
    loose = [h for h in holes if not D.in_skirt(h[:2], 1.2 + h[2]) and math.dist(h[:2], screw) > 0.1 and not lid.covers(Point(h[:2]).buffer(h[2] + 1).difference(Point(h[:2]).buffer(h[2] + 0.1)))]
    check(not loose, f"of the jet plate's {len(holes)} round holes {sum(D.in_skirt(h[:2], 1.2 + h[2]) for h in holes)} open over the tray, inside the skirt; each other one is under a bar, a spacer or the sill, or holds the strip's screw" + some([f"{h[0]:.0f}, {h[1]:.0f}" for h in loose]))


def tray(P):
    print("3. The tray")
    m0, m1, za, zb, zt = F["MOUTH"]
    sk = P["skirt"]
    ring = [sk, P["coil_duct"]]
    hull = Polygon(D.SKIRT).buffer(1.5, join_style=2)
    bad = []
    for z in (65.2 + 0.5 * k for k in range(int(2 * (D.SKIRT_TOP - 65.3)) + 1)):
        gates = [rect(12, D.WIRE_GAP[0] - 0.3, 20, D.WIRE_GAP[1] + 0.3)] if z > D.SKIRT_TOP - D.WIRE_GAP[2] - 0.1 else []
        if zb - 0.1 < z < zt + 0.1:                                             # above the sill the inlet is open; it falls to the right
            gates.append(rect(12, max(m0, m0 + (za - z) / (za - zb) * (m1 - m0)) - 3, 20, m1 + 0.3))
        free = rect(-29, -37, 311, 289).difference(unary_union([section(ring, z).buffer(0.05, join_style=2), *gates]))
        lake = next((g for g in pieces(free) if g.contains(Point(60, 150))), rect(-29, -37, 311, 289))
        if lake.difference(hull).area > 1:
            bad.append(f"{z - 65:.1f} over the shield")
    check(not bad, f"the skirt holds water all round, from the shield to {D.SKIRT_TOP - 65:.1f} over it, but for the coil's air inlet and the wires' notch above their sills" + some(bad))
    q = section([sk], D.SKIRT[0][0], "x")
    off = [f"at {y}: {top_at(q, y, zt - 0.5) - 65:.1f}" for y in range(int(m0) + 1, int(m1)) if min(abs(y - m) for m in F["MULLIONS"]) > 1.5 and abs(top_at(q, y, zt - 0.5) - za - (zb - za) * (y - m0) / (m1 - m0)) > 0.15]
    check(not off, f"the coil air inlet's sill stands {za - 65:.1f} over the shield at its left end and {zb - 65:.1f} at its right, as spill.py takes it" + some(off))

    fast = [h for h in P.rounds("shield") if D.in_skirt(h[:2], -h[2])]
    c, cc = F["COVER"], F["COVER_CUT"]
    nuts = [SEAL["tray_stacks"], SEAL["tray_posts"]]
    bad = []
    for x, y, r in fast:
        z = 65 + (1.6 if c[0] < x < c[1] and c[2] < y < c[3] and not (x > cc[0] and y < cc[3]) else 0)
        seat, dome = section(nuts, z + 0.5), section(nuts, z + 6.5)
        if not seat.covers(Point(x, y).buffer(r + 1.2).difference(Point(x, y).buffer(r - 0.2))) or not dome.covers(Point(x, y).buffer(1)):
            bad.append(f"{x:.0f}, {y:.0f}")
    check(len(fast) == 6 and not bad, f"{len(fast)} fasteners go through the shield where water can stand; each has a closed nut on a washer" + some(bad))

    lining, jets, bad = P.rounds("lining"), P.rounds("jet_plate"), []
    inside = []
    for n, (x, y) in F["PILLARS"].items():
        f = P["post_fence_" + n]; b = f.bounding_box()
        rings = [section([f], z) for z in (63.6 + 0.5 * k for k in range(int(2 * (F["POST_UP"] - 0.2)) + 1))]
        if abs(b.min.Z - 63.5) > 0.05 or b.max.Z < 63.5 + F["POST_UP"] - 0.05 or any(q.geom_type != "Polygon" or len(q.interiors) != 1 or not Polygon(q.interiors[0]).contains(Point(x, y).buffer(D.BLOCK_R + 0.5)) for q in rings):
            bad.append(f"{n}'s, which is not a whole ring from the lining to the post's top"); continue
        inside.append(Polygon(rings[0].interiors[0]))
        if not section([P["cover"]], 65.8).disjoint(rings[0]):
            bad.append(f"{n}'s, which meets the G10 sheet")
        over = [h for h in jets if math.dist(h[:2], (x, y)) < F["FENCE"][0] + h[2] - 0.01]
        if over:
            bad.append(f"{n}'s: a hole of the jet plate lies over it at {over[0][0]:.0f}, {over[0][1]:.0f}")
    line = LineString(M.DRIP_RIM).buffer(0.4, cap_style="flat", join_style="mitre")
    gone = [f"whole at {z - 63.5:.1f} over the lining" for z in (63.6 + 0.5 * k for k in range(10)) if line.difference(section([P["drip_rim"]], z)).area > 0.05]
    check(not gone, "the drip rim before the transistors stands without a gap, 5 high from end to end" + some(gone))
    s = F["SLOT"]
    stray = [h for h in lining if s[0] < h[0] < s[1] and s[2] < h[1] < s[3] and not any(q.contains(Point(h[:2]).buffer(h[2])) for q in inside)]
    bad += [f"the lining's hole at {h[0]:.0f}, {h[1]:.0f}, in the shield's opening outside a fence" for h in stray]
    check(not bad, "in the shield's opening every hole of the lining (posts, block screws) lies inside a whole fence as high as the post, and no jet hole over one" + some(bad))

    pipes = [P[f"drain_pipe_{i + 1}"] for i in range(len(D.DRAINS))]
    k, bad = D.PIPE, []
    small, big = math.pi / 4 * k["nozzle"] ** 2, (k["bore"][0] - k["bore"][1]) * k["bore"][1] + math.pi / 4 * k["bore"][1] ** 2
    for i, (p, q) in enumerate(zip(pipes, D.DRAINS)):
        b = p.bounding_box()
        if abs(b.min.Z - k["end"]) > 0.05 or not 64.5 < b.max.Z <= 65:
            bad.append(f"the one at {q[0]}, {q[1]}: it reaches from {b.min.Z:.1f} to {b.max.Z:.1f}"); continue
        z = k["end"] + 0.1
        while z < 64.65:
            g = section([p], z)
            if z < k["end"] + k["notch"][1]:
                ok = not g.buffer(-0.01).intersects(Point(q).buffer(k["nozzle"] / 2 - 0.1))
            else:
                ok = g.geom_type == "Polygon" and len(g.interiors) == 1 and Polygon(g.interiors[0]).contains(Point(q)) and Polygon(g.interiors[0]).area > 0.97 * (small if z < k["end"] + k["taper"] else big) and LineString(g.exterior.coords).distance(LineString(g.interiors[0].coords)) > 1.15
            if not ok:
                bad.append(f"the one at {q[0]}, {q[1]}, {z:.0f} over the base's top"); break
            z += 1.0
    check(not bad, f"three pipes are open and their walls 1.15 thick at least, looked at every millimetre from the shield to {-k['end'] - F['BASE']:.1f} under the base" + some(bad))
    base = section([P["base"]], -1.6)
    gap = min(base.distance(section([p], z)) for p in pipes for z in (-3.1, -1.6, -0.1))
    check(gap >= 0.8, f"they stand {gap:.1f} clear in the base's holes")
    near = min(section(pipes, 11).distance(rect(0, 0, 290, 190)), section(pipes, 11).distance(rect(-25, 207, 181, 283)))
    check(near >= 1.8, f"and {near:.1f} beside the nearest board; 1.8 wanted. Their wall is {k['wall']} of nylon")


def drips(P):
    print("4. Below the overflows")
    z = DZ - D.DEEP_HEM - 1.2
    face, hem = section([P[n] for n in WALLS], z), section([P[n] for n in RAILS], DZ - D.DEEP_HEM + 0.3)
    miss = []
    for side, spans in D.OVERFLOW.items():
        for a, b in spans:
            for k in range(int((b - a) / 4) + 1):
                s = a + 4 * k
                at = lambda d: {"rear": (OUT[1] - d, s), "left": (s, OUT[2] + d), "right": (s, OUT[3] - d)}[side]
                if face.intersects(Point(at(0.5)).buffer(0.3)) or not hem.contains(Point(at(0.8))):
                    miss.append(f"{side} at {s:.0f}")
    j = D.JACK_XZ[0]
    if hem.intersects(rect(j - 9, OUT[3] - 3, j + 9, OUT[3] + 1)):
        miss.append("over the 15 V jack, where it should be short")
    check(not miss, f"the hem hangs {D.DEEP_HEM:.0f} over the wall there and the wall's face starts {D.DRIP} lower; over the 15 V jack it is short, so that nothing runs along it to there" + some(miss))


def louvres(P):
    print("5. The grilles")
    fan = M.VENTS["front"][0]
    for side, vents in M.VENTS.items():
        for v in vents:
            if v is fan:
                continue
            a0, a1, z0, z1 = v; n = max(1, round((a1 - a0) / M.STEP)); thru = []
            e, k = {"front": (OUT[0], 1), "rear": (OUT[1], -1), "left": (OUT[2], 1)}[side]
            for i in range(n):
                s = a0 + (a1 - a0) * (i + 0.5) / n
                q = section([P["wall_" + side]], s, "y" if side in ("front", "rear") else "x")
                z = z0 + 0.3
                while z < z1 + 1.5:                                             # drops that fall inward, 70 degrees from upright, starting at the wall's face
                    if not q.intersects(LineString([(e - k * 0.5, z), (e + k * (D.W + 0.5), z - (D.W + 1) * math.tan(math.radians(20)))])):
                        thru.append(f"at {s:.0f}, {z:.0f} up"); break
                    z += 0.25
            check(not thru, f"{side} wall, {a0:.0f} to {a1:.0f}, {z0:.0f} up: its slats stop every drop that falls 70 degrees from upright or steeper: they are there and slope to the outside" + some(thru))
    a0, a1, z0, z1 = fan; v = F["VANES"]; w = [P["wall_front"]]
    see, wide = [], 0.0
    for z in (z0 + (k + 0.5) * v["ties"][0] for k in (2, 5, 8, 11, 13)):                      # between two slats
        q = section(w, z)
        for k in range(int((a1 - a0) / 0.1) + 1):
            if not q.intersects(LineString([(OUT[0] - 1, a0 + 0.1 * k), (OUT[0] + v["deep"] + 1, a0 + 0.1 * k)])):
                see.append(f"at {a0 + 0.1 * k:.0f}, {z:.0f} up"); break
        free = rect(OUT[0], a0 - 0.5, OUT[0] + v["deep"], a1 + 0.5).difference(q)
        wide = max([wide] + [p.area / v["deep"] for p in pieces(free)])
    check(not see and wide <= 1.4 * v["way"] / math.cos(math.radians(v["turn"])), f"the vanes before the right fan are there: nothing square to the front gets between them, and no passage is wider than {wide:.1f}" + some(see))
    q = section(w, OUT[0] + D.W / 2, "x")
    tall = max([p.bounds[3] - p.bounds[1] for p in pieces(rect(a0 + 0.1, v["dam"][0], a1 - 0.1, z1 - 0.1).difference(q))] or [0])
    y = (a0 + a1) / 2 + 5.5 * (v["out"][1] - v["out"][0]) / v["n"]; way = lambda x: y + (x - OUT[0]) * math.tan(math.radians(v["turn"]))      # along the middle of one passage
    at_ = {x: section(w, x, "x") for x in (OUT[0] + 0.6, OUT[0] + D.W - 0.6, OUT[0] + 0.3, OUT[0] + 2.5, OUT[0] + v["deep"] - v["dam"][1] - 0.2)}; up = []
    for h in range(16, 80):                                                     # each slat across falls to the outside
        a, b = (sorted(p.bounds[1] for p in pieces(at_[x].intersection(LineString([(way(x), h), (way(x), h + v["ties"][0])])))) for x in (OUT[0] + 0.6, OUT[0] + D.W - 0.6))
        if len(a) == len(b) == 1 and h + 2 < a[0] < h + 3.5 and b[0] <= a[0] + 0.8:
            up.append(f"{h}")
    check(tall <= 4.6 and not up, f"the slats across them leave {tall:.1f} at most from one to the next, 4.6 wanted, and slope to the outside" + some(up))
    q = section(w, OUT[0] + v["deep"] - v["dam"][1] / 2, "x"); low = [s for s in range(int(a0) + 1, int(a1)) if rect(s - 0.05, z0 + 1, s + 0.05, v["dam"][0] - 0.1).difference(q).area > 0.01]
    floor = [top_at(at_[x], way(x), z0 + 4) for x in (OUT[0] + 0.3, OUT[0] + 2.5, OUT[0] + v["deep"] - v["dam"][1] - 0.2)]
    dry = section(w, floor[0] + 0.3); out = not dry.intersects(rect(OUT[0] - 1, y - 0.8, OUT[0] + 0.5, y + 0.8))
    check(not low and floor[0] < floor[1] < floor[2] and out, f"behind them the floor falls to the outside, from {floor[2]:.1f} to {floor[0]:.1f}, open there, with a whole dam {v['dam'][0] - floor[2]:.1f} high behind it" + some([f"dam at {q}" for q in low]))


def once(P, what, names, foams=()):
    """A flood of these parts; the same files are not flooded twice (--prove spoils one at a time)."""
    k = (what.__name__, *(id(P[n]) for n in names), *(id(SEAL[n]) for n in foams))
    if k not in FLOODS:
        FLOODS[k] = what(), [SEAL[n] for n in foams]                            # the foam is kept too, or its id could come again
    return FLOODS[k][0]


def flooded(P):
    print("6. Everything again by flood: cuts a millimetre apart (flood.py)")
    def walls(): return flood.walls_level(P, WALLS)
    def edge(): return flood.edge(P, WALLS, RAILS, SEAL["deck_foam"])
    def duct(): return flood.duct(P)
    def pipes(): return flood.pipes(P)
    def floors(): return flood.floors(P, SEAL["rear_foam"], SEAL["side_foam"])
    bad = once(P, walls, WALLS)
    check(not bad, "level cuts through the four walls, corners too: from outside no way in but by the grilles, inlet and jacks" + some(bad))
    bad, n = once(P, edge, WALLS + RAILS + ["deck"], ["deck_foam"])
    check(not bad, f"{n} upright cuts round the edge, corners too: the room outside, the box, the deck behind its rail and the trough over the inlet are apart, through walls, foam, deck, rail and under it" + some(bad))
    bad = once(P, duct, ["coil_duct"])
    check(not bad, "the coil's air duct is closed all round, from behind the scoop to the skirt" + some(bad))
    bad = once(P, pipes, ["drain_pipe_1", "drain_pipe_2", "drain_pipe_3"])
    check(not bad, "level cuts a quarter of a millimetre apart: the three drain pipes do not leak through their walls" + some(bad))
    bad = once(P, floors, ["wall_rear", "wall_left", "rear_sill", "air_duct", "jet_plate"], ["rear_foam", "side_foam"])
    check(not bad, "upright cuts every half millimetre along both of the coil's outlets, strips taken away: no way down through or beside their floors" + some(bad))


SHEETS = {}


def sheets(P):
    print("7. Every flat part's outline")
    if not SHEETS:
        with contextlib.redirect_stdout(io.StringIO()):
            import cut
        SHEETS.update(all=cut.parts, read=cut.geometry, pockets=cut.POCKETS)
    bad, names = [], sorted(SHEETS["all"])
    for n in names:
        poly, rounds, _ = SHEETS["all"][n]
        want = poly.difference(unary_union([Point(q).buffer(d / 2, 32) for d, at, _ in rounds for q in at] or [Point(1e6, 0).buffer(1)]))
        p, c, odd = SHEETS["read"](os.path.join(P.root, "cut", n + ".dxf"))
        got = Polygon()
        for q in sorted(p, key=lambda q: -q.area):                              # a line inside a line is a hole
            got = got.symmetric_difference(q)
        got = got.difference(unary_union([Point(x, y).buffer(r, 32) for x, y, r in c] or [Point(1e6, 0).buffer(1)]))
        off = [q for q in pieces(got.symmetric_difference(want)) if q.area > 0.3]
        bad += [f"{n}: {q.area:.0f} mm2 at {q.centroid.x:.0f}, {q.centroid.y:.0f}" for q in off] + ([f"{n}: {odd}"] if odd else [])
    check(not bad, f"all {len(names)} drawings are cut.py's, to 0.3 mm2 at any place" + some(bad))
    # cut.py could be wrong itself: every opening of the wet ones must be one that layout.py or dims.py knows
    J, r = F["jet"], lambda k: rect(F[k][0], F[k][2], F[k][1], F[k][3])
    dot = lambda qs, d: [Point(q[:2]).buffer(d / 2 + 0.05) for q in qs]
    oval = lambda k, more: [LineString([(x - (D.PIPE[k][0] - D.PIPE[k][1]) / 2, y), (x + (D.PIPE[k][0] - D.PIPE[k][1]) / 2, y)]).buffer(D.PIPE[k][1] / 2 + more) for x, y in D.DRAINS]
    tray, posts, live = [*F["STACK"].values()], [*F["POSTS"].values()], [*F["PILLARS"].values()]
    corners = [rect(a, c, b, d) for a, b, c, d in F["CORNERS"]]; ts = F["THERMO"]["coil air thermostat"]
    known = {"shield": ("SHIELD", [r("SNOTCH"), r("INOTCH"), r("SLOT"), *corners, *dot(tray, 3.4), *dot(posts, 4.5), *dot([F["STUD"]], 4.5), *oval("flange", 0.35)]),
             "lining": ("LINING", [r("NOTCH"), r("LNOTCH"), r("HNOTCH"), r("SCOOP"), *corners, *dot(tray, 3.4), *dot(posts, 4.5), *dot([F["STUD"]], 4.5), *dot(live, 2 * F["HOLE_R"]), *dot([(x + s * 11, y) for x, y in live for s in (-1, 1)], 3.4), *oval("bore", D.PIPE["wall"] + 0.35)]),
             "cover": ("COVER", [r("COVER_CUT"), *dot(tray, 3.4), *dot(posts, 4.5), *dot(live, 2 * F["FENCE"][0] + 1)]),
             "jet_plate": ("JET", [corners[0], *dot(J["holes"], J["d"]), *dot(J["leads"], 12), *dot([J["sensor"]], 5), *dot(J["lugs"], 3.4), *dot([F["EARTH_SCREW"]["rear"]], 3.4), *dot([(ts[0] + 3.5, (ts[2] + ts[3]) / 2)], 3.2), *dot(D.HANG, 4.5), *dot([(D.AX, D.AY)], 2 * D.EYE_R),
                                     *[LineString([(D.AX, D.AY), (D.AX + D.EYE_NOTCH[1] * math.sin(t), D.AY + D.EYE_NOTCH[1] * math.cos(t))]).buffer(D.EYE_NOTCH[2] / 2 + 0.05, cap_style=2) for t in (math.radians(D.EYE_TURN + 60 + 120 * k) for k in range(3))]])}
    bad = []
    for n, (whole, holes) in known.items():
        open_ = r(whole).difference(section([P[n]], M.FLATS[n][0] + M.FLATS[n][1] / 2)).difference(unary_union(holes).buffer(3).buffer(-3).buffer(0.05))      # inner corners have a radius
        bad += [f"{n} at {q.centroid.x:.0f}, {q.centroid.y:.0f}, {q.area:.1f} mm2" for q in pieces(open_) if q.area > 0.3]
    check(not bad, "in shield, lining, cover and jet plate no opening but those that layout.py and dims.py know, whatever cut.py drew" + some(bad))


PARTS = {1: rail, 2: plate, 3: tray, 4: drips, 5: louvres, 6: flooded, 7: sheets}


def prove(name):
    """One fault in copies of the files: what the check says, or nothing."""
    import faults
    _, part, says = faults.FAULTS[name]
    with tempfile.TemporaryDirectory() as t:
        for d in ("step", "cut"):
            shutil.copytree(os.path.join(D.HERE, d), os.path.join(t, d))
        faults.plant(name, t)
        kept = {f[5:]: SEAL[f[5:]] for f, _ in faults.FAULTS[name][0] if f.startswith("seal:")}      # bought foam has no file: spoiled in here
        for f, change in faults.FAULTS[name][0]:
            if f.startswith("seal:"):
                SEAL[f[5:]] = change(SEAL[f[5:]])
        text = io.StringIO()
        with contextlib.redirect_stdout(text):
            try:
                PARTS[part](Files(t))
            except Exception as e:                                              # a file that cannot even be measured is found, but not by the check meant for it
                print(f"stopped: {type(e).__name__} {e}")
    SEAL.update(kept)
    hit = [q for q in text.getvalue().split("\n") if q.startswith("FAIL") and says in q]
    return name, hit[0] if hit else "", text.getvalue()


if __name__ == "__main__":
    if "--prove" in sys.argv:
        import faults
        from concurrent.futures import ProcessPoolExecutor
        missed = []
        with ProcessPoolExecutor(int(os.environ.get("PROCS", 3))) as ex:
            todo = [n for n in faults.FAULTS if len(sys.argv) < 3 or any(w in n for w in sys.argv[2:])]       # words after --prove: only the faults with one of them
            for name, hit, text in ex.map(prove, todo):
                print(f"{name}: " + (hit[:60] + " ... " + hit[-110:] if len(hit) > 175 else hit or "NOT FOUND " + text[-300:]))
                missed += [] if hit else [name]
        print(f"PASS each of {len(todo)} faults planted in the files is found" if not missed else "FAIL missed: " + ", ".join(missed))
        sys.exit(1 if missed else 0)
    root = sent() if "--sent" in sys.argv else D.HERE
    for part in PARTS.values():
        part(Files(root))
    if root != D.HERE:
        shutil.rmtree(root)
    print("RESULT: " + ("PASS" if not fails else f"{fails} FAIL"))
    sys.exit(1 if fails else 0)
