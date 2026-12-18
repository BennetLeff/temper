#!/bin/sh
# Use the U280 reference readers and unchanged 10.0.4 tool, including
# a separate drill export. Compare edited PCB objects with the plotted strokes.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
parent=$1
root=$2
export KICAD_CONFIG_HOME="$PWD/preparation" LC_ALL=C
kpy=${TEMPER_PCBNEW_PYTHON:-/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3}
run(){
    LC_ALL=en_US.UTF-8 "$kpy" -IB "$@" 2>reader.log || { tail -8 reader.log;exit 1; }
}
test -f .scratch
mkdir post
(
    cd post
    touch .scratch
    cp ../balanced/artwork/controller.drl .
    run ../adapters/drills.py "$root/worktrees/ctrl-c51/zapote/controller/evidence/c53-order/standard-vias/board/controller.kicad_pcb" "$parent/../original/controller.kicad_pcb" ../balanced/controller.kicad_pcb
)
cat >planes.py <<'PY'
import runpy
from pathlib import Path
import pcbnew as k
b=k.LoadBoard(str(Path("balanced/controller.kicad_pcb").resolve()))
api=runpy.run_path("adapters/project.py")
art=Path("balanced/artwork")
nets={o.GetNetname() for o in b.GetTracks()}
assert api["source_tracks"](b,nets)==(art/"all-strokes.txt").read_text().splitlines()
rows=[]
for reader,name,layers in (("project","all",[k.F_Cu,k.In2_Cu]),("clock","in4",[k.In3_Cu,k.B_Cu])):
    lib=runpy.run_path("adapters/"+reader+".py")
    plane=lib["fill_from_plot"](art/(name+"-rings.txt"),b)
    main=max((plane.Subset(i,i+1) for i in range(plane.OutlineCount())),key=lambda s:s.Area())
    assert main.Area()>13000e12
    for net in (Path("analog.txt").read_text().splitlines() if reader=="project" else [])+["UI_SCK","RTD_SCK","J7_SCK"]:
        for layer in layers:
            rows.append(("balanced",net,b.GetLayerName(layer),*lib["project"](b,main,net,layer)))
assert len(rows)==56
for row in rows:
    print(*row,sep="\t")
PY
run planes.py >post/planes.tsv
awk '$1=="balanced"' "$parent/post/planes.tsv" | sort >reference
if test "$3" = moves;then
    sort post/planes.tsv >actual-planes
    if diff reference actual-planes >pilot.diff;then exit 1;else test "$?" = 1;fi
    cmp pilot.diff "$here/pilot.diff"
    echo "U288 rejected 22 moves after one RTD_SCK return gap reappeared."
    exit 0
fi
test "$3" = retained
sort post/planes.tsv | diff -u reference -
# shellcheck disable=SC2016
sed -e 's/^here=.*/here=$study/' -e '/^shasum /d' "$here/../finegrid/range.sh" >range.sh
study="$here" sh range.sh >samples.tsv
cmp samples.tsv "$parent/samples.tsv"
echo 'U289 retained the three clocks, 22 RTD nets and all 524 rim samples.'
