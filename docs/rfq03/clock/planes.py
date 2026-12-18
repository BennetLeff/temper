"""Apply U104's projection and 3.3 V checks on the expanded set of RTD nets."""

import runpy
import sys
from pathlib import Path

import pcbnew as k

assert Path(".scratch").is_file() and k.GetBuildVersion() == "10.0.4"
tools = runpy.run_path("adapters/project.py")
edge = runpy.run_path("adapters/edge.py")
supply = runpy.run_path("adapters/supply.py")
analog = Path("analog.txt").read_text().splitlines()
baseline = {}
reference = {}
counts = [
    "board\tradius_um\tpolygons\twith_vias\tcenters\tpairs\tlost_centers\tadded_centers\tlost_pairs\tadded_pairs"
]
print(
    "board\tnet\tlayer\ttraces\tlands\tbare_regions\tbare_mm2\tplus125_regions\tplus125_mm2\tbare_with_205um_regions\tbare_with_205um_mm2"
)
for case in ("routes", "candidate", "extended"):
    board = k.LoadBoard(str(Path(case, "controller.kicad_pcb").resolve()))
    art = Path(case, "artwork")
    nets = {o.GetNetname() for o in board.GetTracks()}
    strokes = tools["source_tracks"](board, nets)
    assert (
        len(strokes) == (7064 if case == "extended" else 7089)
        and strokes == (art / "all-strokes.txt").read_text().splitlines()
    )
    regions = tools["fill_from_plot"](art / "all-rings.txt", board)
    plane = max(
        (regions.Subset(i, i + 1) for i in range(regions.OutlineCount())), key=lambda p: p.Area()
    )
    assert plane.Area() > 13000e12
    vias = [o for o in board.GetTracks() if isinstance(o, k.PCB_VIA)]
    stitches = [
        o.GetPosition()
        for o in vias
        if o.GetNetname() == "selv_gnd" and plane.Contains(o.GetPosition())
    ]
    d = [
        min((v.GetPosition() - p).EuclideanNorm() for p in stitches)
        for v in vias
        if v.GetNetname() in analog
    ]
    assert len(d) == 63 and max(d) <= 2500000
    print(case, len(d), max(d) / 1e6, file=sys.stderr)
    j3 = {p.GetNetname() for p in board.FindFootprintByReference("J3").Pads()}
    for net in analog:
        for layer in (k.F_Cu, k.In2_Cu):
            row = tools["project"](board, plane, net, layer)
            relaxed = edge["project"](board, plane, net, layer)
            measure = [float(row[3]), float(row[5]), float(relaxed[3])]
            if case == "extended":
                assert row[2] == 0 and relaxed[2] == 0
            if net in j3:
                assert row[2] == row[4] == relaxed[2] == 0
            if case == "routes":
                baseline[net, layer] = measure
            assert all(measure[i] <= baseline[net, layer][i] + 1e-6 for i in range(3)), (
                net,
                layer,
                measure,
                baseline[net, layer],
            )
            print(case, net, board.GetLayerName(layer), *row, *relaxed[2:4], sep="\t", flush=True)
    for radius, count, used, sites, pairs in supply["compare"](board):
        if case == "routes":
            reference[radius] = sites, pairs
        old, links = reference[radius]
        assert old <= sites and links <= pairs
        counts.append(
            "\t".join(
                map(
                    str,
                    (
                        case,
                        radius,
                        count,
                        used,
                        len(sites),
                        len(pairs),
                        len(old - sites),
                        len(sites - old),
                        len(links - pairs),
                        len(pairs - links),
                    ),
                )
            )
        )
Path("supply.tsv").write_text("\n".join(counts) + "\n")

assert tools["strip_dates"](Path("extended/artwork/controller.drl")) == tools["strip_dates"](
    Path("candidate/artwork/controller.drl")
)
