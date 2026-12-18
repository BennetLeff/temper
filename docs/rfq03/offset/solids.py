"""STEP witnesses in the local board frame. KiCad positive Y is STEP negative Y."""

import itertools
import math
import sys
from pathlib import Path

from OCP.Bnd import Bnd_Box
from OCP.BRepBndLib import BRepBndLib
from OCP.BRepBuilderAPI import BRepBuilderAPI_Transform
from OCP.BRepExtrema import BRepExtrema_DistShapeShape
from OCP.gp import gp_Trsf, gp_Vec

sys.path.insert(0, sys.argv[1])
from read_step import get  # noqa: E402

assert Path(".scratch").is_file()
parts = ["C42", "C43", "C44", "C45", "D2", "D3", "D4", "D5"]


def translate(obj, x, y):
    tr = gp_Trsf()
    tr.SetTranslation(gp_Vec(x, -y, 0))
    return BRepBuilderAPI_Transform(obj, tr, False).Shape()


def box(obj):
    b = Bnd_Box()
    BRepBndLib.AddOptimal_s(obj, b, False, False)
    return b.Get()


def witness(a, b):
    d = BRepExtrema_DistShapeShape(a, b)
    assert d.IsDone() and d.NbSolution() >= 1
    return d


def gap(a, b):
    return witness(a, b).Value()


def measure(name):
    model = dict(get(name + ".step"))
    bounds = {r: box(obj) for r, obj in model.items()}
    for ref in parts:
        obj = model[ref]
        header = gap(obj, model["J3"])
        edge = -bounds[ref][4] - 20
        other, near = min((gap(obj, model[p]), p) for p in parts if p != ref)
        sign = 1 if ref.startswith("C") else -1
        tests = [
            gap(translate(obj, 0, sign * d), translate(model["J3"], 0, -sign * d))
            for d in (0.075, 0.080, 0.100)
        ]
        print(name, ref, near, *(f"{v:.9f}" for v in (header, edge, other, *tests)), sep="\t")
    return model, bounds


print("variant\tpart\tneighbor\theader_mm\tedge_mm\tneighbor_mm\ty075_mm\ty080_mm\ty100_mm")
base, old = measure("complete")
candidate, new = measure("balanced")
assert old.keys() == new.keys()
for ref in old:
    if ref == "BOARD":
        continue
    shift = (
        0.040 if ref == "J3" else 0.021 if ref in parts[:4] else 0.032 if ref in parts[4:] else 0
    )
    assert (
        max(
            abs(a - b - (shift if i in (1, 4) else 0))
            for i, (a, b) in enumerate(zip(old[ref], new[ref]))
        )
        < 1e-5
    ), ref

# For any placement inside one cell the same two surface points still exist.
# Their farthest separation is at a corner. The true minimum cannot exceed it.
cells = ["x_min\tx_max\ty_min\ty_max\twitness_upper_mm"]


def cover(x0, x1, y0, y1, depth=0):
    assert depth < 22
    x, y = (x0 + x1) / 2, (y0 + y1) / 2
    cap = translate(base["C43"], x - 208.225, y - 21.550)
    w = witness(cap, base["J3"])
    a = w.PointOnShape1(1).Coord()
    b = w.PointOnShape2(1).Coord()
    bound = max(
        math.dist((a[0] + u - x, a[1] - v + y, a[2]), b)
        for u, v in itertools.product((x0, x1), (y0, y1))
    )
    if bound + 0.000001 < 1.160:
        cells.append(f"{x0:.9f}\t{x1:.9f}\t{y0:.9f}\t{y1:.9f}\t{bound:.9f}")
    else:
        assert w.Value() < 1.160
        # Split along X. In this strip the tested gap increases toward the edge.
        cover(x0, x, y0, y1, depth + 1)
        cover(x, x1, y0, y1, depth + 1)


assert abs(-old["C43"][4] - 20 - 1.150) < 1e-6
cover(206.25, 214.25, 21.56, 22.50)
Path("cells.tsv").write_text("\n".join(cells) + "\n")
