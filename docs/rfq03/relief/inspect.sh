#!/bin/sh
# Replay the combined board's readers on independently exported copper and holes.
set -eu
export LC_ALL=C
test -f .scratch && test -f balanced/.scratch && test -f ../register/post/planes.tsv || exit 1
here=$1
src="$2/worktrees/ctrl-c51/zapote/controller/evidence/c53-order/standard-vias"
kpy=${TEMPER_PCBNEW_PYTHON:-/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3}
run(){
    LC_ALL=en_US.UTF-8 "$kpy" -IB "$@" 2>reader.log || { tail -12 reader.log;exit 1; }
}
export KICAD_CONFIG_HOME="$PWD/preparation"
mkdir post
(
    cd post
    touch .scratch
    cp ../balanced/artwork/controller.drl ../balanced/lands.tsv .
    run ../adapters/drills.py "$src/board/controller.kicad_pcb" ../../original/controller.kicad_pcb ../balanced/controller.kicad_pcb
    head -41 "$here/../underside/projection.tsv" >projection.tsv
    cat ../balanced/projection.tsv >>projection.tsv
    rustc --edition 2021 -Dwarnings ../adapters/verify.rs -o solder
    ./solder . >solder.tsv
)
cp -R ../revised ../refined ../complete ../control .
run adapters/offset.py "$2/worktrees/ctrl-c51/zapote/controller"
cmp analog.txt ../analog.txt
# Match the shifted J3.4 junction, still comparing the two arms to U114.
for name in all fourth;do
    sed "s/213750000,23548875/213750000,23561875/" "../register/$name.rs" >"$name.rs"
    rustc --edition 2021 -O -Dwarnings "$name.rs" -o "$name"
    "./$name" >"post/$name.tsv"
done
cmp post/all.tsv post/fourth.tsv
cmp balanced/artwork/all-strokes.txt balanced/artwork/in4-strokes.txt
../after_sweep >post/sweep.tsv
../after_antipad >post/antipad.tsv
printf 'radius_um\tcenters\tpairs\tadded_centers\tadded_pairs\n' >supply.tsv
run ../combined/project.py >>supply.tsv
cmp supply.tsv ../register/supply.tsv
cmp post/planes.tsv ../register/post/planes.tsv
../combined/locate
