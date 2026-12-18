#!/bin/sh
# Query KiCad's projection on the saved board and its actual In1 and In4 plots.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
test -f .scratch && test -f balanced/.scratch
shasum -a256 --quiet -c "$here/boards.sha256" "$here/../rim/readers.sha256"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
sed 's/for grow in (0, 125000, 130000):/for grow in range(130000, 171000, 1000):/' adapters/clock.py >"$tmp/read.py"
cat >"$tmp/screen.py" <<'PY'
import runpy
from pathlib import Path
import pcbnew as k

b=k.LoadBoard(str(Path("balanced/controller.kicad_pcb").resolve()))
def plane(api,name):
    fill=api["fill_from_plot"](Path("balanced/artwork/"+name+"-rings.txt"),b)
    main=max((fill.Subset(i,i+1) for i in range(fill.OutlineCount())),key=lambda p:p.Area())
    assert main.Area()>13000e12
    return main
front=runpy.run_path("adapters/project.py")
main=plane(front,"all")
layer=k.F_Cu
net="RIM_SENSE"
result=front['project'](b,main,net,layer)
assert result[:2]==(4,3) and result[-2:]==(3,"0.020488834")
lines=[t for t in b.GetTracks() if t.GetNetname()==net and t.GetLayer()==layer and t.GetClass()=="PCB_TRACK"]
same=[p for p in b.GetPads() if p.GetNetname()==net]
vias=[o for o in b.GetTracks() if o.GetNetname()==net and isinstance(o,k.PCB_VIA)]
holes=[p for p in same if p.IsOnLayer(k.In1_Cu)]
pads=[p for p in same if p.IsOnLayer(layer) and not p.IsOnLayer(k.In1_Cu)]
assert (len(lines),len(vias),len(holes),len(pads))==(4,4,1,3)
print("layer","feature","expansion_nm","misses","area_mm2","x1_nm","y1_nm","x2_nm","y2_nm",sep="\t")
def output(layer,feature,d,n,a,box=("-","-","-","-")):
    print(layer,feature,d,n,a,*box,sep="\t")
seen=[]
for t in sorted(lines+pads,key=lambda t:(t.GetPosition().x,t.GetPosition().y)):
    actual=front['shape'](t,layer,130000)
    for o in sorted(vias+holes,key=lambda o:o.GetPosition().x):
        actual.BooleanSubtract(front["shape"](o,k.In1_Cu,200000,True))
    actual.BooleanSubtract(main)
    if t.GetClass()=="PCB_TRACK":
        assert actual.OutlineCount()==0
    for i in range(actual.OutlineCount()):
        name=t.GetParentFootprint().GetReference()+"."+t.GetNumber()
        part=actual.Subset(i,i+1)
        box=part.BBox()
        output("F.Cu",name,130000,1,f"{part.Area()/1e12:.12f}",(box.GetLeft(),box.GetTop(),box.GetRight(),box.GetBottom()))
        seen.append((name,part.Area()))
assert sorted(name for name,_ in seen)==["R96.2","R96.2","R97.1"]
assert f"{sum(area for _,area in seen)/1e12:.9f}"==result[-1]

rear=runpy.run_path(str(Path(__file__).parent/"read.py"))
result=rear["project"](b,plane(rear,"in4"),net,k.B_Cu)
assert result[:4]==(10,0,0,"0.000000000") and len(result)==84
for i,(n,area) in enumerate(zip(result[2::2],result[3::2])):
    output("B.Cu",net,130000+i*1000,n,area)
PY
kpy=${TEMPER_PCBNEW_PYTHON:-/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3}
KICAD_CONFIG_HOME="$PWD/preparation" LC_ALL=en_US.UTF-8 "$kpy" -IB "$tmp/screen.py" 2>"$tmp/log" || { tail "$tmp/log" >&2;exit 1; }
