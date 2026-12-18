#!/bin/sh
# In the trial directory containing center/, narrow/ and oblong/. Regenerate all
# openings and compare each copper layer with the rim route's plots.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
parent=$1
export KICAD_CONFIG_HOME="$parent/preparation"
mkdir plots
cd plots
mkdir -p source/stencil source/mounts
cp "$here/../mounts/artwork.py" source/mounts/
sed 's/("R8", "trial", "moved", "j7")/("rim", "center", "narrow", "oblong")/' "$here/../stencil/readback.py" >source/stencil/readback.py
for name in rim center narrow oblong;do
    orig="../$name/balanced"
    if test "$name" = rim;then orig="$parent/balanced";fi
    (cd "$orig";shasum -a256 --quiet -c saved.sha256)
    mkdir "$name"
    cp "$orig"/controller.kicad_* "$name/"
    (
        cd "$name"
        kicad-cli pcb export gerbers -l F.Mask,B.Mask,F.Paste,B.Paste -o art/ controller.kicad_pcb >plot.log
        kicad-cli pcb export drill --excellon-separate-th --drill-origin absolute --excellon-units mm -o art/ controller.kicad_pcb >>plot.log
    )
    cp "$parent/post/trial.nm" "$name.nm"
    cp "$parent/post/trial.native" "$name.native"
    for layer in F_Cu.gtl In1_Cu.g1 In2_Cu.g2 In3_Cu.g3 In4_Cu.g4 B_Cu.gbl;do
        sed -e '/^%TF.CreationDate,/d' -e '/^G04 Created by KiCad/d' "$orig/artwork/controller-$layer" >"$name.$layer"
        cmp "rim.$layer" "$name.$layer"
    done
done
python3 -IB source/stencil/readback.py
sed 's/  joined[.]/  rim./' "$here/../joinart/inputs.sha256" | shasum -a256 --quiet -c -
# Reuse the full via-to-land comparison. Only the expected windows change.
sed -e 's/\["R8", "trial", "moved", "j7"\]/["rim","center","narrow","oblong"]/' \
    -e 's/"moved" | "j7"/"rim" | "center" | "narrow" | "oblong"/' \
    -e 's/if dy == 1400000/if board == "rim" \&\& dy == 1400000/' \
    -e '/if id == "U4.41" {/,/^        } else {/s/w: 900000,/w: if board == "oblong" {960000} else if board == "narrow" {840000} else {900000},/' \
    -e '/if id == "U4.41" {/,/^        } else {/s/h: 900000,/h: if board == "oblong" {843750} else if board == "narrow" {840000} else {900000},/' \
    "$here/../stencil/inspect.rs" >inspect.rs
rustc --edition 2021 -Dwarnings -O inspect.rs -o inspect
./inspect >all-contacts.tsv
# Retain the original three-layout ledger for independent U234 replay.
awk '$1!="oblong"' all-contacts.tsv >contacts.tsv
shasum -a256 --quiet -c "$here/oblong.sha256"
