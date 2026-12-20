"""OCP transport. The Rust caller selects parts, poses and tests."""
import sys
from pathlib import Path

import OCP
from OCP.Bnd import Bnd_Box
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
from OCP.BRepBndLib import BRepBndLib
from OCP.BRepExtrema import BRepExtrema_DistShapeShape
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
from OCP.IFSelect import IFSelect_RetDone
from OCP.STEPControl import STEPControl_Reader
from OCP.TopLoc import TopLoc_Location
from OCP.gp import gp_Trsf, gp_Vec

sys.path.insert(0, sys.argv[1])
from read_step import get

assert OCP.__version__ == "7.9.3.1" and __debug__
shapes = {}
for name in ("power", "ctrl"):
    for ref, shape in get(name + ".step"):
        key = name + "/" + ("PCB" if ref.startswith("=>") else ref)
        assert key not in shapes
        shapes[key] = shape
for item in sys.argv[2:]:
    reader = STEPControl_Reader()
    assert reader.ReadFile(item) == IFSelect_RetDone and reader.TransferRoots()
    shapes[Path(item).stem] = reader.OneShape()

for key, shape in sorted(shapes.items()):
    bb = Bnd_Box()
    BRepBndLib.AddOptimal_s(shape, bb, False, False)
    print(key, *(f"{x:.7f}" for x in bb.Get()))
print("ready", flush=True)


def moved(fields):
    key, *offset = fields
    tr = gp_Trsf()
    tr.SetTranslation(gp_Vec(*map(float, offset)))
    return shapes[key].Moved(TopLoc_Location(tr))


for line in sys.stdin:
    fields = line.split()
    a, b = moved(fields[:4]), moved(fields[4:])
    dist = BRepExtrema_DistShapeShape(a, b)
    assert dist.IsDone()
    props = GProp_GProps()
    if dist.Value() < 1e-6:
        common = BRepAlgoAPI_Common(a, b)
        assert common.IsDone()
        BRepGProp.VolumeProperties_s(common.Shape(), props, True)
    print(dist.Value(), props.Mass(), flush=True)
