#!/bin/sh
# Replay the combined board's readers on independently exported copper and holes.
set -eu
export LC_ALL=C
test -f .scratch && test -f balanced/.scratch && test -f ../combined/post/planes.tsv || exit 1
here=$(cd "$(dirname "$0")" && pwd)
src="$1/worktrees/ctrl-c51/zapote/controller/evidence/c53-order/standard-vias"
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
run adapters/offset.py "$1/worktrees/ctrl-c51/zapote/controller"
cmp analog.txt ../analog.txt
shasum -a 256 --quiet -c "$here/geometry.sha256"
for name in all fourth;do "../combined/$name" >"post/$name.tsv";done
cmp post/all.tsv post/fourth.tsv
cmp balanced/artwork/all-strokes.txt balanced/artwork/in4-strokes.txt
../after_sweep >post/sweep.tsv
../after_antipad >post/antipad.tsv
# Only trace lengths may change in the exposure sweep.
cut -f1-3,5- post/sweep.tsv >post/exposure.tsv
cut -f1-3,5- ../combined/post/sweep.tsv | cmp - post/exposure.tsv
cmp post/antipad.tsv ../combined/post/antipad.tsv
cmp holes.tsv ../combined/holes.tsv
printf 'radius_um\tcenters\tpairs\tadded_centers\tadded_pairs\n' >supply.tsv
run ../combined/project.py >>supply.tsv
cmp supply.tsv ../combined/supply.tsv
cmp post/planes.tsv ../combined/post/planes.tsv
../combined/locate
cmp stitches.tsv ../combined/stitches.tsv
for file in all sweep;do
    if diff "../combined/post/$file.tsv" "post/$file.tsv" >"$file.diff";then exit 1;else test "$?" = 1;fi
    cmp "$file.diff" "$here/$file.diff"
done
cmp post/solder.tsv "$here/solder.tsv"
# Only three capacitor pad pairs, one unlocked ground via and their
# dedicated connections move. The four contacts are removed on B.Cu.
for file in post/trial.nm post/trial.native post/export.nm balanced/geometry.tsv;do
    out=${file##*/}.diff
    if test "$out" = geometry.tsv.diff;then out=geometry.diff;fi
    if diff "../combined/$file" "$file" >"$out";then exit 1;else test "$?" = 1;fi
    cmp "$out" "$here/$out"
done
awk '$3!="F"{exit 1} END{if(NR!=193)exit 1}' post/trial.native
rustc --edition 2021 -Dwarnings "$here/options.rs" -o options
./options >options.tsv
cmp options.tsv "$here/options.tsv"
echo 'Backside branches, clock returns, supply pairs, drill centers and 193 front contacts verified.'
