#!/usr/bin/env python3
"""Write the envelope STEP files listed in layout/models3d/envelopes.json (written by models3d.py envelopes).

    uv run --offline --no-project --with cadquery-ocp python layout/models3d_step.py [MODELS_DIR]

Each is one box in footprint-local mm with KiCad's 3D-model frame: X = footprint x, Y = -footprint y, Z up from the
board's top face, so the footprint's (model ...) needs no offset or rotation.
"""
import json
import sys
from pathlib import Path

from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox
from OCP.gp import gp_Pnt
from OCP.IFSelect import IFSelect_RetDone
from OCP.Interface import Interface_Static
from OCP.STEPControl import STEPControl_AsIs, STEPControl_Writer

d = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent / "models3d"
for fpid, e in json.loads((d / "envelopes.json").read_text()).items():
    x0, y0, x1, y1 = e["box"]
    solid = BRepPrimAPI_MakeBox(gp_Pnt(x0, -y1, 0.0), gp_Pnt(x1, -y0, e["h"])).Shape()
    w = STEPControl_Writer()
    Interface_Static.SetCVal_s("write.step.unit", "MM")
    Interface_Static.SetCVal_s("write.step.product.name", e["step"][:-5])
    w.Transfer(solid, STEPControl_AsIs)
    assert w.Write(str(d / e["step"])) == IFSelect_RetDone, e["step"]
    print(e["step"], e["box"], e["h"])
