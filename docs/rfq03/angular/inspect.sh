#!/bin/sh
# Replay the combined board's readers on independently exported copper and holes.
set -eu
export LC_ALL=C
test -f .scratch && test -f balanced/.scratch && test -f ../backvias/post/planes.tsv || exit 1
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
# Match the shifted J3.4 junction, still comparing the two arms to U114.
for name in all fourth;do
    sed 's/213750000,23543875/213750000,23548875/' "../combined/$name.rs" >"$name.rs"
    rustc --edition 2021 -O -Dwarnings "$name.rs" -o "$name"
    "./$name" >"post/$name.tsv"
done
cmp post/all.tsv post/fourth.tsv
cmp balanced/artwork/all-strokes.txt balanced/artwork/in4-strokes.txt
../after_sweep >post/sweep.tsv
../after_antipad >post/antipad.tsv
cmp post/antipad.tsv ../backvias/post/antipad.tsv
cmp holes.tsv ../backvias/holes.tsv
printf 'radius_um\tcenters\tpairs\tadded_centers\tadded_pairs\n' >supply.tsv
run ../combined/project.py >>supply.tsv
cmp supply.tsv ../backvias/supply.tsv
cmp post/planes.tsv ../backvias/post/planes.tsv
../combined/locate
cmp stitches.tsv ../backvias/stitches.tsv
shasum -a 256 --quiet -c "$here/geometry.sha256"
cmp post/solder.tsv "$here/solder.tsv"
cmp post/trial.native ../backvias/post/trial.native
cmp post/export.nm ../backvias/post/export.nm
awk '$3!="F"{exit 1} END{if(NR!=193)exit 1}' post/trial.native
for file in post/all.tsv post/sweep.tsv post/trial.nm balanced/geometry.tsv;do
    name=${file##*/}
    out=${name%.tsv}.diff
    if diff "../backvias/$file" "$file" >"$out";then exit 1;else test "$?" = 1;fi
    cmp "$out" "$here/$out"
done
echo 'Angular trial verified against U168. No changes to vias or locked routes.'
