"""Pre-check: every track/via/pad that differs from the shipped board keeps 0.2 mm from other nets
on each copper layer (zones excluded: they are refilled and pull back). argv: old new"""
import sys

import pcbnew as p

L = [p.F_Cu, p.In1_Cu, p.In2_Cu, p.B_Cu]


def shapes(path):
    b = p.LoadBoard(path)
    out = []
    for t in b.GetTracks():
        via = t.Type() == p.PCB_VIA_T
        for l in L if via else [t.GetLayer()]:
            s = p.SHAPE_POLY_SET()
            t.TransformShapeToPolygon(s, l, 0, 2000, p.ERROR_OUTSIDE)
            key = (l, t.GetNetname(), via, t.GetStart().x, t.GetStart().y, t.GetEnd().x, t.GetEnd().y, t.GetWidth(l) if via else t.GetWidth())
            out.append((l, t.GetNetname(), s, key, "via" if via else "track"))
    for f in b.GetFootprints():
        for pad in f.Pads():
            for l in L:
                if pad.IsOnLayer(l):
                    s = p.SHAPE_POLY_SET()
                    pad.TransformShapeToPolygon(s, l, 0, 2000, p.ERROR_OUTSIDE)
                    q = pad.GetPosition()
                    key = (l, pad.GetNetname(), f.GetReference(), pad.GetNumber(), q.x, q.y)
                    out.append((l, pad.GetNetname(), s, key, f.GetReference() + "." + pad.GetNumber()))
    return b, out


_, old = shapes(sys.argv[1])
_, new = shapes(sys.argv[2])
before = {k for *_, k, _ in old}
changed = [x for x in new if x[3] not in before]
bad = 0
for l, net, s, key, name in changed:
    grown = p.SHAPE_POLY_SET(s)
    grown.Inflate(p.FromMM(0.2) - 100, p.CORNER_STRATEGY_ROUND_ALL_CORNERS, 2000)
    box = grown.BBox()
    for l2, net2, s2, key2, name2 in new:
        if l2 != l or net2 == net or not box.Intersects(s2.BBox()):
            continue
        a = p.SHAPE_POLY_SET(grown)
        a.BooleanIntersection(s2)
        if a.OutlineCount():
            c = a.BBox().Centre()
            print("CLOSE", p.BOARD.GetStandardLayerName(l), net, name, "vs", net2, name2, "at %.3f %.3f" % (p.ToMM(c.x), p.ToMM(c.y)))
            bad += 1
print("checked", len(changed), "changed copper items;", bad, "clearance conflicts")
sys.exit(1 if bad else 0)
