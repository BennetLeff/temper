"""Isolated R43 CAD adapter. Expects a disposable, flattened catalog copy."""

import hashlib
import json
import math
import sys
from dataclasses import replace
from pathlib import Path

from build123d import Align, Box, Compound, Pos, export_step, import_step

root = Path.cwd()
assert (root / ".scratch").exists()
sys.path.insert(0, str(root / "src"))
import harness_r31 as h31  # noqa: E402
import r43_world as w  # noqa: E402
from harness_r11 import _tube  # noqa: E402

cat = json.loads(Path("catalog.json").read_text())
by = {item["name"]: item for item in cat}
anchor = "electronics_PS3_J11_anchor"
lead = "harness_mains_J11_to_PS3_AC"
mate = "electronics_native21_J11_mate"
j3 = "electronics_native21_J3_mate"
fin = w.W42
points, bend = w.centerline("ac")
ties = {t["id"]: t["point"] for t in w.ties()}
body = fin._anchor(ties)
tube = Compound(list(_tube(points, w.OD_AC / 2).solids()))
face = fin._anchor_frame(ties)[1]
assert w.W.J11 == (125.5, 110.2) and w.W.VH3 == (11.82, 12.5)
assert points[0][:2] == (125.5, 110.75)
assert abs(face - 102.75) < 1e-6 and fin.FOOT_HOLES == [(156.6, 111.4), (156.6, 118.4)]
assert abs(w.W.N21_TOP - 27.5) < 1e-6
assert w.W.VH_MATED == 16.5
assert 0.30 <= body.distance(tube) <= 3.00 and bend >= w.BEND_MIN * w.OD_AC
print(
    f"J11 guide    tie {ties['T_J11']}    fin Y {face:.3f}    bend {bend:.3f}    route {w.length(points):.3f}"
)
print(f"Cable to fin {body.distance(tube):.3f}    slots {fin.slot_pairs()['T_J11']}")
print(
    f"Fin extents  {tuple(round(v, 3) for v in (*body.bounding_box().min, *body.bounding_box().max))}"
)


def box(x, y, width, depth, height):
    return Pos(x, y, w.W.N21_TOP) * Box(
        width, depth, height, align=(Align.CENTER, Align.CENTER, Align.MIN)
    )


def write(name, shape):
    entry = by[name]
    path = Path(entry["file"])
    assert path.resolve().is_relative_to(root / "STEP/parts") and not path.is_symlink()
    assert export_step(shape, path)
    loaded = import_step(path)
    bb = loaded.bounding_box()
    entry.update(
        bbox=[round(x, 4) for x in (*bb.min, *bb.max)],
        sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
        volume_mm3=loaded.volume,
        evidence="U69–U72 temporary envelope and guide study",
        part_number="REVIEW ONLY",
    )
    return loaded


# The union over the unknown latch offset is deeper than a single housing.
plug = write(mate, box(*w.W.J11, *w.W.VH3, 16.5))
j3plug = write(j3, box(77.20, 228.15, 12.50, 11.82, 16.5))
# R31 mirrors the earlier route coordinates in X. Change only the endpoint
# height, so the end of each 3 mm diameter capsule reaches the plug plane.
for name, i, pin in [
    ("harness_TCO_J3p1_to_sink_TCO", 0, 224.19),
    ("harness_TCO_glass_TCO_to_J3p2", -1, 232.11),
]:
    (route,) = [r for r in h31.ROUTES if r.name == name]
    assert route.diameter == 3.0 and route.points[i] == (-76.65, pin, 51.5)
    old = import_step(by[name]["file"])
    points3 = list(route.points)
    points3[i] = (-76.65, pin, 45.5)
    adjusted = replace(route, points=tuple(points3))
    path3, radius = h31.route_geometry(adjusted)
    assert radius >= route.diameter * 3 - 1e-6
    wire = write(name, Compound(list(_tube(h31.pre(path3), route.diameter / 2).solids())))
    print(
        f"{name}    nominal end gap {old.distance(j3plug):.3f} -> {wire.distance(j3plug):.3f}    "
        f"bend {radius:.3f}    route {w.length(path3):.3f}"
    )
    assert abs(old.distance(j3plug) - 6.0) < 1e-5 and wire.distance(j3plug) < 1e-5
guide = write(anchor, body)
cable = write(lead, tube)
pull = box(*w.W.J11, *w.W.VH3, 16.5 + 30.0)
print(
    f"J11 union    seated to fin {plug.distance(guide):.3f}    full lift to fin {pull.distance(guide):.3f}"
)
assert abs(plug.distance(guide) - math.hypot(3, 1.2)) < 1e-5
assert abs(pull.distance(guide) - 1.2) < 1e-5
assert abs(guide.distance(cable) - body.distance(tube)) < 1e-4
Path("catalog.json").write_text(json.dumps(cat))
