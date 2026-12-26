#!/usr/bin/env python3
"""The makers' files against what spill.py assumes: ~/.local/share/temper/cadenv/bin/python wet.py [--sent] [--prove] (1 to 3 min). Every part we have made is read from its STEP or DXF file, not from box.py's memory;
only bought parts (foam, nuts, nylon screws, shims) come from box.py. --sent reads the copies in ../SEND, zip files included. Shapes are measured, no water is.
1. The rail, its gutter and the channel over the mains inlet, and the walls' tops under it.
2. Water on the jet plate, past broken glass: is the plate's edge closed all round, are the two outlets open and their floor no higher than spill.py says, does all of it cross an earthed strip?
3. The tray: skirt, the coil air inlet's sill, nuts, the live posts' fences, the drain pipes from end to end and through their walls.
4. Below each overflow: does the wall stand back under the hem?
--prove spoils copies of the files, one fault of faults.py at a time, and passes only if each is found by the check meant for it. Exit 1 on any FAIL."""
import contextlib, io, math, os, shutil, sys, tempfile, zipfile
sys.dont_write_bytecode = True
import build123d as bd, ezdxf
from shapely.geometry import LineString, Point, Polygon, box as rect
from shapely.ops import unary_union
import box as M, dims as D
from dims import F, OUT, TOP, DZ, PLATE, X0, X1, Y0, Y1

fails = 0
SEAL = M.seals()
SHIMS = [M.bar_shims()] + [M.C(*q, PLATE - 3, PLATE + 8, 2.3) for q in D.HANG]                 # and the nylon screws
RAILS = [f"rail_{a}_{b}" for a in ("left", "right") for b in ("front", "rear")]
WALLS = ["wall_front", "wall_rear", "wall_left", "wall_right"]
KEPT = {}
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

    r, g = P["rail_left_rear"], D.GUTTER
    a, b = g["y"]; xi = OUT[1] - D.RAIL_T["rear"]
    mid, inner, outer = (section([r], x, "x") for x in (xi + g["inner"] + g["wide"] / 2, xi + g["inner"] / 2, OUT[1] - 0.5))
    bad = []
    for k in range(int(b - a) - 1):
        y = a + 1 + k
        want = TOP + 0.8 + g["fall"] * (y - a + 1) / (b - a + 1)
        q = top_at(mid, y), top_at(inner, y), top_at(outer, y)
        if abs(q[0] - want) > 0.25 or q[1] < TOP + D.RAIL - 0.3 or q[2] < TOP + g["lip"] - 0.3:
            bad.append(f"at {y:.0f}: floor {q[0] - TOP:.1f} where {want - TOP:.1f} is wanted, sides {q[1] - TOP:.1f} and {q[2] - TOP:.1f}")
    room = rect(X1 - 6, OUT[2] - 5, OUT[1] + 6, 5).difference(section([r], TOP + 1.3))
    lake = [q for q in pieces(room) if q.contains(Point(xi + g["inner"] + g["wide"] / 2, a + 1))]
    out = bool(lake) and lake[0].contains(Point(OUT[1] - 9, OUT[2] - 3))
    check(not bad and out, f"the gutter over the mains inlet is open and falls {g['fall']} from {b:.0f} to {a:.0f}, then out round the corner" + some(bad) + ("" if out else "; not open at its end"))

    e = D.DRIP_EDGE; (a, b), (za, zb) = e["y"], e["z"]; o = D.OPENINGS["mains inlet"]
    floor, lip = section([r], OUT[1] + 1.0, "x"), section([r], OUT[1] + e["out"] - e["lip"][0] / 2, "x")
    bad, low = [], 1e9
    for k in range(int(b - a)):
        y = a + 0.5 + k; want = za + (zb - za) * (y - a) / (b - a)
        q = top_at(floor, y), top_at(lip, y)
        if abs(q[0] - want) > 0.2 or abs(q[1] - want - e["lip"][1]) > 0.2:
            bad.append(f"at {y:.0f}")
        if o[1] < y < o[2]:
            c = pieces(floor.intersection(LineString([(y, 0), (y, 200)])))
            low = min([low] + [p.bounds[1] for p in c])
    hem = min(p.bounds[1] for x in (OUT[1] - 0.3, OUT[1] - 1.2) for y in range(int(o[1]), int(o[2]), 4) for p in pieces(section([r], x, "x").intersection(LineString([(y, 0), (y, 200)]))) or [LineString([(0, 0), (1, 0)])])
    check(not bad and low - o[3] >= 4 and o[1] - a >= 4 and hem - o[3] >= 3, f"the channel over the inlet is whole, with its lip, from {b:.0f} to {a:.0f}: {low - o[3]:.1f} over the inlet's flange, ending {o[1] - a:.1f} beyond it; the rail itself ends {hem - o[3]:.1f} above the flange; 4, 4 and 3 wanted" + some(bad))

    bad = []
    for n, axis, v, s0, s1 in (("wall_rear", "x", X1 + 0.8, OUT[2] + 9, OUT[3] - 9), ("wall_front", "x", X0 - 0.8, OUT[2] + 9, OUT[3] - 9), ("wall_left", "y", Y0 - 0.8, X0 + 30, X1 - 20), ("wall_right", "y", Y1 + 0.8, X0 + 30, X1 - 20)):
        q = section([P[n]], v, axis)
        miss = [s for s in range(int(s0), int(s1)) if abs(top_at(q, s + 0.5) - DZ) > 0.15] if not q.is_empty else [0]
        bad += [f"{n} at {miss[0]}, {len(miss)} mm of it"] if miss else []
    check(not bad, "the walls reach up to the deck all along, under the rail" + some(bad))


