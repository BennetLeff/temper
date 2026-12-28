#!/usr/bin/env python3
"""Cutting drawings for the cooker box's flat parts, DXF, 1:1, mm. Needs ezdxf and shapely:
~/.local/share/temper/cadenv/bin/python cut.py [--check] [--break]     (first run layout.py: it writes cut/frame.json)

Every number comes from layout.py's frame. The files show each part from ABOVE with the front at the left, so y is turned over: DXF counts it upward. The heatsink's plate is seen from the devices. CUT is cut through, NOTE is not cut.
It then reads each file back and checks it. --check compares with the files on disk and writes nothing. --break moves one hole and must fail. Exit 1 on any FAIL."""
import json, math, os, sys, tempfile
import ezdxf
from shapely.geometry import Point, Polygon, box
from shapely.ops import unary_union
sys.dont_write_bytecode = True
import dims as D

HERE = os.path.dirname(os.path.abspath(__file__))
F = json.load(open(os.path.join(HERE, "cut/frame.json")))
CHECK, BREAK = "--check" in sys.argv, "--break" in sys.argv
OUT = tempfile.mkdtemp() if CHECK or BREAK or __name__ != "__main__" else os.path.join(HERE, "cut")
fails = 0


def check(ok, text):
    global fails
    fails += not ok
    print(("PASS " if ok else "FAIL ") + text)


rect = lambda b: box(b[0], b[2], b[1], b[3])
SUP = {**F["STACK"], **F["POSTS"]}
AX, AY = F["AXIS"]


def soft(p, r=3.0):
    """Round the inner corners, so nothing cracks from them and any cutter can follow."""
    return p.buffer(r, 24).buffer(-r, 24)


def drain_holes(size, more):
    """The ovals round the three drain pipes, longer along x; more: wider than the pipe or its flange by so much in all."""
    a, b = (v + more for v in size)
    return unary_union([box(x - (a - b) / 2, y - 1e-6, x + (a - b) / 2, y + 1e-6).buffer(b / 2, 24) for x, y in D.DRAINS])


PIPE_OUT = tuple(v + 2 * D.PIPE["wall"] for v in D.PIPE["bore"])
WINDOWS = [(98, 122, 52, 92), (-1, 18, 109, 121), (243, 290, 68, 80), (29, 40, 60, 73), (57, 68, 133, 145), (30, 43, 168, 180), (19, 36, 128, 139)]   # BENCH-S57 A.3
M3, M4 = 3.4, 4.5
bolts = [(x + s * 11, y) for x, y in F["PILLARS"].values() for s in (-1, 1)]                       # the post blocks' nylon screws
off = lambda ps, x0, y0: [(x - x0, y - y0) for x, y in ps]
# name: (outline with its large openings, [(diameter, centres, what)], thickness and stuff, notes)
parts = {}
lining = soft(rect(F["LINING"]).difference(unary_union([rect(F[k]) for k in ("NOTCH", "LNOTCH", "HNOTCH", "SCOOP")] + [rect(q) for q in F["CORNERS"]]))).difference(drain_holes(PIPE_OUT, 0.6))
parts["lining"] = (lining, [(M3, list(F["STACK"].values()), "M3 stacks"), (M4, list(F["POSTS"].values()), "M4 posts"), (2 * F["HOLE_R"], list(F["PILLARS"].values()), "brass posts"), (M3, bolts, "post blocks"),
                            (M4, [F["STUD"]], "earth stud")], "polycarbonate 1.5 mm, UL 94 V-0 or V-2")
on = lambda d: [q for n, q in sorted(d.items()) if n in F["ONMETAL"]]
shield = soft(soft(rect(F["SHIELD"]).difference(unary_union([rect(F["SNOTCH"]), rect(F["INOTCH"]), rect(F["CORNERS"][0]), rect(F["CORNERS"][2])]))).difference(rect(F["SLOT"]))).difference(drain_holes(D.PIPE["flange"], 0.6))
parts["shield"] = (shield, [(M3, on(F["STACK"]), "M3 stacks"), (M4, on(F["POSTS"]), "M4 posts"), (M4, [F["STUD"]], "earth stud")], "aluminium 5052 1.5 mm, deburred both sides")
cover = rect(F["COVER"]).difference(rect(F["COVER_CUT"]))
incover = lambda d: [tuple(q) for q in d.values() if cover.buffer(-4).contains(Point(q))]
for q in F["PILLARS"].values():                                    # the post blocks and their fences stand on the lining, inside these
    cover = cover.difference(Point(q).buffer(F["FENCE"][0] + 0.5, 48))
