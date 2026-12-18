#!/bin/sh
# Run from the trial directory. Keep the U135 DRC, projection, Gerber and drill criteria.
set -eu
test -f .scratch && test -f balanced/.scratch && test -f miss/.scratch || exit 1
here=$(cd "$(dirname "$0")" && pwd)
root=$1
ctrl="$root/worktrees/ctrl-c51/zapote/controller"
src="$ctrl/evidence/c53-order/standard-vias/board"
kpy=${TEMPER_PCBNEW_PYTHON:-/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3}
export KICAD_CONFIG_HOME="$PWD/preparation" LC_ALL=C
run(){
    LC_ALL=en_US.UTF-8 "$kpy" -IB "$@" 2>reader.log || { tail -12 reader.log;exit 1; }
}
mkdir post
cp -R ../j7/revised ../j7/refined ../j7/complete .
sed 's/^for name in .*/for name in ("balanced",):/' "$here/../clock/extract.py" >extract.py
run extract.py "$ctrl"
cmp analog.txt "$here/../clock/nets.tsv"
(
    cd post
    touch .scratch
    cp ../balanced/artwork/controller.drl ../balanced/lands.tsv .
    run ../adapters/drills.py "$src/controller.kicad_pcb" ../../original/controller.kicad_pcb ../balanced/controller.kicad_pcb
    cmp trial.native ../../j7/post/trial.native
    head -41 "$here/../underside/projection.tsv" >projection.tsv
    cat ../balanced/projection.tsv >>projection.tsv
    rustc --edition 2021 -Dwarnings ../adapters/verify.rs -o verify
    ./verify . >solder.tsv
)
for name in all fourth;do
    # Undo only the three new J3.4 endpoint displacements before the original
    # comparison with U114. Require an opening above the U135 value too.
    sed -e 's/23465875/23543875/;s/25212000/25257000/;s/21571000/21610000/' \
        -e 's/1-=32000/1-=77000/;s/1-=21000/1-=60000/' \
        -e 's/assert!(angle>before);/assert!(angle>before \&\& angle.to_degrees()>82.615);/' \
        "../j7/$name.rs" >"$name.rs"
    rustc --edition 2021 -O -Dwarnings "$name.rs" -o "$name"
    "./$name" >"post/$name.tsv"
done
cmp post/all.tsv post/fourth.tsv
cmp balanced/artwork/all-strokes.txt balanced/artwork/in4-strokes.txt
../after_sweep >post/sweep.tsv
../after_antipad >post/antipad.tsv
# U126 validates its control's exact miss. Here the projection of our separate
# failed control is saved in full for the two affected sense-line layers.
sed -e 's/"control"/"miss"/g' \
    -e 's/\[("rtd_sense_n_ext", "In2.Cu")\]/[("rtd_sense_n_ext", "F.Cu"), ("rtd_sense_n_ext", "In2.Cu")]/' \
    "$here/../offset/project.py" >project.py
run project.py
awk 'NR==1 || $1=="balanced" || ($1=="miss" && $2=="rtd_sense_n_ext")' post/planes.tsv >planes.tsv
awk '$1=="balanced" && $2=="J7_SCK"' planes.tsv >j7.tsv
tail -n +2 "$here/../j7/j7.tsv" | cmp - j7.tsv
awk 'NR==1 || $1=="balanced"' holes.tsv >vias.tsv
awk 'NR==1 || $1=="balanced" || $1=="rounded"' post/antipad.tsv >openings.tsv
cp post/solder.tsv .
cp balanced/projection.tsv branches.tsv
awk 'NR==1 || $1=="balanced"' post/sweep.tsv >signals.tsv
for table in ../j7/post/all.tsv post/all.tsv;do
    awk '$1=="balanced" && $3!~/^(rtd_force_[pn]|rtd_sense_[pn]_ext|RTD_SCK|selv_gnd)$/' "$table" >other
    if test "$table" = post/all.tsv;then cmp other reference;else cp other reference;fi
done
awk 'NR==1 || ($1=="balanced" && $3~/^(rtd_force_[pn]|rtd_sense_[pn]_ext|RTD_SCK|selv_gnd)$/)' post/all.tsv >lengths.tsv
