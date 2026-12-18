#!/bin/sh
# Compare U240 and U251. Only the In1 ground artwork may change.
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
test -f .scratch && test -f balanced/.scratch || exit 1
(cd "$here";shasum -a256 --quiet -c results.sha256)
(cd ../rimnext/balanced;shasum -a256 --quiet -c saved.sha256)
(cd balanced;shasum -a256 --quiet -c saved.sha256)
shasum -a256 --quiet -c "$here/boards.sha256" "$here/../rim/readers.sha256"
if diff ../rimnext/evidence/layout-check.json evidence/layout-check.json >layout.diff;then
    exit 1
else
    test "$?" = 1
fi
cmp layout.diff "$here/layout.diff"
for f in balanced/geometry.tsv post/all.tsv post/trial.nm post/export.nm post/solder.tsv post/sweep.tsv post/antipad.tsv holes.tsv stitches.tsv post/trial.native post/planes.tsv balanced/projection.tsv balanced/positions.tsv supply.tsv pads.tsv;do
    cmp "$f" "../rimnext/$f"
done
sort ../rimnext/map.txt >prior.txt
sort map.txt >current.txt
cmp prior.txt current.txt
for name in rimnext rimfront;do
    for ext in B_Cu.gbl F_Cu.gtl In1_Cu.g1 In2_Cu.g2 In3_Cu.g3 In4_Cu.g4;do
        sed '/^%TF.CreationDate,/d;/^G04 Created by KiCad (PCBNEW 10.0.4) date /d' \
            "../$name/balanced/artwork/controller-$ext" >"$name-$ext"
        if test "$ext" != In1_Cu.g1 && test "$name" = rimfront;then
            cmp "rimnext-$ext" "rimfront-$ext"
        fi
    done
    sed '/^; DRILL file /d;/^; #@! TF.CreationDate,/d' "../$name/post/controller.drl" >"$name.drl"
done
cmp rimnext.drl rimfront.drl
shasum -a256 --quiet -c "$here/plots.sha256"
export KICAD_CONFIG_HOME="$PWD/preparation"
kpy=${TEMPER_PCBNEW_PYTHON:-/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3}
LC_ALL=en_US.UTF-8 "$kpy" -IB "$here/projection.py" >rim-planes.tsv 2>plane.log || { tail plane.log;exit 1; }
for f in rim-planes.tsv sensitivity.tsv plane-area.tsv;do
    cmp "$f" "$here/$f"
done
(cd balanced;shasum -a256 --quiet -c saved.sha256)