parts["cover"] = (cover, [(M3, incover(F["STACK"]), "M3 stacks"), (M4, incover(F["POSTS"]), "M4 posts")], "G10 1.6 mm")
J = F["jet"]


def eye():
    """Hole for the sprung sensor, with its three notches 60 degrees off the locked places."""
    a = lambda k: math.radians(D.EYE_TURN + 60 + 120 * k)                # in the 3D files' axes, X = y, Y = x
    r0, r1, w = D.EYE_NOTCH
    at = lambda t, r, s: (AX + r * math.sin(t) + s * math.cos(t), AY + r * math.cos(t) - s * math.sin(t))
    return unary_union([Point(AX, AY).buffer(D.EYE_R, 90)] + [Polygon([at(a(k), r0 - 3, -w / 2), at(a(k), r1, -w / 2), at(a(k), r1, w / 2), at(a(k), r0 - 3, w / 2)]) for k in range(3)])


ts = F["THERMO"]["coil air thermostat"]
parts["jet_plate"] = (soft(rect(F["JET"]).difference(rect(F["CORNERS"][0]))).difference(eye()), [(J["d"], J["holes"], "jets"), (12, J["leads"], "coil leads"), (5, [J["sensor"]], "coil sensor lead"), (M3, J["lugs"], "coil former, nylon"), (M3, [F["EARTH_SCREW"]["rear"]], "rear earth strip"), (3.2, [(ts[0] + 3.5, (ts[2] + ts[3]) / 2)], "thermostat, nylon"), (M4, D.HANG, "up to the seat strips; countersink 90 deg to 9.0 from BELOW, heads flush")], "G10 3.2 mm")
b = (F["IN"][0] - F["WALL"], F["IN"][1] + F["WALL"], F["IN"][2] - F["WALL"], F["IN"][3] + F["WALL"])
base = rect(b).buffer(-8).buffer(8, 24)
for w in WINDOWS:
    base = base.difference(rect(w).buffer(-2).buffer(2, 24))
base = base.difference(drain_holes(PIPE_OUT, 2.0))
lugs = [(q, (w[2] + w[3]) / 2) for w in WINDOWS for q in (w[0] - 6, w[1] + 6)]
parts["base"] = (base, [(M3, list(F["board_holes"].values()), "power board"), (M4, list(F["POSTS"].values()), "tray posts"), (M3, lugs, "window covers"), (8, F["SINK_FEET"], "heatsink, floating"),
                       (M4, D.WALL_FEET, "walls"), (M3, [q[:2] for q in D.FLOOR], "printed parts on the floor")], "G10 3.2 mm")
