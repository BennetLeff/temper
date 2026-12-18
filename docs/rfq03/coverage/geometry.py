"""Measure on the disposable U61/R43 replay and an independently exported R8 controller."""

import csv
import hashlib
import json
import math
import sys
from functools import lru_cache
from pathlib import Path

from OCP.Bnd import Bnd_Box
from OCP.BRepBndLib import BRepBndLib
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeVertex, BRepBuilderAPI_Transform
from OCP.BRepExtrema import BRepExtrema_DistShapeShape
from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox
from OCP.gp import gp_Pnt, gp_Trsf, gp_Vec
from OCP.IFSelect import IFSelect_RetDone
from OCP.STEPControl import STEPControl_Reader
from OCP.TopAbs import TopAbs_SOLID
from OCP.TopExp import TopExp_Explorer

order, step, original = map(Path, sys.argv[1:])
assert Path(".scratch").exists()
sys.path.insert(0, str(order / "body-rfq03"))
sys.path.insert(0, str(Path.cwd() / "src"))
import r32_world as r32  # noqa: E402
import r33_world as r33  # noqa: E402
import r34_world as r34  # noqa: E402
import r38_world as r38  # noqa: E402
import r40_world as r40  # noqa: E402
import r43_world as r43  # noqa: E402
from read_step import get  # noqa: E402


def solids(shape):
    it = TopExp_Explorer(shape, TopAbs_SOLID)
    while it.More():
        yield it.Current()
        it.Next()


def bounds(shape):
    b = Bnd_Box()
    BRepBndLib.AddOptimal_s(shape, b, False, False)
    return tuple(b.Get())


def named(path, outline):
    output = {}
    for ref, shape in get(str(path)):
        box = bounds(shape)
        if ref.startswith("=>"):
            assert math.dist(box, outline) < 0.001
            ref = "BOARD"
        assert ref not in output
        output[ref] = shape
    return output


def gap(a, b):
    return math.hypot(*(max(0, a[i] - b[i + 3], b[i] - a[i + 3]) for i in range(3)))


def distance(a, b):
    result = BRepExtrema_DistShapeShape(a, b)
    assert result.IsDone() and math.isfinite(result.Value())
    return result.Value()


def point(xyz):
    return BRepBuilderAPI_MakeVertex(gp_Pnt(*xyz)).Vertex()


def shifted(shape):
    tr = gp_Trsf()
    tr.SetTranslation(gp_Vec(-58, 110, 23))
    return BRepBuilderAPI_Transform(shape, tr, True).Shape()


catalog = {p["name"]: p for p in json.loads(Path("catalog.json").read_text())}
archived = {p["name"]: p for p in json.loads((original / "catalog.json").read_text())}
assert len(catalog) == 228 and archived.keys() == catalog.keys()
for row in catalog.values():
    assert hashlib.sha256(Path(row["file"]).read_bytes()).hexdigest() == row["sha256"]


@lru_cache(None)
def parts(name):
    reader = STEPControl_Reader()
    assert reader.ReadFile(catalog[name]["file"]) == IFSelect_RetDone and reader.TransferRoots()
    items = [(s, bounds(s)) for s in solids(reader.OneShape())]
    assert items
    return items


def to_part(shape, name, cutoff=math.inf):
    box = bounds(shape)
    best = math.inf
    for solid, bb in parts(name):
        if gap(box, bb) <= min(cutoff, best) + 0.001:
            best = min(best, distance(shape, solid))
    return best


power = named(step, (0, -190, 0, 290, 0, 1.493))
counts = {ref: sum(1 for _ in solids(sh)) for ref, sh in power.items()}
assert len(counts) == 361 and min(counts.values()) > 0 and sum(counts.values()) == 413
controller = named("ready.step", (20, -96, 0, 226, -20, 1.51))
assert len(controller) == 344
with (order / "body-rfq03/bodies.tsv").open() as f:
    records = {r["Ref"]: r for r in csv.DictReader(f, delimiter="\t") if r["Job"] == "r8"}
assert set(records) == set(controller) - {"BOARD"}
for ref, b in records.items():
    x, y, z, X, Y, Z = bounds(controller[ref])
    expected = [
        float(b[k])
        for k in (
            "STEP_left_mm",
            "STEP_top_Ydown_mm",
            "STEP_min_Z_mm",
            "STEP_right_mm",
            "STEP_bottom_Ydown_mm",
            "STEP_max_Z_mm",
        )
    ]
    assert math.dist([x, -Y, z, X, -y, Z], expected) < 0.00001, ref
r8 = {ref: shifted(shape) for ref, shape in controller.items()}
supports = [
    p["bbox"]
    for p in catalog.values()
    if p["name"].startswith("electronics_controller_snap_support_")
]
centres = sorted([round((s[0] + s[3]) / 2, 3), round((s[1] + s[4]) / 2, 3)] for s in supports)
holes = json.loads(Path("boards.json").read_text())["r8"]["holes"]
assert len(holes) == 6 and all(h[2] == 2 for h in holes)
assert centres == sorted([x - 58, 110 - y] for x, y, _ in holes)
print("Registered 343 RFQ controller bodies to six R43 support centres.", flush=True)

# Use the generator coordinates. The old wire list rounded its points, and some
# component names there were inferred solely by proximity.
paths = {n: r for n, r in r32.route_ends().items() if n not in r33.UI_ROUTES}
# R34.route_ends() stays empty until its whole assembly is built. Read its
# actual winding-to-lug generator rather than inheriting the old 6 mm stubs.
for name, pts in r34.lead_points().items():
    paths[name] = (pts[0], pts[-1], r34.D_LEAD)
