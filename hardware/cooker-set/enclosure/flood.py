"""Leaks found by flooding, whatever their place or shape: parts 6 and 7 of wet.py, which reads the makers' files and calls this.
Each part's surface is cut by planes 1 mm apart, 0.25 for the drain pipes, 0.5 for the duct and the outlets' floors. In a cut the outlines are walls, 0.1 thick to each side, and the empty space between them falls into pieces: two rooms that must be apart may not be one piece.
So glued fits of 0.2 count as closed, and a hole that is under 1 mm in two directions can lie between two cuts. Known openings are plugged first, by name; what is wrong with those is wet.py's parts 2 to 5."""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box as rect
from shapely.ops import unary_union
import box as M, dims as D
from dims import F, OUT, TOP, DZ, W, X0, X1, Y0, Y1, PLATE

SHUT = 0.1
R = M.R


def mesh(parts):
    """Triangles of all these parts, in the box's frame."""
    out = []
    for s in parts:
        try:
            v, t = s.tessellate(0.03, 0.2)
        except AttributeError:                                              # a face too narrow for that (drain pipes: 0.02 mm2)
            v, t = s.tessellate(0.01, 0.1)
        v = np.array([(p.Y, p.X, p.Z) for p in v]); out.append(v[np.array(t)])
    return np.concatenate(out)


def cut(tri, at, along, normal):
    """Outlines where the plane through `at` meets the triangles, as lines in (distance along `along`, z)."""
    n, o, u = (np.asarray(q, float) for q in (normal, at, along))
    s = (tri - o) @ n - 0.00137                                             # off the round numbers, so that no corner lies in the plane
    t, s = (q[(s.min(1) < 0) & (s.max(1) > 0)] for q in (tri, s))
    if not len(t):
        return []
    ends = np.full((len(t), 2, 3), np.nan); have = np.zeros(len(t), int)
    for i, j in ((0, 1), (1, 2), (2, 0)):
        k = np.flatnonzero(s[:, i] * s[:, j] < 0); w = (s[k, i] / (s[k, i] - s[k, j]))[:, None]
        ends[k, have[k]] = t[k, i] + w * (t[k, j] - t[k, i]); have[k] += 1
    return ends - o, u


def lines(c, up=(0, 0, 1)):
    if not len(c):
        return shapely.MultiLineString([])
    q, u = c
    return shapely.multilinestrings(shapely.linestrings(np.stack([q @ u, q @ np.asarray(up, float)], -1)))


def rooms(domain, outlines, plugs=(), more=()):
    walls = unary_union([shapely.buffer(outlines, SHUT, quad_segs=1)] + [LineString(q).buffer(SHUT) for q in more] + list(plugs))
    g = domain.difference(walls)
    return [q for q in getattr(g, "geoms", [g]) if q.area > 1e-3]


def room(pieces, at):
    return next((q for q in pieces if q.contains(Point(at))), Polygon())


def tell(bad):
    """Neighbours together: where a leak begins and ends."""
    out = []
    for name, s in bad:
        if out and out[-1][0] == name and 0 < s - out[-1][2] < 1.6:
            out[-1][2] = s
        else:
            out.append([name, s, s])
    return [f"{n} from {a:.0f} to {b:.0f}" for n, a, b in out]


