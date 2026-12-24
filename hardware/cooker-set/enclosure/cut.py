#!/usr/bin/env python3
"""Cutting drawings for the cooker box's flat parts, DXF, 1:1, mm. Needs ezdxf and shapely:
~/.local/share/temper/cadenv/bin/python cut.py [--check] [--break]     (first run layout.py: it writes cut/frame.json)

Every number comes from layout.py's frame. The files show each part from ABOVE with the front at the left, so y is turned over: DXF counts it upward. The heatsink's plate is seen from the devices. CUT is cut through, NOTE is not cut.
It then reads each file back and checks it. --check compares with the files on disk and writes nothing. --break moves one hole and must fail. Exit 1 on any FAIL."""
import json, math, os, sys, tempfile
import ezdxf
from shapely.geometry import Point, Polygon, box
from shapely.ops import unary_union

HERE = os.path.dirname(os.path.abspath(__file__))
F = json.load(open(os.path.join(HERE, "cut/frame.json")))
CHECK, BREAK = "--check" in sys.argv, "--break" in sys.argv
OUT = tempfile.mkdtemp() if CHECK or BREAK else os.path.join(HERE, "cut")
fails = 0


def check(ok, text):
    global fails
    fails += not ok
    print(("PASS " if ok else "FAIL ") + text)


rect = lambda b: box(b[0], b[2], b[1], b[3])
SUP = {**F["STACK"], **F["POSTS"]}
AX, AY = F["AXIS"]
fx, fy, fr = F["FAN_HOLE"]


def fan_hole():
    """The coil fan's hole: a circle cut off flat toward the winding."""
    d = math.dist((fx, fy), (AX, AY)); u = ((fx - AX) / d, (fy - AY) / d)
    far = lambda t, s: (AX + u[0] * t - u[1] * s, AY + u[1] * t + u[0] * s)
    return Point(fx, fy).buffer(fr, 90).intersection(Polygon([far(F["HOLE_FLAT"], -99), far(F["HOLE_FLAT"], 99), far(400, 99), far(400, -99)]))


def soft(p, r=3.0):
    """Round the inner corners, so nothing cracks from them and any cutter can follow."""
    return p.buffer(r, 24).buffer(-r, 24)


WINDOWS = [(98, 122, 52, 92), (-1, 18, 109, 121), (243, 290, 68, 80), (29, 40, 60, 73), (57, 68, 133, 145), (30, 43, 168, 180), (19, 36, 128, 139)]   # BENCH-S57 A.3
M3, M4 = 3.4, 4.5
bolts = [(x + s * 11, y) for x, y in F["PILLARS"].values() for s in (-1, 1)]                       # the post blocks' nylon screws
off = lambda ps, x0, y0: [(x - x0, y - y0) for x, y in ps]
# name: (outline with its large openings, [(diameter, centres, what)], thickness and stuff, notes)
parts = {}
lining = soft(rect(F["LINING"]).difference(unary_union([rect(F["NOTCH"]), rect(F["LNOTCH"])]))).difference(fan_hole())
parts["lining"] = (lining, [(M3, list(F["STACK"].values()), "M3 stacks"), (M4, list(F["POSTS"].values()), "M4 posts"), (2 * F["HOLE_R"], list(F["PILLARS"].values()), "brass posts"), (M3, bolts, "post blocks"),
                            (M4, [F["STUD"]], "earth stud")], "polycarbonate 1.5 mm, UL 94 V-0 or V-2")
on = lambda d: [q for n, q in sorted(d.items()) if n in F["ONMETAL"]]
shield = soft(soft(rect(F["SHIELD"]).difference(unary_union([rect(F["SNOTCH"]), rect(F["INOTCH"])]))).difference(rect(F["SLOT"]))).difference(fan_hole())
parts["shield"] = (shield, [(M3, on(F["STACK"]), "M3 stacks"), (M4, on(F["POSTS"]), "M4 posts"), (M4, [F["STUD"]], "earth stud")], "aluminium 5052 1.5 mm, deburred both sides")
cover = rect(F["COVER"])
incover = lambda d: [tuple(q) for q in d.values() if cover.buffer(-4).contains(Point(q))]
parts["cover"] = (cover, [(14, list(F["PILLARS"].values()), "brass posts"), (M3, bolts, "post blocks"), (M3, incover(F["STACK"]), "M3 stacks"), (M4, incover(F["POSTS"]), "M4 posts")], "G10 1.6 mm")
J = F["jet"]
ts = F["THERMO"]["coil air thermostat"]
parts["jet_plate"] = (rect(F["JET"]), [(J["d"], J["holes"], "jets"), (12, J["leads"], "coil leads"), (12, [(AX, AY)], "coil sensor lead"), (M3, J["lugs"], "coil former, nylon"), (3.2, [(ts[0] + 3.5, (ts[2] + ts[3]) / 2)], "thermostat, nylon")], "G10 3.2 mm")
b = (F["IN"][0] - F["WALL"], F["IN"][1] + F["WALL"], F["IN"][2] - F["WALL"], F["IN"][3] + F["WALL"])
base = rect(b)
for w in WINDOWS:
    base = base.difference(rect(w).buffer(-2).buffer(2, 24))
