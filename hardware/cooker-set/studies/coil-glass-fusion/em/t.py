import time,coil_geometry as G,coil_model as CM,materials as M
w=G.with_spare(G.R1)
for cls in ("triply","carbon_steel"):
    for nl in (False,True):
        p=M.pan(cls,radius_mm=110)
        if nl: p["layers"]=[(t,s,mu,M.frohlich(200.,1.45) if mu>1 else None) for (t,s,mu,_) in p["layers"]]
        t0=time.time(); m=CM.build(w,enclosure=False,pan=p); r=m.solve(40e3,current=17.5*2**.5)
        print(cls,nl,m.r.size,m.z.size,time.time()-t0,r["L"]*1e6*.949,r["R"]*.886)
