"""Rigid sections and rear keepouts on the compiled review STEP, in millimetres."""
import itertools
import math
import sys
from collections import defaultdict

from OCP.BRep import BRep_Tool
from OCP.BRepAlgoAPI import BRepAlgoAPI_Section
from OCP.BRepBndLib import BRepBndLib
from OCP.Bnd import Bnd_Box
from OCP.gp import gp_Dir, gp_Pln, gp_Pnt
from OCP.TopAbs import TopAbs_VERTEX
from OCP.TopExp import TopExp_Explorer
from OCP.TopoDS import TopoDS

sys.path.insert(0, sys.argv[1])
from read_step import get  # noqa: E402

guard = 0.000001
parts = dict(get("trial.step"))


def limits(obj):
    bounds = Bnd_Box()
    BRepBndLib.AddOptimal_s(obj, bounds, False, False)
    return bounds.Get()


def section(obj, height):
    plane = gp_Pln(gp_Pnt(0, 0, height), gp_Dir(0, 0, 1))
    cut = BRepAlgoAPI_Section(obj, plane)
    assert cut.IsDone()
    seq = TopExp_Explorer(cut.Shape(), TopAbs_VERTEX)
    points = set()
    while seq.More():
        x, y, z = BRep_Tool.Pnt_s(TopoDS.Vertex_s(seq.Current())).Coord()
        assert abs(z - height) < guard
        points.add((round(x, 8), round(-y, 8)))
        seq.Next()
    return points


# Check that both sections lie in the exported board solid. The layer stack
# includes more than this solid. Do not infer total PCB thickness from it.
board, = [obj for key, obj in parts.items() if key.startswith("=>")]
assert all(abs(a - b) < guard for a, b in zip(limits(board), (20, -96, 0, 226, -20, 1.51)))
holes = defaultdict(list)
with open("holes") as f:
    for line in f:
        name, n, x, y, direction = line.split()
        assert int(n) == len(holes[name]) + 1
        holes[name].append((int(x) / 1e6, int(y) / 1e6, int(direction)))

bent = 0
with open("sections.tsv", "w") as out:
    print("post", "x", "y", "dy_at_z0.095", "dy_at_z0.900", "min_rigid_diameter", sep="\t", file=out)
    for ref, pads in holes.items():
        spans = [section(parts[ref], h) for h in (0.095, 0.900)]
        assert all(len(s) == len(pads) * 4 for s in spans)
        for i, (x, y, direction) in enumerate(pads, 1):
            shifts = []
            union = set()
            for span in spans:
                points = {(round(a - x, 7), round(b - y, 7)) for a, b in span if abs(a - x) < 0.5}
                dy = sum(b for _, b in points) / 4
                assert len(points) == 4
                assert {(a, round(b - dy, 7)) for a, b in points} == set(itertools.product([-.32, .32], repeat=2))
                shifts.append(dy)
                union.update(points)
            diameter = max(math.dist(a, b) for a, b in itertools.combinations(union, 2))
            end = i in (1, len(pads))
            assert abs(shifts[1]) < guard
            assert abs(shifts[0] + (0.3 * direction if end else 0)) < guard, (ref, i, shifts)
            assert diameter > 1 + guard if end else .90 + guard < diameter < .95 - guard
            bent += end
            print(f"{ref}.{i}", *(f"{v+0.:.6f}" for v in (x, y, *shifts, diameter)), sep="\t", file=out)
assert bent == 12
print("U595 verified 31 post sections. Twelve bent models exceed 1 mm when constrained as rigid inserts.")

# Allow the outer tails to range between straight and 0.300 toward the edge.
# The tail axis has its own total in-plane error budget in the board frame.
# Independent component motion and a small numerical guard are subtracted.
assert len(sys.argv) == 3 and sys.argv[2] in ("compiled", "shifted")
shifted = sys.argv[2] == "shifted"
allowance = .100 if shifted else .030
angle = math.radians(0.5)
half = .320 * (math.cos(angle) + math.sin(angle))
closest = math.inf
with open("anchors") as f, open("tails.tsv", "w") as out:
    print("smd", "post", "clearance_before_axis_error", f"after_{allowance:.3f}", sep="\t", file=out)
    for row in f:
        name, x, y, _ = row.split()
        if name == "J3":
            continue
        x, y = int(x) / 1e6, int(y) / 1e6
        xlo, ylo, _, xhi, yhi, _ = limits(parts[name])
        sx, sy = max(x - xlo, xhi - x), max(-y - ylo, yhi + y)
        a, b = sx + sy * angle, sy + sx * angle
        for i, (px, py, _) in enumerate(holes["J3"], 1):
            top = py - half - (0.300 if i in (1, 4) else 0)
            dx = max(0, abs(x - px) - a - half)
            dy = max(0, top - y - b, y - b - py - half)
            gap = math.hypot(dx, dy) - .100 - guard
            closest = min(closest, gap)
            print(name, i, f"{gap:.9f}", f"{gap-allowance:.9f}", sep="\t", file=out)
label = "U602" if shifted else "U597"
print(f"{label} minimum rear envelope {closest-allowance:.9f} mm with {allowance:.3f} mm additional post error.")
assert (1.110 < closest < 1.111) if shifted else (1.030 < closest < 1.032)

# A straight 0.640 square tail in a nominally aligned 1.000 bore can move
# 0.050 along Y without the corners leaving the circle. Test this case.
from OCP.BRepBuilderAPI import BRepBuilderAPI_Transform
from OCP.BRepExtrema import BRepExtrema_DistShapeShape
from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox
from OCP.gp import gp_Trsf, gp_Vec

corner = math.hypot(.320, .370)
assert .475 < corner < .500
for i, ref in [(0, "D2"), (3, "D4")]:
    x, y, _ = holes["J3"][i]
    post = BRepPrimAPI_MakeBox(gp_Pnt(x - .32, -y - .37, -1.805), .64, .64, 1.805).Shape()
    move = gp_Trsf()
    move.SetTranslation(gp_Vec(0, .1, 0))
    smd = BRepBuilderAPI_Transform(parts[ref], move, False).Shape()
    gap = BRepExtrema_DistShapeShape(post, smd)
    assert gap.IsDone() and gap.NbSolution() > 0
    expected = 1.071125 if shifted else .991125
    assert abs(gap.Value() - expected) < guard
    print(f"{ref} straight tail witness at +0.050 mm gives {gap.Value():.9f} mm.")
