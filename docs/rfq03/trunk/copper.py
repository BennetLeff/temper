"""Export copper facing the R8 header row, in common world XY nanometres."""

import sys
from pathlib import Path

import pcbnew as k

assert k.GetBuildVersion() == "10.0.4" and Path(".scratch").exists()
mm = 1_000_000


def export(source, label, xoff, yoff):
    assert k.GetSettingsManager().LoadProject(str(source.with_suffix(".kicad_pro")), True)
    board = k.LoadBoard(str(source))
    layers = list(board.GetEnabledLayers().CuStack())

    def fills():
        return {
            (z.m_Uuid.AsString(), ly): k.SHAPE_POLY_SET(z.GetFilledPolysList(ly))
            for z in board.Zones()
            if not z.GetIsRuleArea()
            for ly in z.GetLayerSet().Seq()
            if ly in layers
        }

    before = fills()
    for z in board.Zones():
        if not z.GetIsRuleArea():
            z.UnFill()
    assert before and all(p.Area() == 0 for p in fills().values())
    filler = k.ZONE_FILLER(board)
    assert filler.Fill(board.Zones())
    after = fills()
    assert before.keys() == after.keys()
    for ident, poly in before.items():
        poly.BooleanXor(after[ident])
        assert poly.OutlineCount() == 0, ident
    assert board.BuildConnectivity()
    graph = board.GetConnectivity()
    graph.RecalculateRatsnest()
    assert graph.GetUnconnectedCount(False) == 0
    print(label, len(before), "filled zone layers regenerated, zero opens", file=sys.stderr)
    fps = list(board.GetFootprints())
    assert all(z.GetIsRuleArea() for f in fps for z in f.Zones())
    assert not any(g.IsOnLayer(ly) for g in board.GetDrawings() for ly in layers)
    for f in fps:
        assert not any(g.IsOnLayer(ly) for g in f.GraphicalItems() for ly in layers)
        assert not any(g.IsOnLayer(ly) and g.IsVisible() for g in f.GetFields() for ly in layers)

    def emit(poly, ly, name, net):
        for i in range(poly.OutlineCount()):
            chain = poly.COutline(i)
            pts = [chain.CPoint(j) for j in range(chain.PointCount())]
            assert len(pts) >= 3
            xy = [(p.x - xoff * mm, yoff * mm - p.y) for p in pts]
            # Retain full outlines intersecting the strip. Clip segments in Rust.
            if max(x for x, y in xy) < 0:
                continue
            if label == "R8" and max(y for x, y in xy) < 76 * mm:
                continue
            if label == "U61" and min(y for x, y in xy) > 120 * mm:
                continue
            print(
                label,
                board.GetLayerName(ly),
                name,
                net or "-",
                *(f"{x},{y}" for x, y in xy),
                sep="\t",
            )

    for a in (*board.GetPads(), *board.GetTracks()):
        bb = a.GetBoundingBox()
        if bb.GetEnd().x < (xoff - 1) * mm:
            continue
        if label == "R8" and bb.GetOrigin().y > (yoff - 75) * mm:
            continue
        if label == "U61" and bb.GetEnd().y < (yoff - 111) * mm:
            continue
        name = a.GetClass()
        if name == "PAD" and a.GetAttribute() == k.PAD_ATTRIB_NPTH:
            assert a.GetDrillSize() == a.GetSize()
            continue
        if name == "PAD":
            name = a.GetParentFootprint().GetReference() + "." + a.GetNumber()
        for ly in layers:
            if not a.IsOnLayer(ly):
                continue
            poly = k.SHAPE_POLY_SET()
            a.TransformShapeToPolygon(poly, ly, 0, 1000, k.ERROR_OUTSIDE)
            assert poly.OutlineCount() > 0, (name, ly)
            emit(poly, ly, name, a.GetNetname())
    for z in board.Zones():
        if z.GetIsRuleArea():
            continue
        assert z.IsFilled()
        for ly in z.GetLayerSet().Seq():
            if ly in layers:
                emit(z.GetFilledPolysList(ly), ly, "pour", z.GetNetname())


label = sys.argv[1]
stem, dx, dy = {"R8": ("controller", 58, 110), "U61": ("section", 141, 236)}[label]
export(Path(stem + ".kicad_pcb").resolve(), label, dx, dy)
