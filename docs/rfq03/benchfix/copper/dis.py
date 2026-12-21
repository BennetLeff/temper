"""Exhaustive search for a clean 0603 site at U1/U2 DIS (pin 5) without moving any existing copper.
A site needs: courtyard free of every other front courtyard; both new pads >= 0.2 mm from every
other-net front pad, track and via; no via of any net under either new pad."""
import pcbnew as p, sys, math
b=p.LoadBoard(sys.argv[1]); mm=p.ToMM; F=p.FromMM
lib=sys.argv[2]
def poly_pad(pad):
    s=p.SHAPE_POLY_SET(); pad.TransformShapeToPolygon(s,p.F_Cu,0,5000,p.ERROR_OUTSIDE); return s
courts=[]
for f in b.GetFootprints():
    c=f.GetCourtyard(p.F_CrtYd)
    if c.OutlineCount(): courts.append((f.GetReference(),c))
items=[]
for f in b.GetFootprints():
    for pad in f.Pads():
        if pad.IsOnLayer(p.F_Cu): items.append(('pad',pad.GetNetname(),pad))
for t in b.GetTracks():
    if t.Type()==p.PCB_VIA_T: items.append(('via',t.GetNetname(),t))
    elif t.GetLayer()==p.F_Cu: items.append(('trk',t.GetNetname(),t))
def seg_poly(t,extra):
    s=p.SHAPE_POLY_SET(); t.TransformShapeToPolygon(s,t.GetLayer() if t.Type()!=p.PCB_VIA_T else p.F_Cu,extra,5000,p.ERROR_OUTSIDE); return s
for ref in ('U1','U2'):
    u=b.FindFootprintByReference(ref); pins={q.GetNumber():q for q in u.Pads()}
    dis=pins['5'].GetNetname(); c5=pins['5'].GetPosition(); cx,cy=mm(c5.x),mm(c5.y)
    near=[]
    for kind,net,obj in items:
        bb=obj.GetBoundingBox()
        if abs(mm(bb.Centre().x)-cx)<9 and abs(mm(bb.Centre().y)-cy)<9:
            near.append((kind,net,seg_poly(obj,F(0.2)) if kind!='pad' else None,obj))
    found=[]; tried=0
    for ang in (0,90,180,270):
        base=p.FootprintLoad(lib,'C_0603_1608Metric')
        base.SetOrientationDegrees(ang)
        for ix in range(-80,81):
            for iy in range(-20,81):
                x,y=cx+ix*0.05,cy+iy*0.05
                base.SetPosition(p.VECTOR2I(F(x),F(y))); tried+=1
                q={a.GetNumber():a for a in base.Pads()}
                d1=math.hypot(mm(q['1'].GetPosition().x)-cx,mm(q['1'].GetPosition().y)-cy)
                if d1>4.0: continue
                base.BuildCourtyardCaches()
                cyd=base.GetCourtyard(p.F_CrtYd)
                if any(cyd.Collide(c,0) for r,c in courts): continue
                ok=True
                for num,net in (('1',dis),('2','selv_gnd')):
                    pp=poly_pad(q[num]); infl=poly_pad(q[num]); infl.Inflate(F(0.2),p.CORNER_STRATEGY_ROUND_ALL_CORNERS,5000)
                    for kind,onet,sp,obj in near:
                        if kind=='via':
                            v=seg_poly(obj,0)
                            a=p.SHAPE_POLY_SET(pp); a.BooleanIntersection(v)
                            if a.OutlineCount(): ok=False; break
                        if onet!=net:
                            a=p.SHAPE_POLY_SET(infl); a.BooleanIntersection(seg_poly(obj,0) if kind!='pad' else poly_pad(obj))
                            if a.OutlineCount(): ok=False; break
                    if not ok: break
                if ok: found.append((round(d1,3),ang,round(x,3),round(y,3)))
    print(ref,dis,'pin5 (%.3f,%.3f)'%(cx,cy),'sites',len(found),'best',sorted(found)[:5])
