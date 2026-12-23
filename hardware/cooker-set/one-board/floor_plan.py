#!/usr/bin/env python3
"""Rough floor plan of the single power board, tested against the copper of the present one (power-s58). Not a layout.
The checks come from ../REQUIREMENTS.md and the project's spacing rules; --break puts the sensor plug back beside the relay.
Writes floor_plan.png. Run: python3 floor_plan.py > floor_plan.txt (needs matplotlib, and KiCad for dump.py)"""
import json, math, subprocess, sys, tempfile
from pathlib import Path
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle as Rc, Polygon
H=Path(__file__).resolve().parent
with tempfile.TemporaryDirectory() as tmp:
    subprocess.run(["/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3","-B",str(H/"dump.py"),str(H.parent/"power-s58/board/section.kicad_pcb"),tmp+"/d.json"],check=True,stderr=subprocess.DEVNULL)
    d=json.load(open(tmp+"/d.json")); F={f["r"]:f for f in d["F"]}
REAR=36.5                                                         # the board now also runs 36.5 mm behind the old rear edge, right of the heatsink
OLD="C21 C22 C23 C151 C152 J2 J5 R22 R23 R24 R25".split()          # old capacitors, coil terminals, bleed resistors
MOVE="U36 R67 R68 R69 R70 C3 C4 J6 H10 H8 H2 H1 FID2".split()     # get new places
DROP="J11 F2 R130".split()                                        # blower supply, unused by this cooker
gone=set(OLD+MOVE+DROP)
SEL=("selv_gnd","v3v3","pe","line_zc_raw","ct_s1","ct_s2","ct_sense_mon")
GONE_NETS={"res_a","coil_feed","sw_b","blw_l","blw_lr","led1","led2","r1mid","r2mid","crbleed_1","crbleed_2","crbleed_3","line_zc_raw","pe"}
caps=[]                                                           # (name, net left and right, pads, body)
XA=158.0
for i in range(8):
    y=53.2+15*i; caps.append((f"A{i+1}",[("feed",XA,y),("out",XA+22.5,y)],(XA-2.5,y-7.45,XA+25,y+7.45)))
for c,x in enumerate((203.5,238.0)):
    for i in range(4):
        y=125.5+15*i; caps.append((f"B{4*c+i+1}",[("swb",x,y),("ret",x+22.5,y)],(x-2.5,y-7.45,x+25,y+7.45)))
# new or moved parts: name, box, side (mains, tank, low, earth), what for. Sizes: relay Hongfa HF105F-1 p. 3, transformer Talema AC1020
NEW=[("relay",(226,-34.5,253.1,-2.2),"mains","soft start"),("33 ohm\nresistor",(164.5,-35.5,212.5,-25.5),"mains","soft start"),("1 A fuse",(163,-21,191,-11),"mains","soft start"),
     ("wall\ncurrent",(255.1,-28.5,278.9,-17.3),"low","wall sensor"),("plug",(262,-36,272,-30.2),"low","wall sensor"),
     ("earth",(131.5,-35.5,159.5,-29.5),"earth","earth"),("C3",(131.5,-24,144.1,-18),"earth","filter"),("C4",(146,-24,158.6,-18),"earth","filter"),
     ("U36",(140,160,151.5,164.7),"low","line sensor"),("earth 2",(103,176,131,182),"earth","earth"),
     ("R67-70",(268,118,288,130),"mains","line sensor"),
     ("coil 1",(169.75,166.95,178.25,175.45),"tank","terminal"),("coil 2",(227.75,104.75,236.25,113.25),"tank","terminal"),
     ("bleed",(268,142,287,150),"tank","bleed"),
     ("hole",(214,-35.5,221,-28.5),"hole","hole"),("hole",(280,178,287,185),"hole","hole"),("hole",(186,177,193,184),"hole","hole"),("hole",(145,147,152,154),"hole","hole")]
if "--break" in sys.argv: NEW=[(n,(257,b[1],267,b[3]),k,w) if n=="plug" else (n,b,k,w) for n,b,k,w in NEW]
fails=0
def check(ok,t):
    global fails; fails+=not ok; print(("PASS " if ok else "FAIL ")+t)
