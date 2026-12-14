"""Transport donor and trial B-rep results. Coordinates in fascia u,v,w."""

import math
import sys
from pathlib import Path

import build123d as b
from OCP.BRepExtrema import BRepExtrema_DistShapeShape

source = Path(sys.argv[1]) / "output/temper-manufacturing-r43/STEP/parts"
local = b.Rot(-35, 0, 0) * b.Pos(0, 0, -105 + 82 * math.tan(math.radians(35)))


def donor(name):
    return local * b.import_step(source / (name + ".step"))


def measure(name, a, other):
    d = BRepExtrema_DistShapeShape(a.wrapped, other.wrapped)
    assert d.IsDone()
    common = a & other if d.Value() < 1e-6 else None
    print(name, f"{d.Value():.6f}", f"{common.volume if common else 0.0:.6f}")


before = b.import_step("carrier.step")
blank = donor("controls_open_OLED_carrier")
mill = b.Pos(-35, 64, -11) * b.extrude(b.RectangleRounded(94, 48, 3), amount=6.5)
b.export_step(blank - mill, "carrier-e6b.step")
after = b.import_step("carrier-e6b.step")
print("carrier", int(after.is_valid), len(after.solids()), f"{after.volume:.6f}")
glass = b.Pos(0, -0.8, 1.5) * donor("controls_Newhaven_OLED_bezel_envelope")
for name, plate in [("a", before), ("b", after)]:
    measure(name + "_offset", plate, glass)
    measure(name + "_guard", plate, b.Pos(-35, 63.4, -6.7) * b.Box(91.0, 31.6, 3.6))
    measure(name + "_trim", plate, b.Pos(-35, 83.5, -7.3) * b.Box(53.0, 5.0, 2.4))
    for i, (u, v) in enumerate([(-76.6, 45), (6.6, 45), (-76.6, 83), (6.6, 83)]):
        measure(name + "_head" + str(i), plate, b.Pos(u, v, -7.3) * b.Cylinder(2.9, 2.4))

loom = donor("harness_SELV_J4_to_controller")
measure("J4_half", b.Pos(-76.6, 45, -13.4) * b.Box(20.2, 20.2, 2.2), loom)
measure("J4_one", b.Pos(-76.6, 45, -14.0) * b.import_step("corner.step"), b.Pos(0, 0, 1) * loom)

# E6c flanged foot. Mill across the underside, then measure the round-tripped STEP.
foot = b.import_step("corner.step")
channel = b.Pos(0, 0, -0.2) * b.Box(24, 10.2, 1.6)
b.export_step(foot - channel, "corner-e6c.step")
cut = b.import_step("corner-e6c.step")
print("foot", int(cut.is_valid), len(cut.solids()), f"{cut.volume:.6f}")
axis = b.Pos(-76.6, 45, -14.0)
for label, spin, approach in [("c_one", 0, 1.0), ("c_turn", 45, 1.0), ("c_over", 0, 1.6)]:
    measure(label, axis * b.Rot(0, 0, spin) * cut, b.Pos(0, 0, approach) * loom)

# Enclose all possible material over the full 0..1 mm approach.
# Bounds are checked independently in accept.rs. All lengths in mm.
for label, low, high, floor in [
    ("c_neg", -10.1, -4.16, -1.0),
    ("c_pos", 4.16, 10.1, -1.0),
    ("c_web", -10.1, 10.1, -0.5),
]:
    box = b.Pos(0, (low + high) / 2, (5.1 + floor) / 2) * b.Box(20.2, high - low, 5.1 - floor)
    measure(label, axis * box, loom)
