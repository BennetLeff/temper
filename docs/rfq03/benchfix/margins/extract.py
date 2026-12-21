# Extract copper polygons, vias, pads, footprints from the frozen board (run with KiCad's python).
import pcbnew, json, sys
src, out = sys.argv[1], sys.argv[2]
b = pcbnew.LoadBoard(src)
tm = pcbnew.ToMM
cu = [pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu]
def polys(ps):
    r = []
    for i in range(ps.OutlineCount()):
        o = ps.Outline(i)
        outer = [(tm(o.CPoint(k).x), tm(o.CPoint(k).y)) for k in range(o.PointCount())]
        holes = []
        for h in range(ps.HoleCount(i)):
            c = ps.Hole(i, h)
            holes.append([(tm(c.CPoint(k).x), tm(c.CPoint(k).y)) for k in range(c.PointCount())])
        r.append((outer, holes))
    return r
nets = {}
def net(n):
    return nets.setdefault(n, {"poly": [[], [], [], []], "via": [], "pad": [], "track": []})
ERR = pcbnew.FromMM(0.005)
for z in b.Zones():
    if z.GetIsRuleArea():
        continue
    for li, l in enumerate(cu):
        if z.IsOnLayer(l) and z.HasFilledPolysForLayer(l):
            net(z.GetNetname())["poly"][li] += polys(z.GetFilledPolysList(l))
for t in b.GetTracks():
    n = net(t.GetNetname())
    if t.Type() == pcbnew.PCB_VIA_T:
        p = t.GetPosition()
        n["via"].append((tm(p.x), tm(p.y), tm(t.GetDrillValue()), tm(t.GetWidth(pcbnew.F_Cu))))
    else:
        li = cu.index(t.GetLayer())
        ps = pcbnew.SHAPE_POLY_SET()
        t.TransformShapeToPolygon(ps, t.GetLayer(), 0, ERR, pcbnew.ERROR_INSIDE)
        n["poly"][li] += polys(ps)
        n["track"].append((li, tm(t.GetStart().x), tm(t.GetStart().y), tm(t.GetEnd().x), tm(t.GetEnd().y), tm(t.GetWidth())))
fps = []
for f in b.GetFootprints():
    p = f.GetPosition()
    bb = f.GetBoundingBox(False)
    court = {}
    for name, l in (("F", pcbnew.F_CrtYd), ("B", pcbnew.B_CrtYd)):
        c = f.GetCourtyard(l)
        if c.OutlineCount():
            x = c.BBox()
            court[name] = (tm(x.GetLeft()), tm(x.GetTop()), tm(x.GetRight()), tm(x.GetBottom()))
    fab = []
    for g in f.GraphicalItems():
        if g.GetLayer() in (pcbnew.F_Fab, pcbnew.B_Fab) and g.GetClass() == "PCB_SHAPE":
            x = g.GetBoundingBox()
            fab.append((tm(x.GetLeft()), tm(x.GetTop()), tm(x.GetRight()), tm(x.GetBottom())))
    pads = []
    for pd in f.Pads():
        q = pd.GetPosition(); bx = pd.GetBoundingBox()
        d = dict(num=pd.GetNumber(), x=tm(q.x), y=tm(q.y), w=tm(bx.GetWidth()), h=tm(bx.GetHeight()),
                 drill=tm(pd.GetDrillSizeX()), drilly=tm(pd.GetDrillSizeY()), net=pd.GetNetname(),
                 pth=pd.GetAttribute() == pcbnew.PAD_ATTRIB_PTH, layers=[i for i, l in enumerate(cu) if pd.IsOnLayer(l)])
        pads.append(d)
        for li, l in enumerate(cu):
            if pd.IsOnLayer(l):
                ps = pcbnew.SHAPE_POLY_SET()
                pd.TransformShapeToPolygon(ps, l, 0, ERR, pcbnew.ERROR_INSIDE)
                net(pd.GetNetname())["poly"][li] += polys(ps)
        net(pd.GetNetname())["pad"].append(dict(d, ref=f.GetReference()))
    fps.append(dict(ref=f.GetReference(), value=f.GetValue(), fpid=f.GetFPIDAsString(), x=tm(p.x), y=tm(p.y),
                    rot=f.GetOrientationDegrees(), back=f.IsFlipped(), court=court, fab=fab, pads=pads,
                    bbox=(tm(bb.GetLeft()), tm(bb.GetTop()), tm(bb.GetRight()), tm(bb.GetBottom()))))
edge = b.GetBoardEdgesBoundingBox()
ds = b.GetDesignSettings()
stack = []
try:
    sd = ds.GetStackupDescriptor()
    for it in sd.GetList():
        stack.append((it.GetLayerName(), tm(it.GetThickness())))
except Exception as e:
    stack = []
json.dump(dict(nets=nets, fps=fps, stack=stack, thickness=tm(ds.GetBoardThickness()),
               edge=(tm(edge.GetLeft()), tm(edge.GetTop()), tm(edge.GetRight()), tm(edge.GetBottom()))), open(out, "w"))
