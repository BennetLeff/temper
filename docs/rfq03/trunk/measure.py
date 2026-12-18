"""Measure the trial only in the verified, disposable harness assembly."""

import json
import math
import sys
from itertools import combinations
from pathlib import Path

from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeEdge, BRepBuilderAPI_MakeWire
from OCP.BRepPrimAPI import BRepPrimAPI_MakeCylinder
from OCP.GC import GC_MakeArcOfCircle
from OCP.gp import gp_Ax2, gp_Dir, gp_Pnt, gp_Vec

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / "harness"))
import scene as s  # noqa: E402

layout = json.loads((here / "layout.json").read_text())
previous = json.loads((here.parent / "harness/paths.json").read_text())
post = "electronics_SELV_crossing_posts"
legacy = "harness_pan_RTD_to_controller"
discard = {legacy, post, "sensor_coil_sensor_four_wire_cable_ALLOCATION"}
assert len(s.env.keys() - discard) == 553 and s.hot.isdisjoint(discard)
base = "enclosure_bottom_chassis_with_locator_tangs"
records = []
drawing = {}


def record(case, key, value, part):
    assert math.isfinite(value)
    records.append(f"{case}\t{key}\t{value:.5f}\t{part}")


def inspect(name, obj, r=0, mate=()):
    hits = s.check(obj, r, 32)
    for kind, domain in (
        ("power", s.hot),
        (
            "obstacle",
            s.env.keys()
            - discard
            - set(mate)
            - ({"R8.BOARD"} if name in ("Plug3", "Plug12") else set()),
        ),
    ):
        best = min(((v, n) for v, n in hits if n in domain), default=(32, "lower_bound"))
        record(name, kind, *best)
    for n in mate:
        value = next(v for v, k in hits if k == n)
        assert abs(value) < 1e-5, (name, n, value)
    return hits


def line(a, b):
    return BRepBuilderAPI_MakeEdge(gp_Pnt(*a), gp_Pnt(*b)).Edge()


def route(points, radius):
    # No automatic radius reduction. Adjacent tangencies must fit on each leg.
    wire = BRepBuilderAPI_MakeWire()
    length = 0
    last = points[0]
    display = [last]
    for a, b, c in zip(points[:-2], points[1:-1], points[2:], strict=True):
        u = gp_Vec(gp_Pnt(*a), gp_Pnt(*b)).Normalized()
        v = gp_Vec(gp_Pnt(*b), gp_Pnt(*c)).Normalized()
        angle = u.Angle(v)
        cut = radius * math.tan(angle / 2)
        start = gp_Pnt(*b).Translated(u.Multiplied(-cut))
        end = gp_Pnt(*b).Translated(v.Multiplied(cut))
        assert gp_Vec(gp_Pnt(*last), start).Dot(u) > 1e-5
        wire.Add(line(last, start.Coord()))
        arc = GC_MakeArcOfCircle(start, u, end).Value()
        assert abs(arc.BasisCurve().Radius() - radius) < 1e-6
        wire.Add(BRepBuilderAPI_MakeEdge(arc).Edge())
        length += math.dist(last, start.Coord()) + angle * radius
        lo, hi = arc.FirstParameter(), arc.LastParameter()
        display.extend(arc.Value(lo + (hi - lo) * i / 24).Coord() for i in range(25))
        last = end.Coord()
    end = points[-1]
    assert gp_Vec(gp_Pnt(*last), gp_Pnt(*end)).Dot(gp_Vec(gp_Pnt(*points[-2]), gp_Pnt(*end))) > 0
    wire.Add(line(last, end))
    assert wire.IsDone()
    return wire.Wire(), length + math.dist(last, end), display + [end]


# Controls. The old I5 allocation and the wider plug occupy the same center.
inspect("I5", s.box(135, 285, 57, 11, 10, 10))
old = inspect("InlineOld", s.box(135, 285, 55, 28, 18, 14))
record("InlineOld", "post", next(v for v, n in old if n == post), post)
objects = {}


def add(name, obj, r=0, mate=()):
    objects[name] = (obj, r)
    return inspect(name, obj, r, mate)


lengths = {}
for name, data in layout.items():
    obj, length, display = route(data["points"], data["radius"])
    lengths[name] = length
    record(name, "length", length, "analytic")
    if data["radius"]:
        record(name, "bend", data["radius"], "centerline")
    if name == "Direct":
        inspect(name, obj, data["diameter"] / 2)
        continue
    drawing[name] = [[round(m, 5) for m in p] for p in display]
    hits = add(name, obj, data["diameter"] / 2)
    if name == "Pigtail":
        record(name, "old_post", next(v for v, n in hits if n == post), post)
record("Loop", "extra", lengths["Pigtail"] - lengths["Direct"], "same_endpoints")

# Centered X,Y and lower Z. Last three dimensions are full sizes.
boxes = {
    "Inline": (173, 225, 60, 18, 28, 14),
    "Tail": (173, 245, 62, 10, 12, 10),
    "Entry": (173, 201, 62, 10, 20, 10),
    "Split": (173, 112, 61.5, 8, 24, 11),
    "Bed": (173, 227, 56, 10, 22, 4),
    "Plug3": (152, 86, 24.6, 12.4, 5.75, 9.8),
    "Plug12": (126, 86, 24.6, 9.9, 5.75, 9.8),
}
for name, b in boxes.items():
    mates = {
        "Bed": ("electronics_harness_lane_bracket_235",),
        "Plug3": ("R8.J3",),
        "Plug12": ("R8.J12",),
    }
    hits = add(name, s.box(*b), mate=mates.get(name, ()))
    if name in ("Plug3", "Plug12"):
        record(name, "seat", next(v for v, n in hits if n == "R8.BOARD"), "R8.BOARD")

