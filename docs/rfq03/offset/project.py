"""Compare the J3 control and trial using the same U122 projection functions."""

import runpy
from pathlib import Path

import pcbnew as k

assert Path(".scratch").is_file() and k.GetBuildVersion() == "10.0.4"
inner = runpy.run_path("adapters/project.py")
outer = runpy.run_path("adapters/clock.py")
supply = runpy.run_path("adapters/supply.py")
analog = Path("analog.txt").read_text().splitlines()
assert len(analog) == 22
rows = ["variant\tnet\tlayer\tstrokes\tpads\tgaps\tmm2\tgaps125\tmm2_125\tgaps130\tmm2_130"]
reference = {}


def plane(b, layer):
    if case == "balanced":
        adapter, name = (inner, "all") if layer == k.In1_Cu else (outer, "in4")
        fill = adapter["fill_from_plot"](Path(case, "artwork", name + "-rings.txt"), b)
    else:
        fill = k.SHAPE_POLY_SET()
        for z in sorted(b.Zones(), key=lambda z: z.GetZoneName()):
            if z.IsOnLayer(layer) and not z.GetIsRuleArea():
                assert z.GetNetname() == "selv_gnd" and z.IsFilled()
                fill.BooleanAdd(z.GetFilledPolysList(layer))
    main = max((fill.Subset(i, i + 1) for i in range(fill.OutlineCount())), key=lambda p: p.Area())
    assert main.Area() > 13000e12
    return main


for case in ("complete", "control", "balanced"):
    b = k.LoadBoard(str(Path(case, "controller.kicad_pcb").resolve()))
    if case == "balanced":
        strokes = inner["source_tracks"](b, {t.GetNetname() for t in b.GetTracks()})
        assert (
            len(strokes) == 7022
            and strokes == Path(case, "artwork", "all-strokes.txt").read_text().splitlines()
        )
    one, four = plane(b, k.In1_Cu), plane(b, k.In4_Cu)
    misses = []
    for net in analog + ["UI_SCK", "RTD_SCK", "J7_SCK"]:
        for layer in (k.F_Cu, k.In2_Cu, k.In3_Cu, k.B_Cu):
            if layer in (k.F_Cu, k.In2_Cu):
                item = inner["project"](b, one, net, layer)
            elif net in analog:
                continue
            else:
                item = outer["project"](b, four, net, layer)
            rows.append("\t".join(map(str, (case, net, b.GetLayerName(layer), *item))))
            if net in analog or net == "UI_SCK":
                assert item[2] == 0 and float(item[3]) == 0
                if any(float(v) != 0 for v in item[4:]):
                    misses.append((net, b.GetLayerName(layer)))
    assert misses == ([("rtd_sense_n_ext", "In2.Cu")] if case == "control" else []), misses
    if case == "control":
        continue
    for radius, _, _, sites, pairs in supply["compare"](b):
        if case == "complete":
            reference[radius] = (sites, pairs)
        assert (sites, pairs) == reference[radius], radius
assert len(reference) == 14 and len(reference[0][1]) == 7070
Path("post/planes.tsv").write_text("\n".join(rows) + "\n")
