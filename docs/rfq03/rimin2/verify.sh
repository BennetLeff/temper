#!/bin/sh
# Only the eleven In2 signal segments can differ.
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
test -f .scratch && test -f balanced/.scratch || exit 1
(cd ../rimrear/balanced; shasum -a256 --quiet -c saved.sha256)
(cd balanced; shasum -a256 --quiet -c saved.sha256)
shasum -a256 --quiet -c "$here/boards.sha256" "$here/../rim/readers.sha256"
if diff ../rimrear/balanced/geometry.tsv balanced/geometry.tsv >geometry.diff; then exit 1;else test "$?" = 1;fi
for f in evidence/layout-check.json post/trial.nm post/export.nm post/solder.tsv post/sweep.tsv post/antipad.tsv holes.tsv stitches.tsv post/trial.native post/planes.tsv balanced/projection.tsv balanced/positions.tsv supply.tsv pads.tsv;do
    cmp "$f" "../rimrear/$f"
done
sort ../rimrear/map.txt >prior.txt
sort map.txt >current.txt
cmp prior.txt current.txt
for name in rimrear rimin2;do
    for ext in B_Cu.gbl F_Cu.gtl In1_Cu.g1 In2_Cu.g2 In3_Cu.g3 In4_Cu.g4;do
        sed '/^%TF.CreationDate,/d;/^G04 Created by KiCad (PCBNEW 10.0.4) date /d' \
            "../$name/balanced/artwork/controller-$ext" >"$name-$ext"
        if test "$ext" != In2_Cu.g2 && test "$name" = rimin2;then
            cmp "rimrear-$ext" "rimin2-$ext"
        fi
    done
    sed '/^; DRILL file /d;/^; #@! TF.CreationDate,/d' "../$name/post/controller.drl" >"$name.drl"
done
cmp rimrear.drl rimin2.drl
shasum -a256 --quiet -c "$here/plots.sha256"
sh "$here/../rim/sweep.sh"
# Start from U262's 524-sample sweep. Retain all 131 points per layer, check
# each exported reference plane against this board and pin results separately.
# shellcheck disable=SC2016
sed -e 's/^here=.*/here=$study/' -e '/^shasum /d' "$here/../finegrid/range.sh" >range.sh
study="$here" sh range.sh >samples.tsv
awk '$2!="In2.Cu"' samples.tsv >other-samples.tsv
awk '$2!="In2.Cu"' "$here/../rimrear/samples.tsv" >other-prior.tsv
cmp other-samples.tsv other-prior.tsv
awk '$1=="sample" && $2=="In2.Cu" {if(NR==FNR){area[$3]=$5;count[$3]=$4;next}
    if (!($3 in area) || $5>area[$3] || $4>count[$3])exit 1
    if ($4!=0 || $5!=0)exit 1
    n++} END{exit n!=131}' "$here/../rimrear/samples.tsv" samples.tsv
sed '/^balanced[[:space:]]In2.Cu[[:space:]]RIM_SENSE[[:space:]]/d' ../rimrear/post/all.tsv >prior-nonrim
sed '/^balanced[[:space:]]In2.Cu[[:space:]]RIM_SENSE[[:space:]]/d' post/all.tsv >new-nonrim
cmp prior-nonrim new-nonrim
(cd balanced;shasum -a256 --quiet -c saved.sha256)
