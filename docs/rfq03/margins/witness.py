"""Recompute clearances after moving two parts toward each other on board Y."""

import sys
from pathlib import Path

from OCP.BRepBuilderAPI import BRepBuilderAPI_Transform
from OCP.BRepExtrema import BRepExtrema_DistShapeShape
from OCP.gp import gp_Trsf, gp_Vec

sys.path.insert(0, sys.argv[1])
from read_step import get  # noqa: E402

assert Path(".scratch").is_file()


def move(obj, y):
    tr = gp_Trsf()
    tr.SetTranslation(gp_Vec(0, y, 0))
    return BRepBuilderAPI_Transform(obj, tr, False).Shape()


print("variant\tpart\tshift_each_mm\tgap_to_J3_mm")
for label, path in zip(("U96", "candidate"), sys.argv[2:], strict=True):
    model = dict(get(path))
    for ref, direction in (("D3", 1), ("C43", -1)):
        for magnitude in (0.0, 0.01, 0.05, 0.075, 0.08, 0.10):
            offset = direction * magnitude
            d = BRepExtrema_DistShapeShape(move(model[ref], offset), move(model["J3"], -offset))
            assert d.IsDone()
            print(f"{label}\t{ref}\t{magnitude:.3f}\t{d.Value():.6f}")
