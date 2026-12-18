"""Check exported trace geometry and project J3 copper onto the plotted In1 fill."""

from pathlib import Path

import pcbnew as k

assert Path(".scratch").is_file() and k.GetBuildVersion() == "10.0.4"
dates = (
    "%TF.CreationDate,",
    "G04 Created by KiCad (PCBNEW 10.0.4) date ",
    "; DRILL file KiCad 10.0.4 date ",
    "; #@! TF.CreationDate,",
)


def strip_dates(path):
    rows = path.read_bytes().splitlines(keepends=True)
    body = [s for s in rows if not s.decode().startswith(dates)]
    assert len(rows) == len(body) + 2
    return body


def source_tracks(b, nets):
    result = []
    for o in b.GetTracks():
        name = o.GetNetname()
        if name not in nets:
            continue
        a = o.GetStart()
        if isinstance(o, k.PCB_VIA):
            assert o.GetWidth(k.In1_Cu) == 600000
            result.append(f"via\t{name}\t{a.x}\t{a.y}")
        else:
            z = o.GetEnd()
            result.append(
                f"{b.GetLayerName(o.GetLayer())}\t{name}\t{o.GetWidth()}\t{a.x}\t{a.y}\t{z.x}\t{z.y}"
            )
    return sorted(result)


def fill_from_plot(path, b):
    plotted = k.SHAPE_POLY_SET()
    for raw in sorted(path.read_text().splitlines()):
        part = k.SHAPE_POLY_SET()
        part.NewOutline()
        for xy in raw.split()[:-1]:
            x, y = map(int, xy.split(","))
            part.Append(x, y)
        plotted.BooleanAdd(part)
    saved = k.SHAPE_POLY_SET()
    for z in sorted(b.Zones(), key=lambda z: z.GetZoneName()):
        if z.IsOnLayer(k.In1_Cu) and not z.GetIsRuleArea():
            assert z.GetNetname() == "selv_gnd" and z.IsFilled()
            saved.BooleanAdd(z.GetFilledPolysList(k.In1_Cu))
    diff = plotted.Subset(0, plotted.OutlineCount())
    diff.BooleanXor(saved)
    assert abs(diff.Area()) < 1e6, f"plane mismatch {diff.Area()} nm²"
    return plotted


def shape(obj, layer, offset, terminal=False):
    p = k.SHAPE_POLY_SET()
    obj.TransformShapeToPolygon(
        p, layer, offset, 10 if terminal else 1000, k.ERROR_INSIDE if terminal else k.ERROR_OUTSIDE
    )
    return p


def project(b, plane, net, layer):
    tracks = [o for o in b.GetTracks() if o.GetNetname() == net]
    vias = [o for o in tracks if isinstance(o, k.PCB_VIA)]
    lines = [o for o in tracks if not isinstance(o, k.PCB_VIA) and o.GetLayer() == layer]
    same = [p for p in b.GetPads() if p.GetNetname() == net]
    holes = [p for p in same if p.IsOnLayer(k.In1_Cu)]
    assert len(holes) == 1
    pads = [p for p in same if p.IsOnLayer(layer) and not p.IsOnLayer(k.In1_Cu)]
    # Fresh segment UUIDs can reorder Booleans. Keep integer rounding reproducible.
    lines.sort(key=lambda o: (o.GetStart().x, o.GetStart().y, o.GetEnd().x, o.GetEnd().y))
    vias.sort(key=lambda o: (o.GetPosition().x, o.GetPosition().y))
    pads.sort(key=lambda o: (o.GetPosition().x, o.GetPosition().y))
    measures = []
    for grow in (0, 125000):
        actual = k.SHAPE_POLY_SET()
        for o in lines + pads:
            actual.BooleanAdd(shape(o, layer, grow))
        for o in vias + holes:
            actual.BooleanSubtract(shape(o, k.In1_Cu, 200000, True))
        actual.BooleanSubtract(plane)
        measures.extend([actual.OutlineCount(), f"{actual.Area() / 1e12:.9f}"])
    return len(lines), len(pads), *measures


print(
    "variant\tlayer\tnet\tsegments\tlands\tbare_regions\tbare_gap_mm2\tplus125um_regions\tplus125um_gap_mm2"
)
for folder in ("reference", "minimal", "routes"):
    art = Path(folder, "artwork")
    for suffix in ("-In3_Cu.g3", "-In4_Cu.g4", "-B_Cu.gbl", ".drl"):
        file = "controller" + suffix
        assert strip_dates(art / file) == strip_dates(Path("reference", "artwork", file)), file
    board = k.LoadBoard(str(Path(folder, "controller.kicad_pcb").resolve()))
    nets = [p.GetNetname() for p in board.FindFootprintByReference("J3").Pads()]
    assert len(set(nets)) == 4
    assert source_tracks(board, nets) == (art / "strokes.txt").read_text().splitlines(), (
        "stroke mismatch"
    )
    fill = fill_from_plot(art / "rings.txt", board)
    plane = max((fill.Subset(i, i + 1) for i in range(fill.OutlineCount())), key=lambda p: p.Area())
    assert plane.Area() > 13000e12
    if folder == "reference":
        original = fill.Subset(0, fill.OutlineCount())
    else:
        delta = fill.Subset(0, fill.OutlineCount())
        delta.BooleanXor(original)
        for zone in sorted(board.Zones(), key=lambda z: z.GetZoneName()):
            if (
                zone.IsOnLayer(k.In1_Cu)
                and not zone.GetIsRuleArea()
                and zone.GetAssignedPriority() > 0
            ):
                delta.BooleanSubtract(zone.Outline())
        assert abs(delta.Area()) < 1e6, delta.Area()
    total = [0, 0, 0, 0]
    for net in nets:
        for layer in (k.F_Cu, k.In2_Cu):
            row = project(board, plane, net, layer)
            print(folder, board.GetLayerName(layer), net, *row, sep="\t")
            for j, col in enumerate([0, 1, 2, 4]):
                total[j] += row[col]
    assert total[:2] == [{"reference": 267, "minimal": 274, "routes": 274}[folder], 9]
    if folder == "reference":
        assert total[2] > 0
    else:
        assert total[2] == 0
    assert (total[3] == 0) == (folder == "routes")
