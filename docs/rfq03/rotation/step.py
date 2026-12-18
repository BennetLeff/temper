"""OpenCascade I/O for the Rust interval solver. STEP positive Y is KiCad negative Y."""

import math
import sys

from OCP.BRepBndLib import BRepBndLib
from OCP.BRepBuilderAPI import BRepBuilderAPI_Transform
from OCP.BRepExtrema import BRepExtrema_DistShapeShape
from OCP.Bnd import Bnd_Box
from OCP.gp import gp_Ax1, gp_Dir, gp_Pnt, gp_Trsf, gp_Vec

sys.path.insert(0, sys.argv[1])
from read_step import get  # noqa: E402

axes = {}
with open("anchors") as file:
    for line in file:
        ref, x, y, _ = line.split()
        axes[ref] = gp_Ax1(gp_Pnt(int(x) / 1e6, -int(y) / 1e6, 0), gp_Dir(0, 0, 1))
shapes = {}
for name, obj in get(sys.argv[2]):
    if name in axes:
        assert name not in shapes
        shapes[name] = obj
assert shapes.keys() == axes.keys()
for ref in axes:
    bounds = Bnd_Box()
    BRepBndLib.AddOptimal_s(shapes[ref], bounds, False, False)
    print(*bounds.Get(), flush=True)


def pose(ref, degrees, board_y):
    turn = gp_Trsf()
    turn.SetRotation(axes[ref], math.radians(float(degrees)))
    delta = gp_Vec(0, -float(board_y), 0)
    turn.SetTranslationPart(gp_Vec(turn.TranslationPart()).Added(delta))
    return BRepBuilderAPI_Transform(shapes[ref], turn, False).Shape()


for request in sys.stdin:
    a, b, alpha, beta, dy = request.split()
    d = BRepExtrema_DistShapeShape(pose(a, alpha, dy), pose(b, beta, -float(dy)))
    assert d.IsDone() and d.NbSolution() > 0
    print(d.Value(), *d.PointOnShape1(1).Coord(), *d.PointOnShape2(1).Coord(), flush=True)
