"""Project the rim net onto both plotted ground fills with the U122 readers."""
import runpy
from pathlib import Path

import pcbnew as k

assert k.GetBuildVersion() == "10.0.4" and Path(".scratch").is_file()
one = runpy.run_path("adapters/project.py")
four = runpy.run_path("adapters/clock.py")
print("board\tlayer\ttracks\tpads\tgaps\tmm2\tgaps125\tmm2_125\tgaps130\tmm2_130")
pairs = []
for case in ("../rim/balanced", "balanced"):
    b = k.LoadBoard(str(Path(case, "controller.kicad_pcb").resolve()))
    for api, name, layers in (
        (one, "all", [k.F_Cu, k.In2_Cu]),
        (four, "in4", [k.In3_Cu, k.B_Cu]),
    ):
        fill = api["fill_from_plot"](Path(case, "artwork", name + "-rings.txt"), b)
        main = max((fill.Subset(i, i + 1) for i in range(fill.OutlineCount())), key=lambda p: p.Area())
        assert main.Area() > 13000e12
        if name == "in4":
            pairs.append((case,b,main))
        for layer in layers:
            result = api["project"](b, main, "RIM_SENSE", layer)
            print(case, b.GetLayerName(layer), *result, sep="\t")
    zones = [z for z in b.Zones() if z.IsOnLayer(k.B_Cu) and not z.GetIsRuleArea()]
    assert len(zones) == 1 and zones[0].GetNetname() == "selv_gnd" and zones[0].IsFilled()
    copper = zones[0].GetFilledPolysList(k.B_Cu)
    with Path("back.tsv").open("w" if case.startswith("..") else "a") as out:
        if case.startswith(".."):
            print("board\tnet\toutline_count\tfilled_mm2", file=out)
        print(case, zones[0].GetNetname(), copper.OutlineCount(), f"{copper.Area()/1e12:.6f}", sep="\t", file=out)
with Path("cross.tsv").open("w") as out:
    print("trace", "plane", "strokes", "pads", "gaps", "mm2", "gaps125", "mm2_125", "gaps130", "mm2_130", sep="\t", file=out)
    for trace, board, _ in pairs:
        for plane, _, region in pairs:
            result = four["project"](board, region, "RIM_SENSE", k.B_Cu)
            print(trace, plane, *result, sep="\t", file=out)
