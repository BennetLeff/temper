"""Read footprint origins and the local outline directly from the routed board."""

import runpy
from pathlib import Path

import pcbnew as k

assert k.GetBuildVersion() == "10.0.4"
path = Path("balanced/controller.kicad_pcb").resolve()
assert k.GetSettingsManager().LoadProject(str(path.with_suffix(".kicad_pro")), True)
board = k.LoadBoard(str(path))
api = runpy.run_path("adapters/items.py")
fixed, _ = api["fixed"](board)
for ref, (x, y), back, angle, _ in sorted(fixed.values()):
    if ref in ("C42", "C43", "C44", "C45", "D2", "D3", "D4", "D5", "J3"):
        assert back == (ref != "J3")
        print(ref, x, y, angle)
j3 = board.FindFootprintByReference("J3")
assert j3.FindPadByNumber("1").GetPosition() == j3.GetPosition()
assert any(
    d.GetLayer() == k.Edge_Cuts
    and d.GetShape() == k.SHAPE_T_SEGMENT
    and api["xy"](d.GetStart()) == (20000000, 20000000)
    and api["xy"](d.GetEnd()) == (226000000, 20000000)
    for d in board.GetDrawings()
)
