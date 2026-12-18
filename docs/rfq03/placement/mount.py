"""Re-register the exported controller and compare it to the U61 donor in scratch."""

import json
import math
import sys
from pathlib import Path

from OCP.BRepAlgoAPI import BRepAlgoAPI_Common, BRepAlgoAPI_Cut, BRepAlgoAPI_Fuse
from OCP.BRepBuilderAPI import BRepBuilderAPI_Transform
from OCP.BRepCheck import BRepCheck_Analyzer
from OCP.BRepGProp import BRepGProp
from OCP.BRepPrimAPI import BRepPrimAPI_MakeCylinder
from OCP.gp import gp_Ax2, gp_Dir, gp_Pnt, gp_Trsf, gp_Vec
from OCP.GProp import GProp_GProps

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / "harness"))
import scene as s  # noqa: E402

dy = 2.5
slab = "electronics_native21_board"
floor = "enclosure_bottom_chassis_with_locator_tangs"
supports = {k for k in s.env if k.startswith("electronics_controller_snap_support_")}
assert len(supports) == 6


def translate(sh, x, y, z):
    tr = gp_Trsf()
    tr.SetTranslation(gp_Vec(x, y, z))
    return BRepBuilderAPI_Transform(sh, tr, False).Shape()


def volume(sh):
    props = GProp_GProps()
    BRepGProp.VolumeProperties_s(sh, props)
    return props.Mass()


def common(a, b):
    return volume(BRepAlgoAPI_Common(a, b).Shape())


def cyl(x, y, r, z, h):
    return BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(x, y, z), gp_Dir(0, 0, 1)), r, h).Shape()


trial = s.g["named"]("moved.step", (20, -96, 0, 226, -20, 1.51))
assert trial.keys() == s.r8.keys()
moves = json.loads((here / "drills.json").read_text())["moves"]
new = {}
for ref, sh in trial.items():
    dx, down = moves.get(ref, (0, 0))
    old = s.r8[ref]
    b = s.bounds(translate(old, dx, -down, 0))
    assert math.dist(s.bounds(s.g["shifted"](sh)), b) < 1e-5, ref
    new[ref] = translate(s.g["shifted"](sh), 0, -dy, 0)

boxes = {ref: s.bounds(sh) for ref, sh in new.items()}
results = []


def row(name, case, value, other):
    assert math.isfinite(value)
    results.append(f"{name}\t{case}\t{value:.6f}\t{other}")


# Local sweep. Use the original 30 mm stroke and a 0.5 mm expansion on each side.
for ref, width in (("J3", 12.3), ("J12", 9.8), ("J9", 12.3), ("J10", 9.8), ("J15", 14.8)):
    bb = s.bounds(new[ref])
    for name, e in (("seat", None), ("lift", 0), ("expanded", 0.5)):
        body = (
            new[ref]
            if e is None
            else s.box(
                (bb[0] + bb[3]) / 2,
                (bb[1] + bb[4]) / 2,
                24.51 + 9.8 - 7.75 - e,
                width + 2 * e,
                5.7 + 2 * e,
                37.75 + 2 * e,
            )
        )
        bodybb = s.bounds(body)
        gap, component = min(
            (round(s.distance(body, obj), 6), n)
            for n, obj in new.items()
            if n not in {"BOARD", ref} and s.gap(bodybb, boxes[n]) <= 4
        )
        row(ref, name, gap, component)
        if ref == "J3" and name == "seat":
            for n in ("C43", "C44"):
                row(ref, "to_" + n, s.distance(body, new[n]), n)
        assert gap >= 1, (ref, name, gap, component)
for ref in ("J3", "J9", "J10", "J12", "J14", "J15", "J13", "BOARD"):
    row(ref, "shifted", s.g["to_part"](new[ref], slab), slab)
print("Checked header bodies and plug travel", flush=True)

# The R32 shell trims the R30 floor from underneath. Check the actual
# STEP before using it. This is a replacement blank, never an extra set
# of overlapping holes in the original sheet.
(plate,) = s.g["parts"](floor)
plate = plate[0]
assert "0.080 in" in s.catalog[floor]["material"]
z0, land, top = 11 - 0.080 * 25.4, 9.5, 11
thickness, depth = top - z0, land - z0
blank = plate
centers = {}
for name in sorted(supports):
    b = s.env[name]
    x, y = (b[0] + b[3]) / 2, (b[1] + b[4]) / 2
    centers[name] = x, y - dy
    for radius, z, h in [(5, z0, depth), (2, land, top - land)]:
        fill = cyl(x, y, radius, z, h)
        assert abs(common(plate, fill)) < 1e-6
        blank = BRepAlgoAPI_Fuse(blank, fill).Shape()
assert BRepCheck_Analyzer(blank).IsValid()
replacement = blank
for name, (x, y) in centers.items():
    gauge = cyl(x, y, 7, z0, thickness)
    error = common(gauge, blank) - math.pi * 49 * thickness
    row(name, "stock_mm3", 0 if abs(error) < 1e-7 else error, "new_spotface_plus_2mm")
    assert abs(error) < 1e-6, (name, error)
    for radius, z, h in [(5, z0 - 1, depth + 1), (2, z0 - 1, thickness + 2)]:
        replacement = BRepAlgoAPI_Cut(replacement, cyl(x, y, radius, z, h)).Shape()
assert BRepCheck_Analyzer(replacement).IsValid()
assert len(list(s.g["solids"](replacement))) == 1
assert abs(volume(replacement) - volume(plate)) < 1e-5
for name in centers:
    (support,) = s.g["parts"](name)
    moved = translate(support[0], 0, -dy, 0)
    assert abs(s.bounds(moved)[2] - 8.3) < 1e-6
    row(name, "old_interference_mm3", common(moved, plate), floor)
    row(name, "pcb_interference_mm3", common(moved, new["BOARD"]), "R8.BOARD")
    row(name, "new_interference_mm3", common(moved, replacement), "relocated_hole")
    row(name, "lip_gap", s.distance(moved, s.box(0, 9.016, 11, 330, 2.032, 9)), "front_lip")
print("Verified six relocated supports and replacement chassis", flush=True)
env = {n: b for n, b in s.env.items() if n not in supports and not n.startswith("R8.")}
assert len(env) == 206
a, b, c, x, y, z = [min(v[i] for v in boxes.values()) for i in range(3)] + [
    max(v[i] for v in boxes.values()) for i in range(3, 6)
]
body = s.box((a + x) / 2, (b + y) / 2, c, x - a, y - b, z - c)
near = []
for n, bb in sorted(env.items()):
    if s.gap(s.bounds(body), bb) > 1.002 or s.g["to_part"](body, n, 1.002) > 1.002:
        continue
    for ref, sh in sorted(new.items()):
        if s.gap(boxes[ref], bb) > 1.002:
            continue
        v = s.g["to_part"](sh, n, 1.002)
        if v < 1:
            near.append((ref, n))
            row(ref, "under_1", v, n)
print("Other nearby objects", near, flush=True)
Path("fit.tsv").write_text("\n".join(results) + "\n")