# the heatsink's plate, seen from the devices: u from its left end (board x -12), v from its lower edge (bench-sink-r1's drill table)
hs = F["HEATSINK"]
uv = lambda x, z: (x - hs[0], z - 11.6 - 4.5)
t0, z0 = F["THERMO"]["heatsink thermostat"], F["THERMO"]["heatsink thermostat"][4:]
sinkm3 = [(89.8, 35.5), (106.2, 42.5), uv(t0[0] + 3.5, (z0[0] + z0[1]) / 2)]
TOSINK = [(28, 38.5), (64, 38.5), (126, 38.5), (64, 62.2)]
ENDS, BACKING, BAR = [(4.5, 6.9), (128.5, 6.9)], [(31, 23.5), (71, 23.5)], [(5, 14.2), (127.5, 14.2)]   # M3 at the ends: an M4 head would break out of the edge                  # between fins: 2.95 + 7.9 n are the fins' middles
parts["sink_plate"] = (box(0, 0, 133, 77), [(2.5, sinkm3, "tap M3: sensor, cutoff clamp, thermostat"), (2.05, BACKING, "tap M2.5: the 2 mm plate"), (3.3, BAR + [(122, 67.5)], "tap M4: two bar screws, earth"), (M3, ENDS, "countersink M3 on the device side; tap the heatsink M3 below"), (M4, TOSINK, "countersink M4 on the device side; tap the heatsink M4 below")], "aluminium 6061 6 mm, device side flat to 0.1")
# deck: pockets are drawn on their own layers; the STEP file has the depths
dk = rect(D.OUT).buffer(-D.DECK_EDGE, join_style=2)
dk = dk.buffer(-8 + D.DECK_EDGE).buffer(8 - D.DECK_EDGE, 24).difference(rect(D.OPENING).buffer(-3).buffer(3, 24)).difference(rect(D.WINDOW).buffer(-2).buffer(2, 24))
under = lambda q: not rect(D.OPENING).buffer(3).contains(Point(q))
parts["deck"] = (dk, [(M4, D.DECK_SCREWS, "countersunk from above, to the walls"), (13, D.BUTTONS, "buttons")], "G11 (or FR5) 6.35 mm, cut edges sealed with epoxy")
inner = lambda d: rect(D.OUT).buffer(-8).buffer(8 - d, 24)
STEP_IN = inner(D.SEAL["to"]).union(inner(D.SEAL["slim"]).intersection(unary_union([rect((*D.SLIM["left"], D.OUT[2], D.Y0 + 9)), rect((D.X1 - 9, D.OUT[1], *D.SLIM["rear"]))])))      # the foam's step is narrower where the rail does not lap
POCKETS = {"deck": [("POCKET_ABOVE_3.2_DEEP", rect(D.LENS)), ("POCKET_ABOVE_0.6_DEEP", rect(D.BUTTON_PAD)), ("POCKET_BELOW_4.35_DEEP", rect(D.TAB_POCKET)), (f"STEP_BELOW_{D.SEAL['deep']:.1f}_DEEP_OUTSIDE_THIS_LINE", STEP_IN)]}
dimple = (AX + D.EYE_DIMPLE[0] * math.sin(math.radians(D.EYE_TURN)), AY + D.EYE_DIMPLE[0] * math.cos(math.radians(D.EYE_TURN)))
BLIND = {"jet_plate": [(D.EYE_DIMPLE[1], [dimple], f"blind, {D.EYE_DIMPLE[2]} deep from BELOW")], "deck": [(3.3, [q for q in D.HANG if under(q)], "tap M4 5 deep from below"), (2.5, [q[:2] for q in D.UI_POSTS] + D.TAB_SCREWS, "tap M3 5 deep from below")]}
for n, q in D.STRIPS.items():
    parts["seat_" + n] = (rect(q), [(3.3, [p for p in D.HANG if rect(q).contains(Point(p))], "tap M4")] if any(rect(q).contains(Point(p)) for p in D.HANG) else [], "G10 3.2 mm")
slot = lambda x, y: Point(x, y).buffer(1.7, 24).union(Point(x + 0, y - 1.5).buffer(1.7, 24)).union(Point(x, y + 1.5).buffer(1.7, 24)).convex_hull
parts["post_block"] = (Point(0, 0).buffer(D.BLOCK_R, 48).difference(unary_union([slot(-11, 0), slot(11, 0)])), [(8.1, [(0, 0)], "brass post: ream to fit it")], "G10 6.35 mm; 2 off")
for n, e in F["EARTH"].items():                                    # stainless: earthed strips in the floors of the coil air's two outlets
    q = rect(e)
    for p in D.HANG:
        q = q.difference(Point(p).buffer(4.4, 24))
    parts["earth_strip_" + n] = (q, [(M3, [F["EARTH_SCREW"][n]], "M3 screw with the earth lead's lug below")], f"stainless steel 304, {F['EARTH_T']} mm, deburred; or cut it from shim stock with scissors")
