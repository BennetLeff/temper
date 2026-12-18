"""Measure plotted ground coverage, including the fixed-via control and wider bands."""

import runpy
import sys
from pathlib import Path

import pcbnew as k

assert Path(".scratch").is_file() and k.GetBuildVersion() == "10.0.4"
tools = runpy.run_path("adapters/project.py")
stress = runpy.run_path("adapters/bands.py")
supply = runpy.run_path("adapters/supply.py")
analog = Path("analog.txt").read_text().splitlines()
assert len(set(analog)) == len(analog) == 22
baseline = {}
clock = runpy.run_path("adapters/clock.py")
clock_rows = ["board\tsegments\tbare_regions\tbare_mm2\tplus125_regions\tplus125_mm2"]


def clock_return(b, case):
    fill = k.SHAPE_POLY_SET()
    for z in sorted(b.Zones(), key=lambda z: z.GetZoneName()):
        if z.IsOnLayer(k.In4_Cu) and not z.GetIsRuleArea():
            assert z.GetNetname() == "selv_gnd" and z.IsFilled()
            fill.BooleanAdd(z.GetFilledPolysList(k.In4_Cu))
    plane = max((fill.Subset(i, i + 1) for i in range(fill.OutlineCount())), key=lambda p: p.Area())
    assert plane.Area() > 13900e12
    segments, pads, n, area, m, band = clock["project"](b, plane, "UI_SCK", k.In3_Cu)
    assert pads == 0
    clock_rows.append("\t".join(map(str, (case, segments, n, area, m, band))))
    return float(area), float(band)


counts = [
    "board\tradius_um\tpolygons\twith_vias\tcenters\tpairs\tlost_centers\tadded_centers\tlost_pairs\tadded_pairs"
]
bands = ["band_um\tnet\tlayer\tregions\tarea_mm2"]
print("board\tnet\tlayer\ttraces\tlands\tbare_regions\tbare_mm2\tplus125_regions\tplus125_mm2")


def artwork(case, board):
    art = Path(case, "artwork")
    nets = {o.GetNetname() for o in board.GetTracks()}
    strokes = tools["source_tracks"](board, nets)
    assert len(strokes) == (7064 if case == "extended" else 7020)
    assert strokes == (art / "all-strokes.txt").read_text().splitlines()
    if case == "fixed":
        for suffix in ("-In1_Cu.g1", "-In4_Cu.g4", "-B_Cu.gbl", ".drl"):
            name = "controller" + suffix
            assert tools["strip_dates"](art / name) == tools["strip_dates"](
                Path("extended/artwork", name)
            )
    if case == "revised":
        before = tools["strip_dates"](Path("fixed/artwork/controller.drl"))
        assert before.count(b"X103.0Y-38.1\n") == 1
        before[before.index(b"X103.0Y-38.1\n")] = b"X103.0Y-38.135\n"
        assert before.count(b"X107.8Y-40.9\n") == 1
        before[before.index(b"X107.8Y-40.9\n")] = b"X107.8Y-40.915\n"
        assert tools["strip_dates"](art / "controller.drl") == before
    return tools["fill_from_plot"](art / "all-rings.txt", board)


def check_ground(board, regions, original):
    # Limit the changed plotted fill to two 2 mm squares around the relocated drills.
    delta = regions.Subset(0, regions.OutlineCount())
    delta.BooleanXor(original)
    total = delta.Area() / 1e12
    for x, y in ((103000000, 38100000), (107800000, 40900000)):
        window = k.SHAPE_POLY_SET()
        window.NewOutline()
        for dx, dy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            window.Append(x + dx * 1000000, y + dy * 1000000)
        delta.BooleanSubtract(window)
    assert abs(delta.Area()) < 1e6
    plane = max(
        (regions.Subset(i, i + 1) for i in range(regions.OutlineCount())), key=lambda p: p.Area()
    )
    assert plane.Area() > 13000e12
    vias = [o for o in board.GetTracks() if isinstance(o, k.PCB_VIA)]
    stitches = [
        v.GetPosition()
        for v in vias
        if v.GetNetname() == "selv_gnd" and plane.Contains(v.GetPosition())
    ]
    nearest = [
        min((v.GetPosition() - p).EuclideanNorm() for p in stitches)
        for v in vias
        if v.GetNetname() in analog
    ]
    assert len(nearest) == 63 and max(nearest) <= 2500000
    print(
        f"Ground delta {total:.9f} mm², outside {delta.Area():.1f} nm², furthest stitch {max(nearest) / 1e6:.6f} mm",
        file=sys.stderr,
    )
    return plane


for case in ("extended", "fixed", "revised"):
    b = k.LoadBoard(str(Path(case, "controller.kicad_pcb").resolve()))
    regions = artwork(case, b)
    a, c = clock_return(b, case)
    if case == "extended":
        ref_a, ref_c = a, c
    else:
        assert a < ref_a and c < ref_c
    if case == "extended":
        original = regions
    plane = check_ground(b, regions, original)
    residuals = []
    for net in analog:
        for layer in (k.F_Cu, k.In2_Cu):
            label = b.GetLayerName(layer)
            measure = stress if case == "revised" else tools
            row = measure["project"](b, plane, net, layer)
            assert row[2] == 0 and float(row[3]) == 0
            if row[4]:
                residuals.append((net, label, row[4], row[5]))
            print(case, net, label, *row[:6], sep="\t", flush=True)
            if case == "revised":
                assert row[4] == 0 and float(row[5]) == 0
                assert len(row) == 20 and row[6] == 0 and float(row[7]) == 0
                for i, um in enumerate((130, 131, 132, 133, 134, 135, 150)):
                    n, area = row[6 + 2 * i : 8 + 2 * i]
                    if n:
                        bands.append(f"{um}\t{net}\t{label}\t{n}\t{area}")
    if case == "extended":
        assert sum(r[2] for r in residuals) == 47
    if case == "fixed":
        assert residuals == [("rtd2_sense_n", "F.Cu", 1, "0.000008935")]
        # The isolated land alone must reproduce the missed region.
        pad = b.FindFootprintByReference("C117").FindPadByNumber("2")
        assert pad.GetNetname() == "rtd2_sense_n"
        gap = tools["shape"](pad, k.F_Cu, 125000)
        gap.BooleanSubtract(plane)
        assert gap.OutlineCount() == 1 and f"{gap.Area() / 1e12:.9f}" == "0.000008935"
    for radius, polygons, used, sites, links in supply["compare"](b):
        if case == "extended":
            baseline[radius] = sites, links
        old, pairs = baseline[radius]
        assert old <= sites and pairs <= links, (case, radius, old - sites, len(pairs - links))
        data = (
            case,
            radius,
            polygons,
            used,
            len(sites),
            len(links),
            len(old - sites),
            len(sites - old),
            len(pairs - links),
            len(links - pairs),
        )
        counts.append("\t".join(map(str, data)))
assert len(counts) == 43
Path("bands.tsv").write_text("\n".join(bands) + "\n")
Path("supply.tsv").write_text("\n".join(counts) + "\n")

Path("clock.tsv").write_text("\n".join(clock_rows) + "\n")
