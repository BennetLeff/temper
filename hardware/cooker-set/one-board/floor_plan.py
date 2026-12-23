#!/usr/bin/env python3
"""Rough floor plan of the single power board, tested against the copper of the present one (power-s58). Not a layout.
Writes floor_plan.png. Run: python3 floor_plan.py > floor_plan.txt (needs matplotlib, and KiCad for dump.py)"""
import json, math, subprocess, tempfile
from pathlib import Path
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle as Rc, Polygon
H=Path(__file__).resolve().parent
with tempfile.TemporaryDirectory() as tmp:
    subprocess.run(["/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3","-B",str(H/"dump.py"),str(H.parent/"power-s58/board/section.kicad_pcb"),tmp+"/d.json"],check=True,stderr=subprocess.DEVNULL)
    d=json.load(open(tmp+"/d.json")); F={f["r"]:f for f in d["F"]}
OLD="C21 C22 C23 C151 C152 J2 J5 R22 R23 R24 R25".split()          # leave their places (bank, terminals, bleed)
MOVE="U36 R67 R68 R69 R70 C3 C4 J6 H10 H8 H2 H1 FID2".split()     # must find new places
DROP="J11 F2 R130".split()                                        # blower supply, unused by this cooker
gone=set(OLD+MOVE+DROP)
SEL=("selv_gnd","v3v3","pe","line_zc_raw","ct_s1","ct_s2","ct_sense_mon")
GONE_NETS={"res_a","coil_feed","sw_b","blw_l","blw_lr","led1","led2","r1mid","r2mid","crbleed_1","crbleed_2","crbleed_3","line_zc_raw","pe"}
caps=[]                                                           # (name, net left/top, pads, body)
XA=158.0
for i in range(8):
    y=53.2+15*i; caps.append((f"A{i+1}",[("feed",XA,y),("out",XA+22.5,y)],(XA-2.5,y-7.45,XA+25,y+7.45)))
for c,x in enumerate((203.5,238.0)):
    for i in range(4):
        y=125.5+15*i; caps.append((f"B{4*c+i+1}",[("swb",x,y),("ret",x+22.5,y)],(x-2.5,y-7.45,x+25,y+7.45)))
def rect_gap(a,b): return math.hypot(max(a[0]-b[2],b[0]-a[2],0),max(a[1]-b[3],b[1]-a[3],0))
bad=0
for n,_,b in caps:                                                # bodies against what stays
    near=min((rect_gap(b,f["box"]),r) for r,f in F.items() if r not in gone)
    if near[0]<=0: bad+=1; print("BODY HIT",n,near)
    if b[2]>290 or b[3]>190: print("OUTSIDE",n)
print("bodies: closest part that stays:",min(min((round(rect_gap(b,f["box"]),1),r,n) for r,f in F.items() if r not in gone) for n,_,b in caps))
# copper that stays: polygons and tracks. The low-voltage planes and PE are cut back to x<=CUT where y>112
CUT=142.0
def seg(px,py,ax,ay,bx,by):
    dx,dy=bx-ax,by-ay; L=dx*dx+dy*dy; t=0 if L==0 else max(0,min(1,((px-ax)*dx+(py-ay)*dy)/L)); return math.hypot(px-ax-t*dx,py-ay-t*dy)
from matplotlib.path import Path as MP
polys=[]
for n,l,p in d["Z"]:
    if n in GONE_NETS: continue
    a=np.array(p)
    if n in("selv_gnd","v3v3"): a[:,0]=np.minimum(a[:,0],CUT)
    polys.append((n,l,a))
tr=[t for t in d["T"] if t[0] not in GONE_NETS]
worst={}
for n,pads,_ in caps:
    for net,x,y in pads:
        need={"swb":3.2}.get(net,5.0)
        for pn,l,a in polys:
            if l.startswith("In") and pn not in SEL: pass         # planes get new cut-outs round each pad; reported below
            q=np.roll(a,-1,0); dx=q-a; L=(dx**2).sum(1); t=np.clip(((x-a[:,0])*dx[:,0]+(y-a[:,1])*dx[:,1])/np.where(L==0,1,L),0,1)
            g=np.hypot(a[:,0]+t*dx[:,0]-x,a[:,1]+t*dx[:,1]-y).min()-1.2
            if MP(a).contains_point((x,y)): g=-1
            k=("low voltage" if pn in SEL else pn,l,net); worst[k]=min(worst.get(k,(99,""))[0:1]+(99,)) if False else min(worst.get(k,(99,"")),(round(float(g),1),n))
        for tn,l,ax,ay,bx,by,w in tr:
            g=seg(x,y,ax,ay,bx,by)-w/2-1.2; k=("low voltage" if tn in SEL else tn,l+" track",net); worst[k]=min(worst.get(k,(99,"")),(round(g,1),n))
