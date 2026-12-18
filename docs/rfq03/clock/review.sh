#!/bin/sh
set -eu
test -f .scratch && test -f candidate/.scratch || exit 1
here=${followup:?}
parent="$here/../terminals"
study="$here/../underside"
ctrl="${1:?Temper root}/worktrees/ctrl-c51/zapote/controller"
src="$ctrl/evidence/c53-order/standard-vias"
kpy=${TEMPER_PCBNEW_PYTHON:-/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3}
export KICAD_CONFIG_HOME="$PWD/preparation"
run(){
    LC_ALL=en_US.UTF-8 "$kpy" -IB "$@" 2>measure.log || { tail -14 measure.log >&2;exit 1; }
}
run "$here/extract.py" "$ctrl"
cmp analog.txt "$here/nets.tsv"
rustc --edition 2021 -Dwarnings --test "$here/sweep.rs" -o sweep-tests
./sweep-tests
rustc --edition 2021 -Dwarnings "$here/sweep.rs" -o sweep
./sweep >exposure.tsv
# Only the scratch adapter changes. Extend the pinned reader to every net and In3.
cp "$parent/plot.rs" all.rs
patch -s -p1 -F0 -i "$here/plot.patch"
rustc --edition 2021 -Dwarnings all.rs -o all
./all >lengths-all.tsv
sed -e '/^print($/,$d' -e 's/len(holes) == 1/len(holes) <= 1/' "$parent/readback.py" >adapters/project.py
sed 's/200000, True/205000, True/' adapters/project.py >adapters/edge.py
grep -Fq '205000, True' adapters/edge.py
sed '/^reference = {}/,$d' "$parent/supply.py" >adapters/supply.py
run "$here/planes.py" >full.tsv
# Fresh Excellon centers and 20 unchanged mask apertures.
mkdir hole-check
(
    cd hole-check
    touch .scratch
    cp ../candidate/artwork/controller.drl ../candidate/lands.tsv .
    run ../adapters/drills.py "$src/board/controller.kicad_pcb" ../original/controller.kicad_pcb ../candidate/controller.kicad_pcb
    rustc --edition 2021 -Dwarnings "$study/drills.rs" -o drills
    ./drills >../drills.tsv
    head -41 "$study/projection.tsv" >projection.tsv
    cat ../candidate/projection.tsv >>projection.tsv
    rustc --edition 2021 -Dwarnings ../adapters/verify.rs -o verify
    ./verify . >../solder.tsv
)
head -1 "$here/../margins/projection.tsv" >returns.tsv
for case in short edge candidate extended;do
    awk -v mode="$case" 'BEGIN{OFS="\t"} {$1=mode; print}' "$case/projection.tsv" >>returns.tsv
done
for file in exposure holes full supply drills solder returns;do
    cmp "$file.tsv" "$here/$file.tsv"
done
echo 'Reproduced all analog projections, track and via readback, drill contacts, exposure and supply comparisons.'
sed -e 's/for grow in (0, 125000):/for grow in (125000,):/' -e 's/        measures.extend.*/        return actual/' -e '/^    return len(lines)/d' adapters/project.py >adapters/locations.py
run "$here/locations.py" >gaps.tsv
cmp gaps.tsv "$here/gaps.tsv"