parts["back_plate"] = (box(0, 0, 79.5, 26), [(2.7, [(21.5, 23), (61.5, 23)], "countersink M2.5 on the face shown, heads flush")], "aluminium 6061 or 5052 2.0 +-0.1 mm, flat, deburred")
parts["mica"] = (box(-126.5, -126.5, 126.5, 126.5), [(D.MICA_HOLE, [(0, 0)], "pan sensor")], "phlogopite mica 0.5 mm")
parts["lens"] = (box(-16.3, -46.3, 16.3, 46.3).buffer(-2).buffer(2, 24), [], "clear polycarbonate 3 mm, hard-coated")
for i, w in enumerate(WINDOWS):
    parts[f"window_cover_{i + 1}"] = (box(w[0] - 10, w[2] - 4, w[1] + 10, w[3] + 4), [(M3, [(w[0] - 6, (w[2] + w[3]) / 2), (w[1] + 6, (w[2] + w[3]) / 2)], "to the base")], "G10 1.6 mm")
if BREAK:
    parts["shield"][1][0][1][0] = (150.0, 90.0)

TITLES = {"lining": "Lining", "shield": "Shield", "cover": "Cover over the shield's opening", "jet_plate": "Jet plate", "base": "Base", "sink_plate": "Heatsink plate", "deck": "Deck", "post_block": "Post block", "earth_strip_rear": "Earthed strip, rear outlet", "earth_strip_left": "Earthed strip, left outlet", "back_plate": "Plate behind the four transistors", "mica": "Mica sheet under the glass", "lens": "Display window",
          **{"seat_" + n: f"Seat strip, {n}" for n in D.STRIPS}, **{f"window_cover_{i + 1}": f"Cover for base window {i + 1}" for i in range(len(WINDOWS))}}


OFF = {"post_block": 2}


def up(name):
    return 1 if name in ("sink_plate", "back_plate") else -1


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
    for layer, q in POCKETS.get(name, []):
        doc.layers.add(layer, color=5)
        msp.add_lwpolyline([(round(x, 4), round(-y, 4)) for x, y in list(q.exterior.coords)[:-1]], close=True, dxfattribs={"layer": layer})
    for d, at, what in BLIND.get(name, []):
        layer = what.upper().replace(" ", "_")
        doc.layers.add(layer, color=1)
        for x, y in at:
            msp.add_circle((round(x, 4), round(-y, 4)), d / 2, dxfattribs={"layer": layer})
    x0, y0, x1, y1 = poly.bounds
    foot = min(y0 * up(name), y1 * up(name))
    text = [f"{TITLES[name]}: {x1 - x0:.1f} x {y1 - y0:.1f}, {stuff}. {OFF.get(name, 1)} off. mm. " + ("Seen from the transistors" if up(name) > 0 else "Seen from above, front at the left") + ". For quotation."]
    text += [f"{len(at)} of {d} mm: {what}" for d, at, what in rounds + BLIND.get(name, [])] + [f"{layer.replace('_', ' ').lower()}: {q.bounds[2] - q.bounds[0]:.1f} x {q.bounds[3] - q.bounds[1]:.1f}" for layer, q in POCKETS.get(name, [])]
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
    wall = min([99.0] + [(solid.boundary.distance(Point(x, y)) - r) if solid.contains(Point(x, y)) else -1 for x, y, r in circ])
    pair = min([99.0] + [math.dist(a[:2], c[:2]) - a[2] - c[2] for i, a in enumerate(circ) for c in circ[i + 1:]])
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
fin = [round((v - 2.95) / 7.9 % 1, 2) for _, v in TOSINK + ENDS]
check(all(0.4 <= q <= 0.6 for q in fin), "the plate's screws meet the heatsink between fins")
strip = box(9, -2.5, 123.5, 27.5)
check(all(strip.distance(Point(q)) >= 4 for q in TOSINK), "their heads clear the insulating strip")
cf = F["CUTOFF"]
live = rect((cf[0] - hs[0], cf[1] - hs[0], cf[4] - 16.1, cf[5] - 16.1))
d = min(live.distance(Point(q)) for q in TOSINK) - 4.2
check(d >= 8, f"the one-shot cutoff's live case to the nearest screw head: {d:.1f}, need 8")
print("RESULT: " + ("PASS" if not fails else f"{fails} FAIL"))
if __name__ == "__main__":
    sys.exit(1 if fails else 0)
