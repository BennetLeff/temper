#!/bin/sh
# Rerun inside the retained rimnext/ trial. Compare the actual U225 and U240 files.
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
test -f .scratch && test -f balanced/.scratch || exit 1
(cd "$here"; shasum -a256 --quiet -c results.sha256)
(cd ../rim/balanced; shasum -a256 --quiet -c saved.sha256)
(cd balanced; shasum -a256 --quiet -c saved.sha256)
shasum -a256 --quiet -c "$here/geometry.sha256"
shasum -a256 --quiet -c "$here/../rim/readers.sha256"
for f in balanced/geometry.tsv post/all.tsv evidence/layout-check.json;do
    name=${f##*/}
    if diff "../rim/$f" "$f" >actual.diff;then exit 1;else test "$?" = 1;fi
    cmp actual.diff "$here/${name%.tsv}.diff"
done
for f in post/trial.nm post/export.nm post/solder.tsv post/sweep.tsv post/antipad.tsv holes.tsv stitches.tsv post/trial.native post/planes.tsv balanced/projection.tsv balanced/positions.tsv supply.tsv pads.tsv; do
    cmp "$f" "../rim/$f"
done
sort ../rim/map.txt >prior.txt
sort map.txt >current.txt
cmp prior.txt current.txt
# Require matching four unedited layers and drill exports. Pin both B.Cu
# and In4 plots separately, retaining local track changes and all refill differences.
for name in rim rimnext;do
    for ext in B_Cu.gbl F_Cu.gtl In1_Cu.g1 In2_Cu.g2 In3_Cu.g3 In4_Cu.g4; do
        sed '/^%TF.CreationDate,/d;/^G04 Created by KiCad (PCBNEW 10.0.4) date /d' \
            "../$name/balanced/artwork/controller-$ext" >"$name-$ext"
        if test "$ext" = B_Cu.gbl || test "$ext" = In4_Cu.g4;then
            test -s "$name-$ext"
        elif test "$name" = rimnext;then
            cmp "rim-$ext" "rimnext-$ext"
        fi
    done
    sed '/^; DRILL file /d;/^; #@! TF.CreationDate,/d' "../$name/post/controller.drl" >"$name.drl"
done
cmp rim.drl rimnext.drl
shasum -a256 --quiet -c "$here/plots.sha256"
sh "$here/../rim/sweep.sh"
cmp clearance.tsv "$here/clearance.tsv"
export KICAD_CONFIG_HOME="$PWD/preparation"
kpy=${TEMPER_PCBNEW_PYTHON:-/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3}
LC_ALL=en_US.UTF-8 "$kpy" -IB "$here/projection.py" >rim-planes.tsv 2>plane.log || { tail plane.log;exit 1; }
cmp rim-planes.tsv "$here/rim-planes.tsv"
cmp back.tsv "$here/back.tsv"
cmp cross.tsv "$here/cross.tsv"
