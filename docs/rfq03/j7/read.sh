#!/bin/sh
set -eu
export LC_ALL=C
test -f .scratch && test -f j7/balanced/.scratch || exit 1
here=$(cd "$(dirname "$0")" && pwd)
src="$1/worktrees/ctrl-c51/zapote/controller/evidence/c53-order/standard-vias"
kpy=${TEMPER_PCBNEW_PYTHON:-/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3}
run(){
    LC_ALL=en_US.UTF-8 "$kpy" -IB "$@" 2>reader.log || { tail -12 reader.log;exit 1; }
}
cd j7
export KICAD_CONFIG_HOME="$PWD/preparation"
cp -R ../moved/revised ../moved/refined ../moved/complete ../moved/control .
mkdir post
run adapters/offset.py "$1/worktrees/ctrl-c51/zapote/controller"
cmp analog.txt ../analog.txt
(
    cd post
    touch .scratch
    cp ../balanced/artwork/controller.drl .
    run ../adapters/drills.py "$src/board/controller.kicad_pcb" ../../original/controller.kicad_pcb ../balanced/controller.kicad_pcb
    awk '$1==97500000 && $2==55300000 && $4=="U38.1" && $5==0 {n++;next} {print} END{exit n!=1}' ../../moved/post/trial.native | cmp - trial.native
    awk 'BEGIN{OFS="\t"} $1=="hole" && $2=="J7_SCK" && $3==97500000 && $4==55300000 {$3=97950000;$4=55550000;n++} {print} END{exit n!=1}' ../../moved/post/trial.nm | sort >expected
    sort trial.nm | cmp - expected
)
# The five new zone outlines change region counts on the two reference layers.
sed 's/{72} else/{74} else/' ../after_all.rs >all.rs
sed 's/"balanced"=>9,/"balanced"=>12,/' ../after_fourth.rs >fourth.rs
for name in all fourth;do
    rustc --edition 2021 -O -Dwarnings "$name.rs" -o "$name"
    "./$name" >"post/$name.tsv"
done
cmp post/all.tsv post/fourth.tsv
cmp balanced/artwork/all-strokes.txt balanced/artwork/in4-strokes.txt
../after_sweep >post/sweep.tsv
../after_antipad >post/antipad.tsv
run "$here/../offset/project.py"
for file in planes all;do
    awk '$1!="balanced" || ($2!="J7_SCK" && $3!="J7_SCK")' "../moved/post/$file.tsv" >expected
    awk '$1!="balanced" || ($2!="J7_SCK" && $3!="J7_SCK")' "post/$file.tsv" | cmp - expected
done
awk 'NR==1 || ($1=="balanced" && $2=="J7_SCK")' post/planes.tsv >j7.tsv
awk '$1=="balanced" && $3=="J7_SCK"' post/all.tsv >lengths.tsv
cmp post/antipad.tsv ../moved/post/antipad.tsv
cmp post/sweep.tsv ../moved/post/sweep.tsv
cmp j7.tsv "$here/j7.tsv"
cmp lengths.tsv "$here/lengths.tsv"
