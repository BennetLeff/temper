"""Compare both exported reference planes, analog and clock geometry, and 3.3 V fill."""

import runpy
from pathlib import Path

import pcbnew as k

assert Path(".scratch").is_file() and k.GetBuildVersion() == "10.0.4"
inner = runpy.run_path("adapters/project.py")
outer = runpy.run_path("adapters/clock.py")
supply = runpy.run_path("adapters/supply.py")
analog = Path("analog.txt").read_text().splitlines()
assert len(set(analog)) == len(analog) == 22


def main_plane(reader, rings, board, minimum):
    fill = reader["fill_from_plot"](rings, board)
    plane = max((fill.Subset(i, i + 1) for i in range(fill.OutlineCount())), key=lambda p: p.Area())
    assert plane.Area() > minimum * 1e12
    return plane


def check_stitches(board, plane, nets):
    vias = [v for v in board.GetTracks() if isinstance(v, k.PCB_VIA)]
    points = [
        v.GetPosition()
        for v in vias
        if v.GetNetname() == "selv_gnd" and plane.Contains(v.GetPosition())
    ]
    distances = [
        min((v.GetPosition() - p).EuclideanNorm() for p in points)
        for v in vias
        if v.GetNetname() in nets
    ]
    return len(distances), f"{max(distances) / 1e6:.6f}"


columns = "strokes\tlands\tbare_regions\tbare_mm2\tplus125_regions\tplus125_mm2\tplus130_regions\tplus130_mm2"
clock = [f"board\t{columns}"]
projection = [f"board\tnet\tlayer\t{columns}"]
ground = ["board\tplane\tgroup\tvia_count\tmax_stitch_mm"]
counts = [
    "board\tradius_um\tpolygons\twith_vias\tcenters\tpairs\tlost_centers\tadded_centers\tlost_pairs\tadded_pairs"
]
baseline = {}


def record(table, *row):
    table.append("\t".join(map(str, row)))


clocks = [f"case\tnet\tlayer\tground\t{columns}"]
transitions = ["case\tnet\tx_nm\ty_nm\tstitch_x_nm\tstitch_y_nm\tdistance_mm"]
for case in ("revised", "refined", "complete"):
    b = k.LoadBoard(str(Path(case, "controller.kicad_pcb").resolve()))
    art = Path(case, "artwork")
    strokes = inner["source_tracks"](b, {o.GetNetname() for o in b.GetTracks()})
    assert len(strokes) == {"revised": 7020, "refined": 7027, "complete": 7022}[case]
    assert strokes == (art / "all-strokes.txt").read_text().splitlines()
    one = main_plane(inner, art / "all-rings.txt", b, 13000)
    four = main_plane(outer, art / "in4-rings.txt", b, 13900)
    n, dist = check_stitches(b, one, analog)
    assert n == 63 and float(dist) <= 2.5
    record(ground, case, "In1", "RTD", n, dist)
    record(ground, case, "In4", "UI_SCK", *check_stitches(b, four, ["UI_SCK"]))
    row = outer["project"](b, four, "UI_SCK", k.In3_Cu)
    print(case, row, flush=True)
    if case == "revised":
        assert row[:6] == (24, 0, 7, "0.080837269", 11, "0.470314748")
    else:
        assert row[:6] == (34, 0, 0, "0.000000000", 0, "0.000000000")
    record(clock, case, *row)
    shared = sorted(
        [
            (t.GetPosition().x, t.GetPosition().y)
            for t in b.GetTracks()
            if isinstance(t, k.PCB_VIA)
            and t.GetNetname() == "selv_gnd"
            and one.Contains(t.GetPosition())
            and four.Contains(t.GetPosition())
        ]
    )
    assert len(shared) == 412
    for net in ["UI_SCK", "J7_SCK", "RTD_SCK"]:
        points = sorted(
            (t.GetPosition().x, t.GetPosition().y)
            for t in b.GetTracks()
            if isinstance(t, k.PCB_VIA) and t.GetNetname() == net
        )
        for x, y in points:
            d, gx, gy = min(((x - u) ** 2 + (y - v) ** 2, u, v) for u, v in shared)
            record(transitions, case, net, x, y, gx, gy, f"{d**0.5 / 1e6:.6f}")
        for layer in (k.F_Cu, k.In2_Cu, k.In3_Cu, k.B_Cu):
            reader, plane, ref = (
                (inner, one, "In1") if layer in (k.F_Cu, k.In2_Cu) else (outer, four, "In4")
            )
            row = reader["project"](b, plane, net, layer)
            record(clocks, case, net, b.GetLayerName(layer), ref, *row)
            if net == "UI_SCK":
                assert len(points) == 6
                if case == "refined":
                    assert row[2] == {k.F_Cu: 4, k.In2_Cu: 3, k.In3_Cu: 0, k.B_Cu: 2}[layer]
                if case == "complete":
                    assert row[0] == {k.F_Cu: 12, k.In2_Cu: 12, k.In3_Cu: 34, k.B_Cu: 1}[layer]
                    assert all(float(cell) == 0 for cell in row[2:]), (layer, row)
    total = [0, 0]
    for net in analog:
        for layer in (k.F_Cu, k.In2_Cu):
            row = inner["project"](b, one, net, layer)
            assert len(row) == 8 and all(float(cell) == 0 for cell in row[2:]), (
                case,
                net,
                layer,
                row,
            )
            total[0] += row[0]
            total[1] += row[1]
            record(projection, case, net, b.GetLayerName(layer), *row)
    assert total == [719 if case == "revised" else 718, 76], total
    for radius, polygons, used, sites, links in supply["compare"](b):
        if radius == 0:
            assert len(links) == (7070 if case == "complete" else 7069)
        if case == "revised":
            baseline[radius] = sites, links
        old, pairs = baseline[radius]
        assert old <= sites and pairs <= links, (case, radius, old - sites, len(pairs - links))
        record(
            counts,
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
        baseline[radius] = sites, links
assert len(counts) == 43 and len(baseline) == 14
for name, rows in (
    ("clock", clock),
    ("clocks", clocks),
    ("transitions", transitions),
    ("projection", projection),
    ("ground", ground),
    ("supply", counts),
):
    Path(name + ".tsv").write_text("\n".join(rows) + "\n")
