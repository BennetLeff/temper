#!/bin/sh
# Only the In2 route moved. Reuse the exact same plotted plane for the
# two single-change controls and the final route.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
test -f .scratch && test -f balanced/.scratch
shasum -a256 --quiet -c "$here/boards.sha256" "$here/../rim/readers.sha256"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
sed 's/for grow in (0, 125000, 130000):/for grow in (125000, 130000, *range(131000, 171000, 1000)):/' adapters/project.py >"$tmp/read.py"
cat >"$tmp/screen.py" <<'PY'
import runpy
from pathlib import Path
import pcbnew as k

api=runpy.run_path(str(Path(__file__).parent/'read.py'))
b=k.LoadBoard(str(Path('balanced/controller.kicad_pcb').resolve()))
fill=api['fill_from_plot'](Path('balanced/artwork/all-rings.txt'),b)
plane=max((fill.Subset(i,i+1) for i in range(fill.OutlineCount())),key=lambda p:p.Area())
print("layout","expansion_nm","misses","area_mm2",sep="\t")
for name in ["retained","flat","straight"]:
    b=k.LoadBoard(str(Path('balanced/controller.kicad_pcb').resolve()))
    lines=sorted([p for p in b.GetTracks() if p.GetNetname()=='RIM_SENSE' and p.GetLayer()==k.In2_Cu],key=lambda p:-p.GetStart().x)
    assert len(lines)==11
    if name=="flat":
        # The trace no longer steps north to clear the line via.
        pts=[(183100,40000),(182000,40000),(181700,40000)]
        start=5
    elif name=="straight":
        # A 45-degree exit returns to the old alignment at the via.
        pts=[(184100,39700),(184000,39800),(183800,40000)]
        start=0
    else:
        pts=[]
        start=0
    for i,(x,y) in enumerate(pts,start):
        lines[i].SetEnd(k.VECTOR2I(x*1000,y*1000))
        lines[i+1].SetStart(k.VECTOR2I(x*1000,y*1000))
    result=api['project'](b,plane,'RIM_SENSE',k.In2_Cu)
    assert result[:2]==(11,0) and len(result)==86
    for r,n,a in zip([125000,*range(130000,171000,1000)],result[2::2],result[3::2]):
        if r<=130000 or name=="retained":
            print(name,r,n,a,sep="\t")
PY
kpy=${TEMPER_PCBNEW_PYTHON:-/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3}
KICAD_CONFIG_HOME="$PWD/preparation" LC_ALL=en_US.UTF-8 "$kpy" -IB "$tmp/screen.py" 2>"$tmp/log" || { tail "$tmp/log" >&2;exit 1; }
