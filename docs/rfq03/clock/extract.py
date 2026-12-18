"""Read controller objects and router membership, preserving integer coordinates."""

import ast
import sys
from pathlib import Path

import pcbnew as k

assert Path(".scratch").is_file() and k.GetBuildVersion() == "10.0.4"
floorplan = ast.parse(Path(sys.argv[1], "layout/floorplan.py").read_text())
(analog,) = [
    ast.literal_eval(n.value)
    for n in floorplan.body
    if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", None) == "RTD_ANALOG_NETS"
]
assert len(set(analog)) == len(analog) == 22
Path("analog.txt").write_text("\n".join(analog) + "\n")
for name in ("reference", "routes", "candidate", "extended"):
    board = k.LoadBoard(str(Path(name, "controller.kicad_pcb").resolve()))
    rows = []
    for o in board.GetTracks():
        a, z = o.GetStart(), o.GetEnd()
        if isinstance(o, k.PCB_VIA):
            assert (o.TopLayer(), o.BottomLayer()) == (k.F_Cu, k.B_Cu)
            layer, diam, drill = "via", o.GetWidth(o.TopLayer()), o.GetDrillValue()
        else:
            assert o.GetClass() == "PCB_TRACK"
            layer, diam, drill = board.GetLayerName(o.GetLayer()), o.GetWidth(), 0
        rows.append((o.GetNetname(), layer, a.x, a.y, z.x, z.y, diam, drill, int(o.IsLocked())))
    Path(name, "geometry.tsv").write_text(
        "\n".join("\t".join(map(str, t)) for t in sorted(rows)) + "\n"
    )
