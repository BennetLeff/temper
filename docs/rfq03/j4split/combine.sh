#!/bin/sh
set -eu
: "${parent:?}" "${here:?}" "${kpy:?}"
mkdir -p mix/balanced
cp -R "$parent/adapters" mix/
cp -R controller.kicad_pcb controller.kicad_sch controller.kicad_dru fp-lib-table libs expanded original.pro .scratch mix/balanced/
(
    cd mix/balanced
    cp expanded controller.kicad_pro
    sed 's/len(tracks)==7029 and len(pads)==1078/len(tracks)==7012 and len(pads)==1082/' "$here/../j3gap/edit.py" >j3.py
    grep -q 'len(tracks)==7012' j3.py
    LC_ALL=en_US.UTF-8 "$kpy" -IB j3.py >apply.log 2>&1 || { tail -12 apply.log;exit 1; }
    cp "$here/../u4print/outline.rs" "$here/../stencilreserve/edit.rs" .
    rustc -Dwarnings --edition 2021 edit.rs -o edit
    ./edit
    shasum -a256 --quiet -c "$here/merged.sha256"
    cp "$here/merged.sha256" saved.sha256
    cp expanded controller.kicad_pro
    kicad-cli sch export netlist --format kicadxml -o endpoints.xml controller.kicad_sch >net.log 2>&1
    kicad-cli pcb export gerbers -l F.Cu,B.Cu,In1.Cu,In2.Cu,In3.Cu,In4.Cu,F.Mask,B.Mask,F.Paste,B.Paste -o plots/ controller.kicad_pcb >plots.log 2>&1
    kicad-cli pcb export drill --excellon-separate-th --drill-origin absolute --excellon-units mm -o plots/ controller.kicad_pcb >>plots.log 2>&1
    grep -Fxq T1C0.300 plots/controller-PTH.drl
    sh "$here/region.sh" plots/controller-F_Paste.gtp plots/controller-PTH.drl >u4.txt
    cmp u4.txt "$here/u4.txt"
)
(cd mix;sh "$here/planes.sh";sh "$here/fit.sh")