# Compare provisional plug boxes with the actual R8 header solids.
slab = "electronics_native21_board"
for ref in ("J3", "J9", "J10", "J12", "J14", "J15"):
    record(ref, "header", s.g["to_part"](s.r8[ref], slab), slab)


def cylinder(start, axis, r, length):
    return BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(*start), gp_Dir(*axis)), r, length).Shape()


def cut(solid, hole):
    result = BRepAlgoAPI_Cut(solid, hole)
    assert result.IsDone()
    assert len(list(s.g["solids"](result.Shape()))) == 1
    return result.Shape()


for x in (60, 120):
    tag = str(x)
    add("Stem" + tag, cylinder((x, 281, 11), (0, 0, 1), 3.5, 47), 0, [base])
    block = cut(s.box(x, 281, 58, 10, 11, 15), cylinder((x - 6, 281, 67), (1, 0, 0), 2.6, 12))
    add("Guide" + tag, block)
saddle = cut(s.box(173, 165.5, 56, 10, 10, 17), cylinder((173, 159.5, 67), (0, 1, 0), 3.4, 12))
add("Saddle", saddle, 0, ["electronics_harness_lane_bracket_165"])
# A loose keeper captures the apex in Z, with space for the return to slide in Y.
tight = cut(s.box(2, 365, 61, 20, 22, 12), s.box(2, 365, 63, 22, 18, 8))
record("Tight", "slot", s.distance(objects["Pigtail"][0], tight) - 2.25, "short_keeper")
keeper = cut(s.box(2, 364, 61, 20, 24, 12), s.box(2, 364, 63, 22, 20, 8))
# The through-slot splits the box if open on both Y faces. Both end walls must remain.
add("Keeper", keeper)
add("Foot", s.box(2, 357, 11, 9, 10, 50), 0, [base])
for ref in ("J9", "J14", "J15"):
    objects[ref] = (s.wire(previous[ref]["sampled"]), previous[ref]["od"] / 2)


def separation(a, b):
    obj, r = objects[a]
    other, r2 = objects[b]
    return s.distance(obj, other) - r - r2


for n in ("Pigtail", "Jacket", "J3", "J12"):
    print(n, [r for r in records if r.startswith(n + "\t")], flush=True)

# Exact straight-line envelope for an additional 12 mm of axial travel.
# The loop apex moves 1/2 the distance. Its two vertical legs lengthen equally.
inspect("InlineSweep", s.box(173, 231, 60, 18, 40, 14))
inspect("TailSweep", s.box(173, 251, 62, 10, 24, 10))
inspect("ApexSweep", s.box(2, 358, 64.75, 36.5, 24.5, 4.5))
for stroke in range(13):
    p = [v.copy() for v in layout["Pigtail"]["points"]]
    p[4][1] += stroke / 2
    p[5][1] += stroke / 2
    p[-1][1] += stroke
    obj, length, _ = route(p, 14)
    assert abs(length - lengths["Pigtail"]) < 1e-6
    record(f"Travel{stroke}", "slot", s.distance(obj, keeper) - 2.25, "Keeper")
    record(f"Travel{stroke}", "lead", p[-2][1] - 14 - p[-1][1] - 12, "straight_after_tail")
    record(f"Travel{stroke}", "length", length, "analytic")
    record(f"Travel{stroke}", "foot", s.distance(obj, objects["Foot"][0]) - 2.25, "Foot")

# Only listed interfaces may touch. Include prior trial leads, even at the split.
joints = {
    ("Pigtail", "Inline"),
    ("Pigtail", "Tail"),
    ("Inline", "Tail"),
    ("Inline", "Bed"),
    ("Inline", "Entry"),
    ("Entry", "Jacket"),
    ("Jacket", "Split"),
    ("Split", "J3"),
    ("Split", "J12"),
    ("J3", "Plug3"),
    ("J12", "Plug12"),
    ("Foot", "Keeper"),
    ("Stem60", "Guide60"),
    ("Stem120", "Guide120"),
}
bores = {("Pigtail", "Guide60"), ("Pigtail", "Guide120"), ("Jacket", "Saddle")}
others = []
for a, b in combinations(objects, 2):
    if {a, b} <= {"J9", "J14", "J15"}:
        continue
    d = separation(a, b)
    if (a, b) in joints or (b, a) in joints:
        assert d < 1e-5, (a, b, d)
    elif (a, b) in bores or (b, a) in bores:
        record(a, "bore", d, b)
    else:
        others.append((d, a, b))
        assert d >= 1, (a, b, d)
for name in objects:
    value, other = min((v, b if a == name else a) for v, a, b in others if name in (a, b))
    record(name, "new_gap", value, other)
record("Pairs", "count", len(others) + len(joints) + len(bores), "including_intentional")
Path("trial.tsv").write_text("\n".join(records) + "\n")
Path("curves.json").write_text(
    json.dumps({"curves": drawing, "boxes": boxes}, sort_keys=True, indent=1) + "\n"
)