for mod in (r33, r38, r40, r43):
    paths.update(mod.route_ends())
for key, side, y in [
    ("harness_TCO_J3p1_to_sink_TCO", 0, 224.19),
    ("harness_TCO_glass_TCO_to_J3p2", 1, 232.11),
]:
    row = list(paths[key])
    assert row[side] == (76.65, y, 51.5)
    row[side] = (76.65, y, 45.5)
    paths[key] = tuple(row)
listed = {
    v["route"]: v
    for v in json.loads((original / "evidence/harness/harness-list.json").read_text())["routes"]
}
assert len(paths) == 25 and paths.keys() == listed.keys() == {
    n for n, p in catalog.items() if p["group"] == "harness"
}
ends = []
for name, (a, b, od) in sorted(paths.items()):
    for label, pt in zip(("a", "b"), (a, b), strict=True):
        target = listed[name]["end_" + label]
        if name == "harness_NTC_coil_to_thermal_sense" and label == "a":
            target = "sensor_coil_winding_NTC"
        assert listed[name]["od_mm"] == od
        v = point(pt)
        assert to_part(v, name) < 0.01, (name, pt)
        ref = target.removeprefix("electronics_controller_").split("_")[0]
        if not target.startswith("electronics_controller_J"):
            ref = "U4" if target == "electronics_controller_ESP32_S3_WROOM_1" else ""
        if name == "harness_rim_NTC_breakout_to_J12" and label == "a":
            ref = ""  # branch of the jacket, not the nearest controller connector
            target = "harness_pan_RTD_to_controller"
        ends.append(
            [
                name,
                label,
                list(pt),
                od,
                target,
                round(to_part(v, target), 4),
                ref,
                round(distance(v, r8[ref]), 4) if ref else None,
            ]
        )
print("Checked 50 ends against route solids and 50 historical targets.", flush=True)


# Replace the six-support controller allocation, its assigned parts and connectors.
# Retain all supports, harnesses, barriers and other assemblies.
def scope(n, p):
    if p["kind"] == "reference":
        return "reference"
    if n in (
        "electronics_SELV_controller_board",
        "electronics_SELV_controller_components_ENVELOPE",
        "electronics_controller_ESP32_S3_WROOM_1",
    ) or n.startswith("electronics_controller_J"):
        return "replaced"
    return "screened"


groups = {n: scope(n, p) for n, p in catalog.items()}
assert list(groups.values()).count("screened") == 214
# One conservative enclosure of all the R8 geometry lets us reject bulky
# solids such as the wrapper and L-shaped power PCB before checking fragments.
boxes = {ref: bounds(sh) for ref, sh in r8.items()}
bb = [min(b[k] for b in boxes.values()) for k in range(3)] + [
    max(b[k] for b in boxes.values()) for k in range(3, 6)
]
envelope = BRepPrimAPI_MakeBox(gp_Pnt(*bb[:3]), gp_Pnt(*bb[3:])).Shape()
candidates = []
for name, kind in sorted(groups.items()):
    if (
        kind == "screened"
        and gap(bb, catalog[name]["bbox"]) <= 1.002
        and to_part(envelope, name, 1.002) <= 1.002
    ):
        candidates.append(name)
print("R8 envelope candidates", len(candidates), flush=True)
close = []
for ref, sh in sorted(r8.items()):
    bb = boxes[ref]
    for name in candidates:
        if gap(bb, catalog[name]["bbox"]) > 1.002:
            continue
        d = to_part(sh, name, 1.001)
        if d < 1:
            close.append([ref, name, round(d, 5)])
print("R8 pairs under 1 mm", len(close), flush=True)
# Recheck the historical C53 access prisms with the actual R8 neighbours.
# Retain the original 1 mm plan allowance and 30 mm height. Also test the
# unexpanded body-sized column to distinguish a nominal hit from a lost margin.
corridors = {}
for ref, x, y, w, d in (
    ("J9", 43.5, 86, 12.4, 5.75),
    ("J14", 66, 86, 5.9, 4.5),
    ("J15", 104.5, 86, 14.9, 5.75),
):
    assert boxes[ref][0] < x < boxes[ref][3] and boxes[ref][1] < y < boxes[ref][4]
    corridors[ref] = []
    for extra in (0, 1):
        col = BRepPrimAPI_MakeBox(
            gp_Pnt(x - w / 2 - extra, y - d / 2 - extra, 24.61), w + 2 * extra, d + 2 * extra, 30
        ).Shape()
        box = bounds(col)
        hits = [
            r
            for r, shape in r8.items()
            if r != ref and gap(box, boxes[r]) < 0.001 and distance(col, shape) < 0.001
        ]
        hits.extend(
            n
            for n, scope_ in groups.items()
            if scope_ == "screened"
            and gap(box, catalog[n]["bbox"]) < 0.002
            and to_part(col, n, 0.001) < 0.001
        )
        corridors[ref].append(sorted(hits))
    assert set(corridors[ref][0]) <= set(corridors[ref][1])
print("C53 probe columns, nominal and expanded", corridors)
result = {
    "corridors": corridors,
    "power": counts,
    "ends": ends,
    "scope": groups,
    "close": close,
    "changed": sorted(n for n, p in catalog.items() if p["sha256"] != archived[n]["sha256"]),
}
Path("registered.json").write_text(json.dumps(result, sort_keys=True, indent=1) + "\n")
