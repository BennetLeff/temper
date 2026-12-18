#!/bin/sh
# Independent recheck of the four saved boards. No DRC or plot regeneration.
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
base="$here/../maskfit"
relief="$here/../relief"
test -f .scratch && test -f balanced/.scratch || exit 1
for folder in "$here" "$base" "$relief" "$here/../register";do
    (cd "$folder"; shasum -a 256 --quiet -c results.sha256)
done
for case in register rescue maskfit joined;do
    (cd "../$case/balanced"; shasum -a 256 --quiet -c saved.sha256)
done
shasum -a256 --quiet -c "$here/geometry.sha256"
shasum -a256 --quiet -c "$here/../angular/readers.sha256"
kpy=${TEMPER_PCBNEW_PYTHON:-/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3}
export KICAD_CONFIG_HOME="$PWD/preparation"
LC_ALL=en_US.UTF-8 "$kpy" -IB "$here/snapshot.py" 2>snapshot.log || { tail snapshot.log;exit 1; }
rustc --edition 2021 -Dwarnings --test "$here/compare.rs" -o tests
./tests
rustc --edition 2021 -Dwarnings "$here/compare.rs" -o compare
./compare >items.tsv
cmp items.tsv "$here/items.tsv"
# The difference from either parent must match the other parent's original
# delta from U193, including all net lengths read back from the copper plots.
delta(){
    if diff "$1" "$2" >actual.diff;then exit 1;else test "$?" = 1;fi
    cmp actual.diff "$3"
}
for f in post/all.tsv post/trial.nm post/export.nm balanced/geometry.tsv;do
    name=${f##*/}
    out=${name%.tsv}.diff
    delta "../maskfit/$f" "$f" "$relief/$out"
    delta "../rescue/$f" "$f" "$base/$out"
done
for f in post/solder.tsv post/sweep.tsv post/antipad.tsv holes.tsv stitches.tsv post/trial.native post/planes.tsv balanced/projection.tsv;do
    cmp "../rescue/$f" "$f"
done
cmp supply.tsv ../maskfit/supply.tsv
cmp rim.tsv "$base/rim.tsv"
cmp pads.tsv "$base/pads.tsv"
delta ../rescue/evidence/layout-check.json evidence/layout-check.json "$base/layout-check.json.diff"
sort ../rescue/map.txt >prior.txt
sort map.txt >joined.txt
delta prior.txt joined.txt "$base/map.diff"
for study in ../rescue .;do
    sed -e '/^; DRILL file /d' -e '/^; #@! TF.CreationDate,/d' "$study/post/controller.drl" >holes.drl
    if test "$study" = .;then delta prior.drl holes.drl "$base/drills.diff";else mv holes.drl prior.drl;fi
done
