"""Index each residual by its board-coordinate box and nearby hole, largest first."""

import runpy
from pathlib import Path

import pcbnew as k

assert Path(".scratch").is_file() and k.GetBuildVersion() == "10.0.4"
tools = runpy.run_path("adapters/locations.py")
board = k.LoadBoard(str(Path("extended/controller.kicad_pcb").resolve()))
fill = tools["fill_from_plot"](Path("extended/artwork/all-rings.txt"), board)
plane = max((fill.Subset(i, i + 1) for i in range(fill.OutlineCount())), key=lambda p: p.Area())
holes = [o for o in board.GetTracks() if isinstance(o, k.PCB_VIA) and o.GetNetname() != "selv_gnd"]
holes.extend(p for p in board.GetPads() if p.IsOnLayer(k.In1_Cu) and p.GetNetname() != "selv_gnd")
observations = []
for line in Path("full.tsv").read_text().splitlines()[1:]:
    case, net, layer, _, _, _, _, count, area, *_ = line.split("\t")
    if case != "extended" or count == "0":
        continue
    gap = tools["project"](board, plane, net, board.GetLayerID(layer))
    assert int(count) == gap.OutlineCount() and abs(float(area) - gap.Area() / 1e12) < 1e-9
    for i in range(gap.OutlineCount()):
        rect = gap.COutline(i).BBox()
        q = rect.Centre()
        _, name, x, y = min(
            (
                (v.GetPosition() - q).EuclideanNorm(),
                v.GetNetname(),
                v.GetPosition().x,
                v.GetPosition().y,
            )
            for v in holes
        )
        coords = "\t".join(
            f"{value / 1e6:.6f}"
            for value in (rect.GetLeft(), rect.GetTop(), rect.GetRight(), rect.GetBottom())
        )
        observations.append(
            (
                gap.Subset(i, i + 1).Area(),
                f"{net}\t{layer}\t{coords}\t{name}\t{x / 1e6:.6f}\t{y / 1e6:.6f}",
            )
        )
assert len(observations) == 47
print(
    "area_mm2\tnet\tlayer\tleft_mm\ttop_mm\tright_mm\tbottom_mm\tnearest_hole_net\thole_x_mm\thole_y_mm"
)
for size, details in sorted(observations, reverse=True):
    print(f"{size / 1e12:.9f}\t{details}")
