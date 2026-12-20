"""Export actual filled zones and external approximations of pads/tracks from a saved board."""

import sys
from pathlib import Path

import pcbnew as p

assert p.GetSettingsManager().LoadProject(str(Path("section.kicad_pro").absolute()), True)
b = p.LoadBoard(str(Path("section.kicad_pcb").absolute()))


def emit(name, net, layer, poly):
    for i in range(poly.OutlineCount()):
        a = poly.Outline(i)
        print(
            name,
            net or "-",
            layer,
            *[str(a.CPoint(k).x) + "," + str(a.CPoint(k).y) for k in range(a.PointCount())],
            sep="\t",
        )


for z in b.Zones():
    if not z.GetIsRuleArea():
        for layer in z.GetLayerSet().Seq():
            if p.IsCopperLayer(layer):
                emit("zone", z.GetNetname(), layer, z.GetFilledPolysList(layer))
for item in list(b.GetTracks()) + list(b.GetPads()):
    net = item.GetNetname()
    ident = (
        item.GetParentFootprint().GetReference() + "." + item.GetNumber()
        if isinstance(item, p.PAD)
        else "trace"
    )
    box = item.GetBoundingBox()
    if "--all-copper" not in sys.argv and (
        box.GetRight() < 100000000 or box.GetLeft() > 238000000 or box.GetTop() > 62500000
    ):
        continue
    for layer in [p.F_Cu, p.In1_Cu, p.In2_Cu, p.B_Cu]:
        if item.IsOnLayer(layer):
            poly = p.SHAPE_POLY_SET()
            item.TransformShapeToPolygon(poly, layer, 0, 1000, p.ERROR_OUTSIDE)
            emit(ident, net, layer, poly)
