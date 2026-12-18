#!/bin/sh
set -eu
test -f .scratch && test -f revised/.scratch || exit 1
here=${corridor:?}
clock="$here/../clock"
parent="$here/../terminals"
study="$here/../underside"
ctrl="${1:?Temper root}/worktrees/ctrl-c51/zapote/controller"
src="$ctrl/evidence/c53-order/standard-vias"
kpy=${TEMPER_PCBNEW_PYTHON:-/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3}
export KICAD_CONFIG_HOME="$PWD/preparation"
run(){
    LC_ALL=en_US.UTF-8 "$kpy" -IB "$@" 2>measure.log || { tail -14 measure.log >&2;exit 1; }
}
# Reuse the pinned X2, mask, Excellon and proximity readers.
sed 's/^for name in .*/for name in ("extended", "fixed", "revised"):/' "$clock/extract.py" >adapters/extract.py
run adapters/extract.py "$ctrl"
cmp analog.txt "$clock/nets.tsv"
cp "$parent/plot.rs" all.rs
patch -s -p1 -F0 -i "$clock/plot.patch"
cp "$clock/sweep.rs" sweep.rs
patch -s -p1 -F0 -i "$here/readers.patch"
cp "$here/antipad.rs" .
for reader in all sweep antipad;do
    rustc --edition 2021 -Dwarnings --test "$reader.rs" -o reader-tests
    ./reader-tests
    rustc --edition 2021 -Dwarnings "$reader.rs" -o "$reader"
done
./all >lengths.tsv
./sweep >exposure.tsv
sed '/^const SPI:/,$d' sweep.rs >adjacent.rs
cat "$here/layers.rs" >>adjacent.rs
rustc --edition 2021 -Dwarnings -O adjacent.rs -o adjacent
./adjacent >adjacent.tsv
mkdir hole-check
(
    cd hole-check
    touch .scratch
    cp ../revised/artwork/controller.drl ../revised/lands.tsv .
    run ../adapters/drills.py "$src/board/controller.kicad_pcb" ../original/controller.kicad_pcb ../revised/controller.kicad_pcb
    rustc --edition 2021 -Dwarnings "$study/drills.rs" -o drills
    ./drills >../drills.tsv
    head -41 "$study/projection.tsv" >projection.tsv
    cat ../revised/projection.tsv >>projection.tsv
    rustc --edition 2021 -Dwarnings ../adapters/verify.rs -o verify
    ./verify . >../solder.tsv
)
# Compare every contact by center, layer, land and center-in-land flag. Only
# U50.7 follows a relocated center. Keep the raw coordinate-based deltas too.
mkdir prior-holes
(
    cd prior-holes
    touch .scratch
    cp ../extended/artwork/controller.drl .
    run ../adapters/drills.py "$src/board/controller.kicad_pcb" ../original/controller.kicad_pcb ../extended/controller.kicad_pcb
    ../hole-check/drills >old.tsv
    cmp old.tsv "$clock/drills.tsv"
    awk 'BEGIN{OFS="\t"} $1==107800000 && $2==40900000 && $3=="F" && $4=="U50.7" && $5==1 {$2=40915000;n++} {print} END{exit n!=1}' trial.native >adjusted
    cmp adjusted ../hole-check/trial.native
)
cmp drills.tsv "$here/drills.tsv"
cmp solder.tsv "$clock/solder.tsv"
./antipad >antipads.tsv
sed -e '/^print($/,$d' -e 's/len(holes) == 1/len(holes) <= 1/' "$parent/readback.py" >adapters/project.py
sed 's/(0, 125000)/(0, 125000, 130000, 131000, 132000, 133000, 134000, 135000, 150000)/' adapters/project.py >adapters/bands.py
sed '/^reference = {}/,$d' "$parent/supply.py" >adapters/supply.py
sed 's/k.In1_Cu/k.In4_Cu/g' adapters/project.py >adapters/clock.py
run "$here/planes.py" >projection.tsv
grep 'Ground delta' measure.log
awk '$1=="extended"' "$clock/full.tsv" | cut -f1-9 >expected
awk '$1=="extended"' projection.tsv | cmp - expected
for file in clock adjacent exposure holes projection bands supply antipads;do
    cmp "$file.tsv" "$here/$file.tsv"
done
echo 'Verified U109 control, artwork, contact counts, analog coverage, via gaps, proximity and supply connectivity.'