base = base.difference(Point(fx, fy).buffer(38, 90))
lugs = [(q, (w[2] + w[3]) / 2) for w in WINDOWS for q in (w[0] - 6, w[1] + 6)]
parts["base"] = (base, [(M3, list(F["board_holes"].values()), "power board"), (M4, list(F["POSTS"].values()), "tray posts"), (M4, [(fx + s * 35.75, fy + t * 35.75) for s in (-1, 1) for t in (-1, 1)], "coil fan"), (M3, lugs, "window covers"), (8, F["SINK_FEET"], "heatsink, floating")], "G10 3.2 mm")
# the heatsink's plate, seen from the devices: u from its left end (board x -12), v from its lower edge (bench-sink-r1's drill table)
hs = F["HEATSINK"]
uv = lambda x, z: (x - hs[0], z - 11.6 - 4.5)
t0, z0 = F["THERMO"]["heatsink thermostat"], F["THERMO"]["heatsink thermostat"][4:]
sinkm3 = [(89.8, 35.5), (106.2, 42.5), uv(t0[0] + 3.5, (z0[0] + z0[1]) / 2)]
TOSINK = [(4.5, 6.9), (128.5, 6.9), (28, 38.5), (64, 38.5), (118, 38.5), (64, 62.2)]                  # between fins: 2.95 + 7.9 n are the fins' middles
parts["sink_plate"] = (box(0, 0, 133, 77), [(2.5, sinkm3, "tap M3: sensor, cutoff clamp, thermostat"), (3.3, [(5, 14.2), (127.5, 14.2), (122, 67.5)], "tap M4: two bar screws, earth"), (M4, TOSINK, "countersink M4 on the device side; tap the heatsink M4 below")], "aluminium 6061 6 mm, device side flat to 0.1")
if BREAK:
    parts["shield"][1][0][1][0] = (150.0, 90.0)

TITLES = {"lining": "Lining", "shield": "Shield", "cover": "Cover over the shield's opening", "jet_plate": "Jet plate", "base": "Base", "sink_plate": "Heatsink plate"}


def up(name):
    return 1 if name == "sink_plate" else -1


def ring(msp, pts, k):
    msp.add_lwpolyline([(round(x, 4), round(k * y, 4)) for x, y in pts[:-1]], close=True, dxfattribs={"layer": "CUT"})


def loops(poly):
    return [list(poly.exterior.coords)] + [list(i.coords) for i in poly.interiors]


def dump(path, name):
    poly, rounds, stuff = parts[name]
    doc = ezdxf.new("R2010"); doc.units = ezdxf.units.MM
    doc.layers.add("CUT", color=7); doc.layers.add("NOTE", color=3)
    msp = doc.modelspace()
    for q in loops(poly):
        ring(msp, q, up(name))
    for d, at, _ in rounds:
        for x, y in at:
            msp.add_circle((round(x, 4), round(up(name) * y, 4)), d / 2, dxfattribs={"layer": "CUT"})
    x0, y0, x1, y1 = poly.bounds
    foot = min(y0 * up(name), y1 * up(name))
    text = [f"{TITLES[name]}: {x1 - x0:.1f} x {y1 - y0:.1f}, {stuff}. 1 off. mm. " + ("Seen from the devices" if up(name) > 0 else "Seen from above, front at the left") + ". Not released: first measure the glass and agree the total price."]
    text += [f"{len(at)} of {d} mm: {what}" for d, at, what in rounds]
    for i, t in enumerate(text):
        msp.add_text(t, height=5, dxfattribs={"layer": "NOTE"}).set_placement((x0, foot - 12 - 8 * i))
    doc.saveas(path)
    return doc