def walls_level(P, walls):
    """Level cuts, a millimetre apart: from the room outside to the inside, through the four walls and round their corners."""
    tri, bad = mesh([P[n] for n in walls]), []
    y, z = D.INLET_YZ; j, k = D.JACK_XZ; p, q = D.PROBE_YZ
    (u, v), g = D.PROG_XZ, D.PROG["recess"] + 0.1; (m, n), (sw, sh) = D.SOUND_YZ, D.SOUND["open"]
    known = [(X1 - 0.2, OUT[1] + 0.2, y - 26.35, y + 26.35, z - 14.8, z + 14.8), (j - 7, j + 7, Y1 - 0.2, OUT[3] + 0.2, k - 7, k + 7), (OUT[0] - 0.2, OUT[0] + D.PROBE["deep"] + D.PROBE["web"] + 0.2, p - 5, p + 5, q - 5, q + 5), (u - g, u + g, Y1 - 0.2, OUT[3] + 0.2, v - g, v + g), (OUT[0] - 0.2, X0 + 0.2, m - sw / 2 - 0.3, m + sw / 2 + 0.3, n - sh / 2 - 2.6, n + sh / 2 + 0.3)]      # the food probe's pocket: only the socket's own hole in its floor
    for side, vents in M.VENTS.items():
        for a, b, lo, hi in vents:
            c = {"front": (OUT[0] - 0.2, X0 + 0.2, a - 0.3, b + 0.3), "rear": (X1 - 0.2, OUT[1] + 0.2, a - 0.3, b + 0.3), "left": (a - 0.3, b + 0.3, OUT[2] - 0.2, Y0 + 0.2), "right": (a - 0.3, b + 0.3, Y1 - 0.2, OUT[3] + 0.2)}[side]
            known.append((*c, lo - 2.6, hi + 0.3))
    domain = rect(OUT[0] - 6, OUT[2] - 6, OUT[1] + 9, OUT[3] + 6)
    for h in np.arange(0.5, DZ - 0.3, 1.0):
        c = cut(tri, (0, 0, h), (1, 0, 0), (0, 0, 1))
        g = rooms(domain, lines(c, (0, 1, 0)), [rect(a, e, b, f) for a, b, e, f, lo, hi in known if lo < h < hi])
        out, in_ = room(g, (OUT[0] - 5, 0)), room(g, (150, 141))
        if out.is_empty or in_.is_empty or out.equals(in_):
            bad.append(("height", h))
        elif out.distance(in_) + 2 * SHUT < 2.0:                            # a pocket is no way in, but it leaves too little
            bad.append(("under 2 mm of wall at heights", h))
    return tell(bad)


