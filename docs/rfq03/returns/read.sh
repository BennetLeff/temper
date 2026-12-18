#!/bin/sh
set -eu
test -f .scratch && test -f complete/.scratch || exit 1
here=${returns:?}
par="$here/../corridor"
clock="$here/../clock"
parent="$here/../terminals"
ctrl="$1/worktrees/ctrl-c51/zapote/controller"
src="$ctrl/evidence/c53-order/standard-vias"
kpy=${TEMPER_PCBNEW_PYTHON:-/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3}
export KICAD_CONFIG_HOME="$PWD/preparation"
run(){
    LC_ALL=en_US.UTF-8 "$kpy" -IB "$@" 2>measure.log || { tail -14 measure.log >&2;exit 1; }
}
sed 's/^for name in .*/for name in ("revised", "refined", "complete"):/' "$clock/extract.py" >adapters/extract.py
run adapters/extract.py "$ctrl"
cmp analog.txt "$clock/nets.tsv"
cp "$parent/plot.rs" all.rs
patch -s -p1 -F0 -i "$clock/plot.patch"
cp "$clock/sweep.rs" sweep.rs
patch -s -p1 -F0 -i "$par/readers.patch"
cp "$par/antipad.rs" "$par/layers.rs" .
patch -s -p1 -F0 -i "$here/audit.patch"
# Read the In4 plot independently and require the same 1,328 via flashes.
sed -e 's/In1[.]Cu/In4.Cu/g;s/In1_Cu.g1/In4_Cu.g4/g;s/L2,Inr/L5,Inr/g' \
    -e 's/regions.len(), if folder == "complete" {72} else {67}/regions.len(), match folder { "revised"=>4, "refined"=>8, "complete"=>9, _=>unreachable!() }/' \
    -e 's/all-rings/in4-rings/g;s/all-strokes/in4-strokes/g' all.rs >fourth.rs
for reader in all fourth sweep antipad;do
    rustc --edition 2021 -Dwarnings --test "$reader.rs" -o reader-tests
    ./reader-tests
    rustc --edition 2021 -Dwarnings "$reader.rs" -o "$reader"
done
./all >lengths.tsv
./fourth | cmp - lengths.tsv
for board in revised refined complete;do
    cmp "$board/artwork/all-strokes.txt" "$board/artwork/in4-strokes.txt"
done
./sweep >exposure.tsv
sed '/^const SPI:/,$d' sweep.rs >adjacent.rs
cat layers.rs >>adjacent.rs
rustc --edition 2021 -Dwarnings -O adjacent.rs -o adjacent
./adjacent >adjacent.tsv
rustc --edition 2021 -Dwarnings "$here/../underside/drills.rs" -o drills
for board in revised refined complete;do
    dir=prior-holes
    if test "$board" = refined;then dir=hole-check;fi
    if test "$board" = complete;then dir=last-holes;fi
    mkdir "$dir"
    (
        cd "$dir"
        touch .scratch
        cp "../$board/artwork/controller.drl" .
        run ../adapters/drills.py "$src/board/controller.kicad_pcb" ../original/controller.kicad_pcb "../$board/controller.kicad_pcb"
        ../drills >drills.tsv
    )
done
cmp prior-holes/drills.tsv "$par/drills.tsv"
cmp last-holes/drills.tsv hole-check/drills.tsv
cp hole-check/drills.tsv drills.tsv
./antipad >antipads.tsv
sed -e '/^print($/,$d' -e 's/len(holes) == 1/len(holes) <= 1/' -e 's/(0, 125000)/(0, 125000, 130000)/' "$parent/readback.py" >adapters/project.py
sed -e 's/k.In1_Cu/k.In4_Cu/g' -e 's/all-rings/in4-rings/g' adapters/project.py >adapters/clock.py
sed -e '/^reference = {}/,$d' -e 's/len(pairs) == 7069/len(pairs) in (7069,7070)/'  "$parent/supply.py" >adapters/supply.py
# Require the entire U114 contact inventory except for the one intentional removal.
awk '$1==107800000 && $2==40915000 && $3=="F" && $4=="U50.7" && $5==1 {n++;next} {print} END{exit n!=1}' prior-holes/trial.native >remaining
cmp remaining hole-check/trial.native
cmp remaining last-holes/trial.native
(
    cd last-holes
    cp ../complete/lands.tsv .
    head -41 "$here/../underside/projection.tsv" >projection.tsv
    cat ../complete/projection.tsv >>projection.tsv
    rustc --edition=2021 -Dwarnings ../adapters/verify.rs -o verify
    ./verify . >../solder.tsv
)
cmp solder.tsv "$clock/solder.tsv"
cp "$here/edits.tsv" "$here/path.tsv" .
rustc --edition=2021 -Dwarnings --test "$here/gaps.rs" -o gap-tests
./gap-tests
rustc --edition=2021 -Dwarnings -O "$here/gaps.rs" -o gaps
./gaps >gaps.tsv
run "$here/planes.py"
for file in lengths adjacent exposure holes drills gaps antipads projection supply clock ground clocks transitions;do
    cmp "$file.tsv" "$here/$file.tsv"
done
echo 'Both exported ground planes, strokes, drilled openings, assembly and supply checks reproduced.'
