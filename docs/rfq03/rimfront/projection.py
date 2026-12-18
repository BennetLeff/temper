"""Check both plotted planes, then refill with two wider clearances in memory."""
import runpy
from pathlib import Path
import pcbnew as k

assert k.GetBuildVersion() == "10.0.4" and Path(".scratch").is_file()
one = runpy.run_path("adapters/project.py")
four = runpy.run_path("adapters/clock.py")
print("board\tlayer\ttracks\tpads\tgaps\tmm2\tgaps125\tmm2_125\tgaps130\tmm2_130")


def largest(fill):
    main = max((fill.Subset(i, i + 1) for i in range(fill.OutlineCount())), key=lambda p: p.Area())
    assert main.Area() > 13000e12
    return main


for case in ("../rimnext/balanced", "balanced"):
    b = k.LoadBoard(str(Path(case, "controller.kicad_pcb").resolve()))
    for api, name, layers in (
        (one, "all", [k.F_Cu, k.In2_Cu]),
        (four, "in4", [k.In3_Cu, k.B_Cu]),
    ):
        fill = api["fill_from_plot"](Path(case, "artwork", name + "-rings.txt"), b)
        main = largest(fill)
        if name == 'all':
            print(case, fill.OutlineCount(), f"{fill.Area()/1e12:.9f}", sep="\t", file=open(
                "plane-area.tsv", "w" if case.startswith('..') else "a"))
        for layer in layers:
            result = api["project"](b, main, "RIM_SENSE", layer)
            if case == "balanced":
                assert result[2:4] == (0, "0.000000000")
            print(case, b.GetLayerName(layer), *result, sep="\t")

path = Path("balanced/controller.kicad_pcb").resolve()
assert k.GetSettingsManager().LoadProject(str(path.with_suffix(".kicad_pro")), True)
with Path("sensitivity.tsv").open("w") as out:
    print("window3_nm", "layer", "tracks", "pads", "gaps", "mm2", "gaps125", "mm2_125", "gaps130", "mm2_130", sep="\t", file=out)
    for radius in [195000, 180000]:
        b = k.LoadBoard(str(path))
        regions = {z.GetZoneName():z for z in b.Zones() if z.GetZoneName().startswith("RIM_FRONT_")}
        assert len(regions) == 4
        for i in range(4):
            z = regions[f"RIM_FRONT_{i}"]
            assert z.GetLocalClearance() == (175000 if i == 3 else 195000)
            assert z.GetAssignedPriority() == 1 and z.GetLayer() == k.In1_Cu
        regions["RIM_FRONT_3"].SetLocalClearance(radius)
        for z in b.Zones():
            if not z.GetIsRuleArea():
                z.UnFill()
        assert k.ZONE_FILLER(b).Fill(b.Zones())
        saved = k.SHAPE_POLY_SET()
        for z in sorted(b.Zones(), key=lambda z:z.GetZoneName()):
            if z.IsOnLayer(k.In1_Cu) and not z.GetIsRuleArea():
                assert z.GetNetname() == "selv_gnd" and z.IsFilled()
                saved.BooleanAdd(z.GetFilledPolysList(k.In1_Cu))
        main = largest(saved)
        for layer in [k.F_Cu, k.In2_Cu]:
            result = one["project"](b, main, "RIM_SENSE", layer)
            assert result[2] == int(layer == k.In2_Cu)
            print(radius, b.GetLayerName(layer), *result, sep="\t", file=out)
