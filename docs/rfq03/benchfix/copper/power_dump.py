"""Dump the copper of the two choke output nets to JSON for power.py. argv: board out (KiCad python)."""

import json
import sys

import pcbnew as p

board = p.LoadBoard(sys.argv[1])
NETS = ["l_filt", "n_filt", "l_f", "ac_n_in"]
LAYERS = [p.F_Cu, p.In1_Cu, p.In2_Cu, p.B_Cu]
mm = p.ToMM
out = {n: {"poly": [[], [], [], []], "via": [], "pad": {}} for n in NETS}


def add(shapes, layer, net):
    for i in range(shapes.OutlineCount()):
        o = shapes.Outline(i)
        outline = [(mm(o.CPoint(k).x), mm(o.CPoint(k).y)) for k in range(o.PointCount())]
        holes = []
        for h in range(shapes.HoleCount(i)):
            q = shapes.Hole(i, h)
            holes.append([(mm(q.CPoint(k).x), mm(q.CPoint(k).y)) for k in range(q.PointCount())])
        out[net]["poly"][layer].append([outline, holes])


def shape(item, layer):
    s = p.SHAPE_POLY_SET()
    item.TransformShapeToPolygon(s, layer, 0, p.FromMM(0.01), p.ERROR_INSIDE)
    return s


for z in board.Zones():
    if not z.GetIsRuleArea() and z.GetNetname() in out:
        for i, layer in enumerate(LAYERS):
            if z.IsOnLayer(layer):
                add(z.GetFilledPolysList(layer), i, z.GetNetname())
for t in board.GetTracks():
    net = t.GetNetname()
    if net not in out:
        continue
    if t.Type() == p.PCB_VIA_T:
        q = t.GetPosition()
        out[net]["via"].append((mm(q.x), mm(q.y), mm(t.GetDrillValue())))
    for i, layer in enumerate(LAYERS):
        if t.IsOnLayer(layer):
            add(shape(t, layer), i, net)
for f in board.GetFootprints():
    for pad in f.Pads():
        net = pad.GetNetname()
        if net not in out:
            continue
        q = pad.GetPosition()
        bb = pad.GetBoundingBox()
        key = f"{f.GetReference()}.{pad.GetNumber()}"
        drill = mm(pad.GetDrillSize().x) if pad.HasHole() else 0
        out[net]["pad"].setdefault(key, []).append((mm(q.x), mm(q.y), drill, mm(bb.GetWidth()), mm(bb.GetHeight())))
        for i, layer in enumerate(LAYERS):
            if pad.IsOnLayer(layer):
                add(shape(pad, layer), i, net)
open(sys.argv[2], "w").write(json.dumps(out))
