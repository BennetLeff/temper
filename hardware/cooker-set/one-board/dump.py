"""Parts, filled copper and tracks of a board as json. KiCad's Python: dump.py BOARD OUT"""
import pcbnew,sys,json
b=pcbnew.LoadBoard(sys.argv[1]); m=pcbnew.ToMM; F=[];
for f in b.GetFootprints():
    c=f.GetCourtyard(f.GetLayer()); bb=c.BBox() if c.OutlineCount() else f.GetBoundingBox(False)
    F.append(dict(r=f.GetReference(),v=f.GetValue(),box=[m(bb.GetLeft()),m(bb.GetTop()),m(bb.GetRight()),m(bb.GetBottom())],nets=sorted({p.GetNetname() for p in f.Pads()}),side=f.GetLayerName(),
      pads=[[p.GetNumber(),p.GetNetname(),m(p.GetPosition().x),m(p.GetPosition().y)] for p in f.Pads()] if m(bb.GetWidth())*m(bb.GetHeight())>100 else []))
Z=[]
for z in b.Zones():
    for l in z.GetLayerSet().Seq():
        if not z.HasFilledPolysForLayer(l): continue
        P=z.GetFilledPolysList(l)
        for i in range(P.OutlineCount()):
            o=P.Outline(i); Z.append((z.GetNetname(),b.GetLayerName(l),[(round(m(o.CPoint(k).x),2),round(m(o.CPoint(k).y),2)) for k in range(o.PointCount())]))
T=[(t.GetNetname(),b.GetLayerName(t.GetLayer()),m(t.GetStart().x),m(t.GetStart().y),m(t.GetEnd().x),m(t.GetEnd().y),m(t.GetWidth()) if t.GetClass()!="PCB_VIA" else 0.6) for t in b.GetTracks()]
json.dump(dict(F=F,Z=Z,T=T),open(sys.argv[2],"w"))
