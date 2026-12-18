"""Static R43 harness-to-s57 screen. Keep even the intended near pairs visible."""

import hashlib
import json
import math
import sys
from pathlib import Path

from OCP.Bnd import Bnd_Box
from OCP.BRepBndLib import BRepBndLib
from OCP.BRepBuilderAPI import BRepBuilderAPI_Transform
from OCP.BRepExtrema import BRepExtrema_DistShapeShape
from OCP.gp import gp_Trsf, gp_Vec
from OCP.IFSelect import IFSelect_RetDone
from OCP.STEPControl import STEPControl_Reader
from OCP.TopAbs import TopAbs_SOLID
from OCP.TopExp import TopExp_Explorer


def read_solids(part):
    path = Path(part["file"])
    assert hashlib.sha256(path.read_bytes()).hexdigest() == part["sha256"]
    reader = STEPControl_Reader()
    assert reader.ReadFile(str(path)) == IFSelect_RetDone and reader.TransferRoots()
    it = TopExp_Explorer(reader.OneShape(), TopAbs_SOLID)
    solids = []
    while it.More():
        shape = it.Current()
        box = Bnd_Box()
        BRepBndLib.Add_s(shape, box)
        solids.append((shape, box.Get()))
        it.Next()
    assert solids
    return solids


def distance(body, cable):
    # A box gap bounds distance from below. Never use that bound as a measurement.
    solid, b = body
    best = math.inf
    for segment, c in cable:
        bound = math.hypot(*(max(0, b[k] - c[k + 3], c[k] - b[k + 3]) for k in range(3)))
        if bound > 5 or bound >= best:
            continue
        result = BRepExtrema_DistShapeShape(solid, segment)
        assert result.IsDone() and math.isfinite(result.Value())
        best = min(best, result.Value())
    return best


assert Path(".scratch").exists()
if not __debug__:
    raise RuntimeError("Checks require assertions")
inputs = Path(sys.argv[1])
snapshot = json.loads((inputs / "r43-catalog-bboxes.json").read_text())
names = sorted(p["name"] for p in snapshot["items"] if p["group"] == "harness")
catalog = {p["name"]: p for p in json.loads(Path("catalog.json").read_text())}
assert len(catalog) == 228 and len(set(names)) == len(names) == 25
board = read_solids(catalog["electronics_native21_components_ENVELOPE"])
slab = read_solids(catalog["electronics_native21_board"])
assert len(board) == 426 and len(slab) == 1
board.extend(slab)

# Register the three fallback boxes by footprint, and J6 by its STEP extents
# inside the unique J6 courtyard. No exemption based on cable name alone.
courts = json.loads((inputs / "native21-courtyards.json").read_text())
heights = json.loads((inputs / "native21-envelopes.json").read_text())
expected = {
    "harness_mains_L_EMI_to_J1": ("J1", 0),
    "harness_mains_N_EMI_to_J1": ("J1", 0),
    "harness_TCO_J3p1_to_sink_TCO": ("J3", 0),
    "harness_TCO_glass_TCO_to_J3p2": ("J3", 0),
    "harness_mains_J11_to_PS3_AC": ("J11", 0),
    "harness_PE_native21_J6_to_star": ("J6", 0.267),
}
owners = {}
for ref in ("J1", "J3", "J6", "J11"):
    x0, y0, x1, y1 = courts[ref]
    if ref == "J6":
        target = (5.5, 98.96, 27.613, 32.5, 104.04, 52.613)
        assert (
            x0 <= target[0] + 141 < target[3] + 141 <= x1
            and y0 <= 236 - target[4] < 236 - target[1] <= y1
        )
    else:
        target = (x0 - 141, 236 - y1, 27.6, x1 - 141, 236 - y0, 27.6 + heights[ref])
    (index,) = [i for i, (_, box) in enumerate(board) if math.dist(box, target) < 0.002]
    owners[index] = ref
assert len(owners) == 4
found = {}
nearest = (math.inf, "", "")
for name in names:
    cable = read_solids(catalog[name])
    for i, body in enumerate(board):
        d = distance(body, cable)
        if d < 1:
            print(
                f"Review {name}  {owners.get(i, 'unassigned')}  {d:.4f} mm  {tuple(round(x, 3) for x in body[1])}"
            )
            assert i in owners and name not in found, "additional pair below 1 mm"
            found[name] = (owners[i], round(d, 3))
        elif d < nearest[0]:
            nearest = (d, name, "board slab" if i == len(board) - 1 else str(body[1]))
assert nearest[0] <= 5
assert found == expected, (found, expected)
print(
    f"Screened {len(names)} harness routes x {len(board)} board bodies. Six endpoint pairs below 1 mm."
)
print(f"Nearest remaining pair  {nearest[1]}  {nearest[2]}  {nearest[0]:.4f} mm")

# Synthetic positive control. Force contact at the location of the old C152 miss.
cap_box = (20.0, 115.55, 28.113, 46.5, 130.05, 57.113)
(cap,) = [b for b in board if math.dist(b[1], cap_box) < 0.002]
lead = read_solids(catalog["harness_mains_J11_to_PS3_AC"])
nominal = distance(cap, lead)
assert abs(nominal - 4.987) < 0.002
shift = gp_Trsf()
shift.SetTranslation(gp_Vec(0, 0, 5))
raised = BRepBuilderAPI_Transform(cap[0], shift, True).Shape()
box = Bnd_Box()
BRepBndLib.Add_s(raised, box)
assert distance((raised, box.Get()), lead) < 0.001
print("Detected synthetic C152 contact after raising its solid by 5 mm.")
