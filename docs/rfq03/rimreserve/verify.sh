#!/bin/sh
# The only differing copper may be local to In1 and In2.
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
test -f .scratch && test -f balanced/.scratch || exit 1
(cd ../rimfront/balanced; shasum -a256 --quiet -c saved.sha256)
(cd balanced; shasum -a256 --quiet -c saved.sha256)
shasum -a256 --quiet -c "$here/boards.sha256" "$here/../rim/readers.sha256"
if diff ../rimfront/balanced/geometry.tsv balanced/geometry.tsv >geometry.diff; then exit 1;else test "$?" = 1;fi
for f in evidence/layout-check.json post/all.tsv post/trial.nm post/export.nm post/solder.tsv post/sweep.tsv post/antipad.tsv holes.tsv stitches.tsv post/trial.native post/planes.tsv balanced/projection.tsv balanced/positions.tsv supply.tsv pads.tsv;do
    cmp "$f" "../rimfront/$f"
done
sort ../rimfront/map.txt >prior.txt
sort map.txt >current.txt
cmp prior.txt current.txt
for name in rimfront rimreserve;do
    for ext in B_Cu.gbl F_Cu.gtl In1_Cu.g1 In2_Cu.g2 In3_Cu.g3 In4_Cu.g4;do
        sed '/^%TF.CreationDate,/d;/^G04 Created by KiCad (PCBNEW 10.0.4) date /d' \
            "../$name/balanced/artwork/controller-$ext" >"$name-$ext"
        if test "$ext" != In1_Cu.g1 && test "$ext" != In2_Cu.g2 && test "$name" = rimreserve;then
            cmp "rimfront-$ext" "rimreserve-$ext"
        fi
    done
    sed '/^; DRILL file /d;/^; #@! TF.CreationDate,/d' "../$name/post/controller.drl" >"$name.drl"
done
cmp rimfront.drl rimreserve.drl
shasum -a256 --quiet -c "$here/plots.sha256"
sh "$here/../rim/sweep.sh"
cmp clearance.tsv "$here/../rimnext/clearance.tsv"
# Start from U262's 524-sample sweep. Retain all 131 points per layer, check
# each exported reference plane against this board and pin results separately.
# shellcheck disable=SC2016
sed -e 's/^here=.*/here=$study/' -e '/^shasum /d' "$here/../finegrid/range.sh" >range.sh
study="$here" sh range.sh >samples.tsv
for file in samples.tsv "$here/../finegrid/clearance.tsv";do
    awk '$2 != "In2.Cu"' "$file" >"other-${file##*/}"
done
cmp other-samples.tsv other-clearance.tsv
awk '$2=="In2.Cu" && $1=="sample" && $3<42000 && $4==0 {n++} END{exit n!=42}' samples.tsv
(cd balanced;shasum -a256 --quiet -c saved.sha256)
