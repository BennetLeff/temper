"""Extract native via and pad records using KiCad and the existing plot readers."""
import runpy
import sys
from pathlib import Path
import pcbnew as k

assert k.GetBuildVersion() == "10.0.4" and Path(".scratch").is_file()
parent = Path(sys.argv[1])
board = k.LoadBoard(str(parent / "balanced/controller.kicad_pcb"))
planes = []
for code, stem in (("project","all"),("clock","in4")):
    api = runpy.run_path(str(parent / f"adapters/{code}.py"))
    fill = api["fill_from_plot"](parent / f"balanced/artwork/{stem}-rings.txt",board)
    main = max((fill.Subset(i,i+1) for i in range(fill.OutlineCount())),key=lambda p:p.Area())
    assert main.Area() > 13000e12
    planes.append(main)
for v in board.GetTracks():
    if isinstance(v,k.PCB_VIA):
        p = v.GetPosition()
        print("via", v.GetNetname(),p.x,p.y,int(all(q.Contains(p) for q in planes)))
for pad in board.GetPads():
    box=pad.GetBoundingBox()
    print("box",box.GetLeft(),box.GetTop(),box.GetRight(),box.GetBottom())