def edge(P, walls, rails, foam):
    """Upright cuts square to the box's outline, a millimetre apart, and fan-wise round its corners. Four rooms: outside, inside, on the deck, and in the trough over the mains inlet."""
    tri, bad, seen = mesh([P[n] for n in walls + rails] + [P["deck"], foam]), [], 0
    g = D.TROUGH; (ta, tb), (za, zb), (lw, ltop) = g["y"], g["z"], g["lip"]
    todo = []
    for s in np.arange(OUT[2] + R + 0.5, OUT[3] - R, 1.0):
        todo += [("front", s, (OUT[0], s), (1, 0)), ("rear", s, (OUT[1], s), (-1, 0))]
    for s in np.arange(OUT[0] + R + 0.5, OUT[1] - R, 1.0):
        todo += [("left", s, (s, OUT[2]), (0, 1)), ("right", s, (s, OUT[3]), (0, -1))]
    for name, cx, cy, u, v in (("front left corner", OUT[0] + R, OUT[2] + R, -1, -1), ("front right corner", OUT[0] + R, OUT[3] - R, -1, 1), ("rear left corner", OUT[1] - R, OUT[2] + R, 1, -1), ("rear right corner", OUT[1] - R, OUT[3] - R, 1, 1)):
        for k in range(1, 90, 4):
            c, s = u * math.cos(math.radians(k)), v * math.sin(math.radians(k)); todo.append((name, k, (cx + R * c, cy + R * s), (-c, -s)))
    y, z = D.INLET_YZ; j, k = D.JACK_XZ; p, q = D.PROBE_YZ
    (u, v), e_ = D.PROG_XZ, D.PROG["recess"] + 0.1; (m, n), (sw, sh), pr = D.SOUND_YZ, D.SOUND["open"], D.PROBE["bore"][1] + 0.1
    round_ = {"rear": [(y - 26.35, y + 26.35, z - 14.8, z + 14.8)], "right": [(j - 7, j + 7, k - 7, k + 7), (u - e_, u + e_, v - e_, v + e_)], "front": [(p - pr, p + pr, q - pr, q + pr), (m - sw / 2, m + sw / 2, n - sh / 2, n + sh / 2)]}
    domain = rect(-6, 0.3, 8.2, TOP + 9)
    for side, s, (x, y), (dx, dy) in todo:
        o = lines(cut(tri, (x, y, 0), (dx, dy, 0), (-dy, dx, 0)))
        plugs = [rect(-0.2, lo - 2.6, W + 0.2, hi + 0.3) for a, b, lo, hi in M.VENTS.get(side, []) + round_.get(side, []) if a - 0.3 < s < b + 0.3]
        for a, b in D.DECK_SCREWS:                                          # each fills its hole
            off, on = abs((a - x) * dy - (b - y) * dx), (a - x) * dx + (b - y) * dy
            if off < 4.7 and -1 < on < 20:
                h = math.sqrt(4.7 ** 2 - off ** 2); plugs.append(rect(on - h, DZ - 0.5, on + h, TOP + 0.05))
        if side in ("left", "right") and min(s - (M.JOIN + M.LAP), X1 - 6.0 - M.LAP - s) > -0.3 and min(abs(s - M.JOIN - M.LAP - 0.1), abs(s - X1 + 6.0 + M.LAP + 0.1)) < 0.2:
            plugs.append(rect(D.LAP_WALL - 0.1, DZ - 9, W + D.LEDGE, DZ))         # the end of a wall's lap, 0.2 wide: glue
        t = D.RAIL_T.get(side, 5.5 if "left" in side else 3.0); high = D.rail_top(side, s) if side in D.RAIL_T else D.RAIL
        basin = side == "rear" and ta < s < tb - lw
        lid = [[(t - 1 if basin else 2.0, TOP + 5), (8.4, TOP + 5)]] if high else []
        if basin:
            lid.append([(-g["out"] + 0.3, TOP + ltop - 0.4), (t - 1, TOP + ltop - 0.4)])
        r = rooms(domain, o, plugs, lid); seen += 1
        out = room(r, (-5.8, DZ - 30)); under = LineString([(8.1, 0.5), (8.1, DZ - 0.3)]); top = LineString([(8.1, TOP + 0.4), (8.1, TOP + 4.6)])
        if out.is_empty or out.intersects(under):
            bad.append((f"from outside into the box, {side}", s))
        if high and out.intersects(top):
            bad.append((f"from the deck out under or through the rail, {side}", s))
        if high and any(q.intersects(top) and q.intersects(rect(-6, TOP - 2, 1.9, TOP + 3)) for q in r):
            bad.append((f"from the deck in under the rail, {side}", s))
        if any(q.intersects(top) and q.intersects(under) for q in r):
            bad.append((f"from the deck into the box, {side}", s))
        if basin:
            w = room(r, (-(g["out"] - lw) / 2, za + (zb - za) * (s - ta) / (tb - ta) + 0.6))
            if w.is_empty or w.equals(out) or w.intersects(under) or w.intersects(top):
                bad.append(("out of the trough", s))
    for d in np.arange(-g["out"] + lw + 0.3, D.RAIL_T["rear"] - g["inner"] - 0.2, 0.5):          # and along it: its right end; the left is its way out
        o = lines(cut(tri, (OUT[1] - d, 0, 0), (0, 1, 0), (1, 0, 0)))
        r = rooms(rect(ta - 4, TOP - 9, tb + 5, TOP + 12), o, [], [[(ta + 1, TOP - 9), (ta + 1, TOP + 12)], [(ta, TOP + ltop - 0.4), (tb + 1, TOP + ltop - 0.4)]])
        w = room(r, (tb - lw - 1, max(zb if d < 0 else 0, TOP + g["shelf"][0] if d >= 0 else 0) + 0.6))
        if w.is_empty or w.bounds[2] > tb or w.bounds[1] < za - 0.3:
            bad.append(("out of the trough's end", d))
    return tell(bad), seen


