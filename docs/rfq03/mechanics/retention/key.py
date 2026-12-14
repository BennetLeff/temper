"""E6d geometry adapter, in mm about the lower left OLED axis. Rust evaluates measurements."""

import math
import sys
from pathlib import Path

import build123d as b
from OCP.BRepExtrema import BRepExtrema_DistShapeShape


def gauge(tag, part, other):
    d = BRepExtrema_DistShapeShape(part.wrapped, other.wrapped)
    if not d.IsDone():
        raise RuntimeError(tag)
    common = part & other if d.Value() < 1e-6 else None
    print(tag, f"{d.Value():.6f}", f"{common.volume if common else 0.0:.6f}")


wide = len(sys.argv) == 3 and sys.argv[2] == "e6e"
if len(sys.argv) != 2 and not wide:
    raise SystemExit("expected root [e6e]")


def stadium(diameter):
    return b.SlotOverall(diameter + (1.6 if wide else 1.7), diameter, rotation=90)


base = b.import_step("corner-e6c.step")
stud = b.import_step("stud.step")
eye = b.Pos(0, 38, 0.6) * b.extrude(stadium(7.8 if wide else 7.6), amount=1)
rib = b.Pos(0, 22, 1.1) * b.Box(4, 30, 1)
bore = b.Pos(0, 38, -1) * b.extrude(stadium(4.75 if wide else 4.55), amount=4)
name = "corner-e6e.step" if wide else "corner-e6d.step"
b.export_step((base + rib + eye) - bore, name)
key = b.import_step(name)
if wide:
    # Read the actual deliverable and use it for every clearance below.
    stored = b.import_step(Path(__file__).with_name("corner-e6e.step"))
    for delta in (stored - key, key - stored):
        print("delta", f"{delta.volume if delta else 0.0:.9f}")
    key = stored
print("solid", int(key.is_valid), len(key.solids()), f"{key.volume:.6f}")
for face in sorted(key.faces(), key=lambda f: f.area):
    bounds = face.bounding_box()
    print("face", face.geom_type.name, *(f"{v:.6f}" for v in [*bounds.min, *bounds.max, face.area]))

if wide:
    # Simultaneous assembly limits in the post frame. The trial uses
    # concentric slots and straight circular posts through the eye.
    minimum = b.Pos(0, 38, 0.6) * b.extrude(b.SlotOverall(6.20, 4.70, rotation=90), amount=1)
    end = eye - minimum
    for tag, y in [("pitch_min", -0.75), ("pitch_max", 0.75)]:
        gauge(tag, end, b.Pos(0.05, 38 + y, 1.1) * b.Cylinder(2.15, 2.2))
    gauge("skew", end, b.Pos(0.21, 38.75, 1.1) * b.Cylinder(2.15, 2.2))

# Check unchanged E6c flange, free nominal post and longitudinal travel.
missing = base - key
print("lost", f"{missing.volume if missing else 0.0:.6f}")
gauge("center", key, b.Pos(0, 38) * stud)
gauge("turn_free", b.Rot(0, 0, 0.4 if wide else 0.2) * key, b.Pos(0, 38) * stud)
gauge("turn_hit", b.Rot(0, 0, 0.5 if wide else 0.3) * key, b.Pos(0, 38) * stud)
gauge("near", key, b.Pos(0, 37.35) * stud)
gauge("far", key, b.Pos(0, 38.65) * stud)
gauge("bind", key, b.Pos(0.4, 38) * stud)
gauge("end", key, b.Pos(0, 39.25) * stud)
gauge("rail", key, b.Pos(0, 23, 0) * b.Box(18, 26, 0.4))

src = (
    Path(sys.argv[1])
    / "output/temper-manufacturing-r43/STEP/parts/harness_SELV_J4_to_controller.step"
)
loom = (
    b.Pos(76.6, -45, 14) * b.Rot(-35, 0, 0) * b.Pos(0, 0, -105 + 82 * math.tan(math.radians(35)))
) * b.import_step(src)
gauge("nominal", key, b.Pos(0, 0, 1) * loom)
gauge("spin", b.Rot(0, 0, 45) * key, b.Pos(0, 0, 1) * loom)
gauge("over", key, b.Pos(0, 0, 1.6) * loom)

# Relative to the fixed loom, sweep every enclosing box downward by 1 mm.
for name, half, v0, v1, z0 in [
    ("south", 10.1, -10.1, -4.08, -1),
    ("north", 10.1, 4.08, 10.1, -1),
    ("web", 10.1, -10.1, 10.1, -0.5),
    ("spine", 6.5, -6.5, 44.5, -0.5),
    ("post", 2.65, 35.35, 40.65, -1),
]:
    guard = b.Pos(0, (v0 + v1) / 2, (5.1 + z0) / 2) * b.Box(2 * half, v1 - v0, 5.1 - z0)
    gauge(name, guard, loom)