def plate(P):
    print("2. Water on the jet plate")
    ring_ = ["bar_front", "bar_right", "bar_rear", "bar_left_front", "bar_left_rear", "spacer_rear_1", "spacer_rear_2", "air_duct", "rear_sill"] + WALLS
    dam = [P[n] for n in ring_] + [SEAL["rear_foam"], SEAL["side_foam"], P["earth_strip_rear"], P["earth_strip_left"]] + SHIMS
    start = Point(294, 60)
    edge = {"front edge": Point(13.3, 100), "right edge": Point(150, 285.5), "left edge, front part": Point(70, 8.1), "left rear corner": Point(303, 5), "right rear corner": Point(303, 281), "gap at the rear wall": Point(310.8, 100), "beside the rear outlet": Point(310.8, 196), "beside the left outlet": Point(100, -30), "behind the left outlet": Point(270, -30)}
    domain = rect(OUT[0] + 0.3, OUT[2] + 0.3, OUT[1] - 0.3, OUT[3] - 0.3)        # the box with its walls, not the room outside, or water would come back in by the mains inlet's hole
    for h in (0.3, 0.8, 1.3, 2.5, 4.0, 6.5):
        free = domain.difference(section(dam, PLATE + h).buffer(0.25, join_style=2))
        lake = next((g for g in pieces(free) if g.contains(start)), Point(0, 0))
        low = h < F["SILL"]
        got = [n for n, q in edge.items() if lake.contains(q) and (low or n != "gap at the rear wall")]
        if low:
            got += [n for n, q in {"the rear outlet": rect(299.4, 11, X1, 189), "the left outlet": rect(141, Y0, 252, 7)}.items() if lake.intersects(q)]
        check(not got, f"{h} above the plate: " + ("closed all round" if low else "the only ways out are the two outlets in the walls") + ("; but it also reaches: " + ", ".join(got) if got else ""))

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
    for z in (65.2, 65.7, 66.3, 67.0, 68.0, 69.5, 71.0, 72.5, 73.3, 74.0, 75.5, 77.0, 79.0, 80.5):
        gates = [rect(12, D.WIRE_GAP[0] - 0.3, 20, D.WIRE_GAP[1] + 0.3)] if z > D.SKIRT_TOP - D.WIRE_GAP[2] - 0.1 else []
        if zb - 0.1 < z < zt + 0.1:                                             # above the sill the inlet is open; it falls to the right
            gates.append(rect(12, max(m0, m0 + (za - z) / (za - zb) * (m1 - m0)) - 3, 20, m1 + 0.3))
        free = rect(-29, -37, 311, 289).difference(unary_union([section(ring, z), *gates]).buffer(0.25, join_style=2))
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
        rings = [section([f], z) for z in (63.6, 66, 69, 72, 74, 63.5 + F["POST_UP"] - 0.2)]
        if abs(b.min.Z - 63.5) > 0.05 or b.max.Z < 63.5 + F["POST_UP"] - 0.05 or any(q.geom_type != "Polygon" or len(q.interiors) != 1 or not Polygon(q.interiors[0]).contains(Point(x, y).buffer(D.BLOCK_R + 0.5)) for q in rings):
            bad.append(f"{n}'s, which is not a whole ring from the lining to the post's top"); continue
        inside.append(Polygon(rings[0].interiors[0]))
        if not section([P["cover"]], 65.8).disjoint(rings[0]):
            bad.append(f"{n}'s, which meets the G10 sheet")
        over = [h for h in jets if math.dist(h[:2], (x, y)) < F["FENCE"][0] + h[2] - 0.01]
        if over:
            bad.append(f"{n}'s: a hole of the jet plate lies over it at {over[0][0]:.0f}, {over[0][1]:.0f}")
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
    check(not bad, f"three pipes are open and their walls whole, looked at every millimetre from the shield to {-k['end'] - F['BASE']:.1f} under the base" + some(bad))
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


PARTS = {1: rail, 2: plate, 3: tray, 4: drips}


def prove(name):
    """One fault in copies of the files: what the check says, or nothing."""
    import faults
    _, part, says = faults.FAULTS[name]
    with tempfile.TemporaryDirectory() as t:
        for d in ("step", "cut"):
            shutil.copytree(os.path.join(D.HERE, d), os.path.join(t, d))
        faults.plant(name, t)
        text = io.StringIO()
        with contextlib.redirect_stdout(text):
            try:
                PARTS[part](Files(t))
            except Exception as e:                                              # a file that cannot even be measured is found, but not by the check meant for it
                print(f"stopped: {type(e).__name__} {e}")
    hit = [q for q in text.getvalue().split("\n") if q.startswith("FAIL") and says in q]
    return name, hit[0] if hit else "", text.getvalue()


if __name__ == "__main__":
    if "--prove" in sys.argv:
        import faults
        from concurrent.futures import ProcessPoolExecutor
        missed = []
        with ProcessPoolExecutor(3) as ex:
            for name, hit, text in ex.map(prove, faults.FAULTS):
                print(f"{name}: " + (hit[:60] + " ... " + hit[-110:] if len(hit) > 175 else hit or "NOT FOUND " + text[-300:]))
                missed += [] if hit else [name]
        print(f"PASS each of {len(faults.FAULTS)} faults planted in the files is found" if not missed else "FAIL missed: " + ", ".join(missed))
        sys.exit(1 if missed else 0)
    root = sent() if "--sent" in sys.argv else D.HERE
    for part in PARTS.values():
        part(Files(root))
    if root != D.HERE:
        shutil.rmtree(root)
    print("RESULT: " + ("PASS" if not fails else f"{fails} FAIL"))
    sys.exit(1 if fails else 0)