def duct(P):
    """The coil's air duct from behind the scoop to the skirt: cut across, a closed ring."""
    tri, bad = mesh([P["coil_duct"]]), []
    bf = F["BOX"]["right fan"]; m = F["MOUTH"]; b = P["coil_duct"].bounding_box()
    for x in np.arange(F["SCOOP"][1] + 1.0, 14.2, 0.5):
        r = rooms(rect(b.min.X - 5, 55, b.max.X + 5, b.max.Z + 5), lines(cut(tri, (x, 0, 0), (0, 1, 0), (1, 0, 0))))
        w = room(r, ((bf[2] + bf[3]) / 2, m[4] - 1.5)); lim = (b.min.X - 4, 56, b.max.X + 4, b.max.Z + 4)
        if w.is_empty or w.bounds[0] < lim[0] or w.bounds[1] < lim[1] or w.bounds[3] > lim[3]:
            bad.append(("x", x))
    return tell(bad)


def pipes(P):
    """The drain pipes, cut level: what is in one may not reach the outside."""
    bad, k = [], D.PIPE
    for i, (x, y) in enumerate(D.DRAINS):
        tri = mesh([P[f"drain_pipe_{i + 1}"]])
        for h in np.arange(k["end"] + k["notch"][1] + 0.15, 64.6, 0.25):
            r = rooms(rect(x - 20, y - 20, x + 20, y + 20), lines(cut(tri, (0, 0, h), (1, 0, 0), (0, 0, 1)), (0, 1, 0)))
            w = room(r, (x, y))
            if w.is_empty or w.bounds[0] < x - 19:
                bad.append((f"pipe {i + 1}, height", h))
    return tell(bad)


def floors(P, rear, left):
    """The floors of the coil's two outlets, cut upright square to the wall: from over the floor to under the jet plate no way, through the floor, between it and the plate, or through the foam at the wall."""
    bad = []
    for what, parts, foam, axis in (("rear", ["wall_rear", "rear_sill", "jet_plate"], rear, 0), ("left", ["wall_left", "air_duct", "jet_plate"], left, 1)):
        tri = mesh([P[n] for n in parts] + [foam]); g = F["GRILLES"][f"{what} grille (coil out)"]; s0, s1 = g[2:4] if axis == 0 else g[:2]
        a, b = (300.0, X1 + 2.4) if axis == 0 else (Y0 - 2.4, 12.6)
        dom = rect(a, PLATE - 9, b, PLATE + F["SILL"] + 1.2)
        known = [(*F["EARTH_SCREW"][what], 1.8)] + [(*q, 4.3) for q in D.HANG]
        for s in np.arange(s0 + 0.3, s1 - 0.2, 0.5):
            o = lines(cut(tri, (0, s, 0) if axis == 0 else (s, 0, 0), (1, 0, 0) if axis == 0 else (0, 1, 0), (0, 1, 0) if axis == 0 else (1, 0, 0)))
            plugs = []
            for x, y, r in known:                                           # the strip's screw, and the coil plate's nylon screws in their spacers
                u, v = (x, y) if axis == 0 else (y, x)
                if abs(v - s) < r:
                    h = math.sqrt(r * r - (v - s) ** 2); plugs.append(rect(u - h, PLATE - 4, u + h, PLATE + F["SILL"]))
            u, v = (a + 0.3, X1 - 0.3) if axis == 0 else (Y0 + 0.3, b - 0.3)                      # up to the wall, not in it
            up, down = LineString([(u, PLATE + F["SILL"] + 0.6), (v, PLATE + F["SILL"] + 0.6)]), LineString([(u, PLATE - 8.5), (v, PLATE - 8.5)])
            f0, f1 = (M.REAR[0] + 0.3, F["JET"][1] - 0.2) if axis == 0 else (Y0 + M.FOAM + 0.3, 13.1)
            floor = rect(f0, PLATE + 0.2, f1, PLATE + F["SILL"] - D.STRIP_IN - 0.2)
            if any(q.intersects(up) and (q.intersects(down) or q.intersects(floor)) for q in rooms(dom, o, plugs)):         # a hole in the floor counts even where the plate lies under it
                bad.append((f"{what} outlet", s))
    return tell(bad)
