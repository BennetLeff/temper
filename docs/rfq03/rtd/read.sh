#!/bin/sh
# Extend U135's artwork, drill and exposure comparisons with the RTD variant.
set -eu
export LC_ALL=C
case "${2:-rtd}" in rtd|combined) design=${2:-rtd};; *) exit 2;;esac
test -f .scratch && test -f j7/post/planes.tsv && test -f "$design/balanced/.scratch" || exit 1
here=$(cd "$(dirname "$0")" && pwd)
src="$1/worktrees/ctrl-c51/zapote/controller/evidence/c53-order/standard-vias"
kpy=${TEMPER_PCBNEW_PYTHON:-/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3}
run(){
    LC_ALL=en_US.UTF-8 "$kpy" -IB "$@" 2>reader.log || { tail -12 reader.log;exit 1; }
}
cd "$design"
expected="$here/../$design"
export KICAD_CONFIG_HOME="$PWD/preparation"
cp -R ../revised ../refined ../complete ../control .
mkdir post
run adapters/offset.py "$1/worktrees/ctrl-c51/zapote/controller"
cmp analog.txt ../analog.txt
(
    cd post
    touch .scratch
    cp ../balanced/artwork/controller.drl .
    run ../adapters/drills.py "$src/board/controller.kicad_pcb" ../../original/controller.kicad_pcb ../balanced/controller.kicad_pcb
)
if test "$design" = combined;then
    # The J3 reader accounts for all shifted through-pin branch endpoints.
    sed 's/{74} else/{85} else/' ../j3fit/all.rs >all.rs
    sed 's/"balanced"=>12,/"balanced"=>27,/' ../j3fit/fourth.rs >fourth.rs
    verify=verify.rs
    prior=j3fit
else
    sed 's/{72} else/{85} else/' ../after_all.rs >all.rs
    sed 's/"balanced"=>9,/"balanced"=>27,/' ../after_fourth.rs >fourth.rs
    verify="$here/verify.rs"
    prior=j7
fi
for name in all fourth;do
    rustc --edition 2021 -O -Dwarnings "$name.rs" -o "$name"
    "./$name" >"post/$name.tsv"
done
cmp post/all.tsv post/fourth.tsv
cmp balanced/artwork/all-strokes.txt balanced/artwork/in4-strokes.txt
../after_sweep >post/sweep.tsv
awk 'NR==1 || $1=="balanced"' holes.tsv >post/holes.tsv
cmp post/holes.tsv "$expected/holes.tsv"
../after_antipad >post/antipad.tsv
rustc --edition 2021 -Dwarnings "$verify" -o verify
./verify
cmp post/antipad.tsv "../$prior/post/antipad.tsv"
cp "$here/../offset/project.py" project.py
patch -s -p1 -F0 -i "$here/planes.patch"
printf 'radius_um\tcenters\tpairs\tadded_centers\tadded_pairs\n' >supply.tsv
run project.py >>supply.tsv
sed 's/(1328, 38)/(1328, 0)/' "$here/../j7/locate.rs" >locate.rs
rustc --edition 2021 -Dwarnings locate.rs -o locate
./locate
if test "$design" = combined;then
    cmp stitches.tsv "$expected/stitches.tsv"
else
    cmp stitches.tsv "$here/../j7/stitches.tsv"
fi
for file in all planes sweep;do
    if diff "../j7/post/$file.tsv" "post/$file.tsv" >"$file.diff";then exit 1;else test "$?" = 1;fi
    cmp "$file.diff" "$expected/$file.diff"
done
cmp supply.tsv "$here/supply.tsv"
echo 'RTD clock artwork, supply memberships, shifted holes and analog comparisons reproduced.'
