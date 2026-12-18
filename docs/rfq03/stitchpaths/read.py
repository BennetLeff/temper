"""Bridge from the current KiCad plot reader to unfractured ring coordinates."""
from pathlib import Path
import runpy
import sys
import pcbnew as k

assert k.GetBuildVersion() == "10.0.4" and Path(".scratch").is_file()
for name, directory in zip(("before", "after"), sys.argv[1:]):
    src = Path(directory)
    board = k.LoadBoard(str(src / "balanced/controller.kicad_pcb"))
    for layer, reader, stem in (("In1", "project", "all"), ("In4", "clock", "in4")):
        api = runpy.run_path(str(src / f"adapters/{reader}.py"))
        plot = api["fill_from_plot"](src / f"balanced/artwork/{stem}-rings.txt", board)
        main = max((plot.Subset(i, i + 1) for i in range(plot.OutlineCount())), key=lambda p:p.Area())
        assert main.Area() > 13000e12 and main.HoleCount(0) >= 700
        with open(f"{name}.{layer}", "w") as raw:
            for i in range(-1, main.HoleCount(0)):
                poly = main.Outline(0) if i < 0 else main.Hole(0, i)
                points = (poly.CPoint(j) for j in range(poly.PointCount()))
                print(" ".join(f"{p.x},{p.y}" for p in points), file=raw)