def geometry(path):
    k = up(os.path.basename(path)[:-4])
    msp = ezdxf.readfile(path).modelspace()
    polys = [Polygon([(p[0], k * p[1]) for p in e.get_points()]) for e in msp if e.dxf.layer == "CUT" and e.dxftype() == "LWPOLYLINE"]
    circ = [(e.dxf.center.x, k * e.dxf.center.y, e.dxf.radius) for e in msp if e.dxf.layer == "CUT" and e.dxftype() == "CIRCLE"]
    odd = {e.dxftype() for e in msp if e.dxf.layer == "CUT"} - {"LWPOLYLINE", "CIRCLE"}
    return polys, circ, odd


def cut_items(path):
    polys, circ, _ = geometry(path)
    return [[round(v, 3) for v in p.bounds] + [round(p.area, 2)] for p in polys], sorted([round(v, 3) for v in c] for c in circ)


made = {}
for name, (poly, rounds, stuff) in parts.items():
    path = os.path.join(OUT, name + ".dxf")
    dump(path, name)
    polys, circ, odd = geometry(path)
    polys.sort(key=lambda p: -p.area)
    solid = polys[0].difference(unary_union(polys[1:])) if len(polys) > 1 else polys[0]
    want = sum(len(at) for _, at, _ in rounds)
    check(poly.geom_type == "Polygon" and all(p.is_valid for p in polys) and not odd and len(circ) == want and abs(solid.area - poly.area) < 1,
          f"{name}: one piece, {polys[0].bounds[2] - polys[0].bounds[0]:.1f} x {polys[0].bounds[3] - polys[0].bounds[1]:.1f}, {len(polys) - 1} openings and {len(circ)} round holes read back")
    least = 1.5 if name not in ("sink_plate", "base", "jet_plate") else 2.0
    wall = min((solid.boundary.distance(Point(x, y)) - r) if solid.contains(Point(x, y)) else -1 for x, y, r in circ)
    pair = min(math.dist(a[:2], c[:2]) - a[2] - c[2] for i, a in enumerate(circ) for c in circ[i + 1:])
    check(min(wall, pair) >= least, f"{name}: {min(wall, pair):.1f} of material left at the thinnest between holes and edges, need {least}")
    made[name] = (solid, circ)
    if CHECK:
        kept = os.path.join(HERE, "cut", name + ".dxf")
        check(os.path.exists(kept) and cut_items(kept) == cut_items(path), f"{name}.dxf on disk is this drawing")

metal = made["shield"][0]
for n, (x, y) in F["PILLARS"].items():
    d = metal.distance(Point(x, y)) - 9
    check(d >= 16.7, f"{n}'s lug to the metal as drawn: {d:.1f}, need 16.7")
lin = made["lining"][0]
raw = [p for e in ezdxf.readfile(os.path.join(OUT, "lining.dxf")).modelspace() if e.dxftype() == "LWPOLYLINE" for p in e.get_points()]
ys = [p[1] for p in raw]
front = [p[1] for p in raw if p[0] < F["LINING"][0] + 0.01]
check(max(ys) - max(front) > 40 and abs(min(front) - min(ys)) < 0.01, "not mirrored: with the front at the left, the heatsink's cut-out (the cook's left) is at the top")
check(not lin.intersects(rect(hs)), "the heatsink passes the lining's cut-out, corners rounded")
over = metal.difference(lin.buffer(0.01)).area
check(over < 1, f"every part of the metal has lining under it ({over:.0f} mm2 without)")
both = [c for c in made["shield"][1] if min(math.dist(c[:2], q[:2]) for q in made["lining"][1]) < 0.01]
check(len(both) == len(made["shield"][1]), "each of the shield's holes has its twin in the lining")
fin = [round((v - 2.95) / 7.9 % 1, 2) for _, v in TOSINK]
check(all(0.4 <= q <= 0.6 for q in fin), "the plate's screws meet the heatsink between fins")
strip = box(9, -2.5, 123.5, 27.5)
check(all(strip.distance(Point(q)) >= 4 for q in TOSINK), "their heads clear the insulating strip")
print("RESULT: " + ("PASS" if not fails else f"{fails} FAIL"))
sys.exit(1 if fails else 0)
