#!/bin/sh
# Run in a fresh scratch directory containing the pinned U324 inputs.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
sed 's/for grow in (0, 125000, 130000):/for grow in range(130000,152000,1000):/' adapters/clock.py >read.py
# Read only the literals used by the board adapter. The actual edit, refill
# and save must remain in the separate applied-board study.
sed -n '/^moves = /,/^counts = /{ /^counts = /!p; }' "$here/edit.py" >bridge.py
cat >>bridge.py <<'PY'
from pathlib import Path
import runpy
import pcbnew as k

assert k.GetBuildVersion()=="10.0.4" and Path(".scratch").is_file()
Path("moves.tsv").write_text("".join(f"{x}\t{y}\t{u}\t{v}\n" for (x,y),(u,v) in moves.items()))
api=runpy.run_path("read.py")
b=k.LoadBoard(str(Path("balanced/controller.kicad_pcb").resolve()))
fill=api["fill_from_plot"](Path("balanced/artwork/in4-rings.txt"),b)
plane=max((fill.Subset(i,i+1) for i in range(fill.OutlineCount())),key=lambda p:p.Area())
assert plane.Area()>13000e12
ends=[]
for line in b.GetTracks():
    for point,setpoint in ((line.GetStart(),line.SetStart),(line.GetEnd(),line.SetEnd)):
        old=point.x,point.y
        if old not in moves:
            continue
        assert line.GetClass()=="PCB_TRACK" and not line.IsLocked()
        assert line.GetLayer()==k.B_Cu and line.GetNetname()=="RIM_SENSE" and line.GetWidth()==150000
        ends.append((old,setpoint))
assert len(ends)==6
print("x1_um","x2_um","x3_um","expansion_nm","misses","area_mm2",sep="\t")
for row in Path("cases.tsv").read_text().splitlines():
    delta=list(map(int,row.split()))
    shift=dict(zip(moves,delta))
    for (x,y),setpoint in ends:
        setpoint(k.VECTOR2I(x+shift[x,y]*1000,y))
    result=api["project"](b,plane,"RIM_SENSE",k.B_Cu)
    assert result[:2]==(10,0) and len(result)==46
    for i,(n,a) in enumerate(zip(result[2::2],result[3::2])):
        print(*delta,130000+i*1000,n,a,sep="\t")
PY
kpy=${TEMPER_PCBNEW_PYTHON:-/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3}
LC_ALL=en_US.UTF-8 "$kpy" -IB bridge.py >projections.tsv 2>bridge.log || { tail bridge.log >&2;exit 1; }
cmp moves.tsv "$here/moves.tsv"