def rect_gap(a,b): return math.hypot(max(a[0]-b[2],b[0]-a[2],0),max(a[1]-b[3],b[1]-a[3],0))
print("1. Requirements the board itself can meet")
kinds={k for *_,k in NEW}
check(sum(n[1]!="8" for n,*_ in caps)==14 and len(caps)==16,"all the coil capacitors for 1800 W on the board: 14, and 2 spare places")
check("soft start" in kinds,"soft start on the board (H3: nothing to hand-wire on the mains side but the inlet)")
check("wall sensor" in kinds,"wall-current sensor soldered on the board; the live lead passes through it")
W,HT=290,190+REAR; check(W<=460 and HT<=500 and min(W,HT)>=70,f"{W} x {HT:g} mm is inside JLCPCB's assembly limit of 460 x 500 (read 2026-12-23)")
print("2. Fit")
boxes=[(n,b) for n,_,b in caps]+[(n.replace(chr(10)," "),b) for n,b,*_ in NEW]
hits=[(n,m) for i,(n,b) in enumerate(boxes) for m,q in boxes[i+1:] if rect_gap(b,q)<=0]+[(n,r) for n,b in boxes for r,f in F.items() if r not in gone and rect_gap(b,f["box"])<=0]
check(not hits,f"no part overlaps another {hits or ''}")
check(all(b[0]>=1 and b[2]<=289 and b[3]<=189 and b[1]>=(-REAR+.5 if b[0]>=130 else 1) for _,b in boxes),"all inside the edge")
heat=(120.3,-58,1.6); check(130-heat[0]>=8,f"rear strip starts {130-heat[0]:.1f} mm right of the heatsink")
print("3. Insulation, part to part (low voltage 8 mm; coil circuit 5 mm; mains to earth 4 mm)")
side={n.replace(chr(10)," "):(b,k) for n,b,k,_ in NEW}; T=[(n,b) for n,_,b in caps]
low=[(n,b) for n,(b,k) in side.items() if k=="low" and n!="U36"]; hot=[(n,b) for n,(b,k) in side.items() if k in("mains","tank")]+T
g=min((rect_gap(b,q),n,m) for n,b in low for m,q in hot if (n,m)!=("wall current","relay")); check(g[0]>=8,f"low voltage to anything live: {g[0]:.1f} mm ({g[1]}, {g[2]})")
pins=[(260.7,-19),(273.3,-19)]; con=[(231.3,-9),(249.1,-11.5)]
g=min(math.dist(p,q) for p in pins for q in con)-2.5; check(g>=8,f"wall-current transformer's pins to the relay's contacts: {g:.1f} mm")
U=side["U36"][0]; g=min(rect_gap((U[2]-1.5,U[1],U[2],U[3]),b)+2.5-1.2 for n,b in T); check(g>=5,f"line sensor's mains pins to a capacitor pin: {g:.1f} mm")
g=min(rect_gap(side["earth 2"][0],b) for _,b in T); check(g>=8,f"low-side earth terminal to the coil circuit: {g:.1f} mm")
g=min((rect_gap(b,q),n,m) for n,(b,k) in side.items() if k=="earth" for m,q in hot if n!="earth 2"); check(g[0]>=4,f"mains to the earth parts: {g[0]:.1f} mm ({g[1]}, {g[2]})")
g=284.1-2-side["wall current"][0][2]; check(g>=2,f"the neutral lead passes beside the transformer, not through it: {g:.1f} mm")
print("4. Copper that stays, against the capacitor pins")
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
bad=[(k,v) for k,v in sorted(worst.items(),key=lambda z:z[1]) if v[0]<(8.0 if k[0]=="low voltage" else 3.2 if k[2]=="swb" else 5.0)]
check(not [k for k,_ in bad if k[0]=="low voltage"],"low-voltage copper clear by "+str(min(v[0] for k,v in worst.items() if k[0]=="low voltage"))+" mm once the planes stop at x 142 (8 needed)")
print("  copper to recut (all mains or bus copper, none low voltage):")
for k,v in bad: print("    ",k[0],k[1],"near",v[1],v[0],"mm")
cor=round(200.8-(XA+22.5+1.2+5),1); check(cor>=12,f"{cor} mm for the sw_b copper to group B, two sides of 2 oz (12 wanted at 28 A)")
print("\n"+("FAIL" if fails else "PASS")+f": {fails} failed. Heat, wiring and the box are judged on the layout, not here")
fig,ax=plt.subplots(figsize=(14.5,12.6))
ax.add_patch(Polygon([(0,0),(130,0),(130,-REAR),(290,-REAR),(290,190),(0,190)],fc="#f7f7f2",ec="k",lw=2))
for r in ((91,140,199,50),(130,-REAR,160,REAR)): ax.add_patch(Rc(r[:2],r[2],r[3],fc="#dff0d8",ec="#5a5",ls="--",lw=1.5))
ax.add_patch(Rc((-12,-58),132.3,59.6,fc="#e8e8e8",ec="#888",ls=":")); ax.text(54,-28,"heatsink",ha="center",fontsize=10)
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
K={"mains":"#f3b6b6","tank":"#e8a33d","low":"#8fc7e8","earth":"#b9dca8","hole":"#fff"}
for n,b,k,_ in NEW:
    ax.add_patch(Rc(b[:2],b[2]-b[0],b[3]-b[1],fc=K[k],ec="k",lw=.8)); ax.text((b[0]+b[2])/2,(b[1]+b[3])/2,n if k!="hole" else "o",ha="center",va="center",fontsize=7)
ax.plot([267,267,274.6],[-46,-14,8],color="#c00",lw=2.5); ax.plot([284.1,284.1],[-46,8],color="#555",lw=2.5); ax.text(264.5,-44,"live lead",ha="right",fontsize=8,color="#c00")
ax.plot([268,264,264,152],[128,136,187,187],color="#c00",lw=1,ls="--"); ax.plot([152,152],[187,163],color="#c00",lw=1,ls="--"); ax.text(228,185.6,"thin mains-side pair to the line sensor",ha="center",fontsize=7.5,color="#c00")
ax.text(45,85,"transistors, drivers and\nlow-voltage side:\nunchanged",ha="center",fontsize=11,bbox=dict(fc="w",ec="#999"))
ax.text(145,197,"Green: board added to today's outline. Red: mains. Orange: coil circuit. Blue: low voltage. Grey: parts that stay. Rough plan, not a layout",ha="center",fontsize=10)
ax.set_xlim(-14,294); ax.set_ylim(201,-60); ax.set_aspect("equal"); ax.axis("off"); plt.tight_layout(); "--break" in sys.argv or plt.savefig(H/"floor_plan.png",dpi=110,metadata={"Software":None})

raise SystemExit(bool(fails))
