"""Lists everything that differs between two boards, so an unplanned change shows. Usage: compare.py OLD NEW"""
import sys
import pcbnew as p
mm = lambda v: round(p.ToMM(v), 3)
L = (p.F_Cu, p.In1_Cu, p.In2_Cu, p.B_Cu)


def read(path):
    b = p.LoadBoard(path)
    pads = {(f.GetReference(), q.GetNumber(), i): (q.GetNetname(), mm(q.GetPosition().x), mm(q.GetPosition().y), mm(q.GetSize().x), mm(q.GetSize().y), mm(q.GetDrillSize().x))
            for f in b.GetFootprints() for i, q in enumerate(f.Pads())}
    parts = {f.GetReference(): (f.GetValue(), mm(f.GetPosition().x), mm(f.GetPosition().y), f.GetOrientationDegrees()) for f in b.GetFootprints()}
    tracks = sorted((t.GetClass(), t.GetNetname(), t.GetLayer(), mm(t.GetStart().x), mm(t.GetStart().y), mm(t.GetEnd().x), mm(t.GetEnd().y), mm(t.GetWidth(p.F_Cu) if t.GetClass() == "PCB_VIA" else t.GetWidth())) for t in b.GetTracks())
    fill = {(l, z.GetNetname(), z.GetZoneName(), n): p.SHAPE_POLY_SET(z.GetFilledPolysList(l)) for n, z in enumerate(b.Zones()) if not z.GetIsRuleArea() for l in L if z.IsOnLayer(l)}
    return b, pads, parts, tracks, fill


(ba, pa, fa, ta, za), (bb, pb, fb, tb, zb) = map(read, sys.argv[1:3])
assert pa.keys() == pb.keys() and fa.keys() == fb.keys() and za.keys() == zb.keys()
for k in fa:
    if fa[k] != fb[k]: print("part", k, fa[k], "->", fb[k])
for k in pa:
    if pa[k] != pb[k]: print("pad", *k[:2], pa[k], "->", pb[k])
for t in set(ta) ^ set(tb): print("track", "removed" if t in ta else "added", t)
for k in za:
    for sign, x, y in (("lost", za[k], zb[k]), ("gained", zb[k], za[k])):
        d = p.SHAPE_POLY_SET(x)
        d.BooleanSubtract(y)
        d.Deflate(p.FromMM(0.02), p.CORNER_STRATEGY_ROUND_ALL_CORNERS, p.FromMM(0.005))
        if d.Area() > 1e10:
            q = d.BBox()
            print("pour", sign, ba.GetLayerName(k[0]), k[1], f"{d.Area() / 1e12:.2f} mm2 inside", [mm(v) for v in (q.GetLeft(), q.GetTop(), q.GetRight(), q.GetBottom())])