print("closer than the rule (low voltage 8.0, tank 5.0, sw_b 3.2):")
for k,v in sorted(worst.items(),key=lambda z:z[1]):
    need=8.0 if k[0]=="low voltage" else 3.2 if k[2]=="swb" else 5.0
    if v[0]<need: print("  ",k,v)
print("closest low-voltage copper that stays:",min((v,k) for k,v in worst.items() if k[0]=="low voltage"))
A=sum((b[2]-b[0])*(b[3]-b[1]) for *_,b in caps); print("sw_b corridor, mm:",round(200.8-(XA+22.5+1.2+5),1)); print("16 capacitor places:",round(A/100),"cm2")
fig,ax=plt.subplots(figsize=(14.5,10.2))
ax.add_patch(Rc((0,0),290,190,fc="#f7f7f2",ec="k",lw=2)); ax.add_patch(Rc((91,140),199,50,fc="#dff0d8",ec="#5a5",ls="--",lw=1.5))
for r,f in F.items():
    x0,y0,x1,y1=f["box"]
    if r in gone or (x1-x0)*(y1-y0)<6: continue
    ax.add_patch(Rc((x0,y0),x1-x0,y1-y0,fc="#c9ced6",ec="#7b8490",lw=.6))
    if (x1-x0)*(y1-y0)>150: ax.text((x0+x1)/2,(y0+y1)/2,{"C5":"C5 bus\ncapacitor","C6":"C6 bus\ncapacitor","L1":"mains filter coil","T1":"coil\ncurrent\nsensor","PS2":"24 V supply","F1":"fuse","RV1":"surge\npart","J1":"mains\nin","BR1":"","C2":"filter"}.get(r,""),ha="center",va="center",fontsize=8)
col={"A":"#e8a33d","B":"#d9693b"}
for n,p,b in caps:
    ax.add_patch(Rc((b[0]+.5,b[1]+.4),b[2]-b[0]-1,b[3]-b[1]-.8,fc="#fff" if n[1]=="8" else col[n[0]],ec=col[n[0]] if n[1]=="8" else "k",lw=.8,alpha=.9)); ax.text((b[0]+b[2])/2,(b[1]+b[3])/2,n+("\nspare" if n[1]=="8" else ""),ha="center",va="center",fontsize=9)
    for _,x,y in p: ax.add_patch(plt.Circle((x,y),1.2,fc="w",ec="k",lw=.6))
def box(x,y,w,h,t,c): ax.add_patch(Rc((x,y),w,h,fc=c,ec="k",lw=.8)); ax.text(x+w/2,y+h/2,t,ha="center",va="center",fontsize=8)
TERM=[("coil\nterm. 1","out",174.0,171.2),("coil\nterm. 2","ret",232.0,109.0)]
for t,net,x,y in TERM:
    ax.add_patch(plt.Circle((x,y),4.75,fc="#8fc7e8",ec="k")); ax.text(x+(-7 if net=="out" else 8),y,t,ha="right" if net=="out" else "left",va="center",fontsize=8)
    c=[(round(rect_gap((x-4.25,y-4.25,x+4.25,y+4.25),b),1),n) for n,_,b in caps]+[(round(rect_gap((x-4.25,y-4.25,x+4.25,y+4.25),f["box"]),1),r) for r,f in F.items() if r not in gone]
    print(t.replace("\n"," "),"nearest bodies",sorted(c)[:2],"| to low-voltage strip",round(184-y-4.25,1))
box(267,122,20,50,"line-timing\nsensor,\nfilter caps,\nearth\n(moved)","#cdb5e6")
box(100,184,187,5,"low-voltage strip to the moved sensor","#b7d3f2")
box(101,143,44,34,"spare: 44 x 34 mm\n(too small and too far\nfor the soft start)","#ffffff")
ax.text(45,85,"transistors, drivers and\nlow-voltage side:\nunchanged",ha="center",fontsize=11,bbox=dict(fc="w",ec="#999"))
ax.text(230,186.2,"",fontsize=8); ax.text(150,196,"Green: corner missing today. Orange: 14 capacitors in two groups of 7, plus 2 spare places. Grey: parts that stay. Rough plan, not a layout; 290 x 190 mm",ha="center",fontsize=10)
ax.set_xlim(-4,294); ax.set_ylim(200,-4); ax.set_aspect("equal"); ax.axis("off"); plt.tight_layout(); plt.savefig(H/"floor_plan.png",dpi=110)
