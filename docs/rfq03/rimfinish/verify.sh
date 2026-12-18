#!/bin/sh
# Merge collinear In2 traces. Use the freed bend on B.Cu.
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
test -f .scratch && test -f balanced/.scratch || exit 1
(cd ../rimin2/balanced; shasum -a256 --quiet -c saved.sha256)
(cd balanced; shasum -a256 --quiet -c saved.sha256)
shasum -a256 --quiet -c "$here/boards.sha256" "$here/../rim/readers.sha256"
if diff ../rimin2/balanced/geometry.tsv balanced/geometry.tsv >geometry.diff; then exit 1;else test "$?" = 1;fi
for f in evidence/layout-check.json post/trial.nm post/export.nm post/solder.tsv post/sweep.tsv post/antipad.tsv holes.tsv stitches.tsv post/trial.native post/planes.tsv balanced/projection.tsv balanced/positions.tsv supply.tsv pads.tsv;do
    cmp "$f" "../rimin2/$f"
done
sort ../rimin2/map.txt >prior.txt
sort map.txt >current.txt
cmp prior.txt current.txt
for name in rimin2 rimfinish;do
    for ext in B_Cu.gbl F_Cu.gtl In1_Cu.g1 In2_Cu.g2 In3_Cu.g3 In4_Cu.g4;do
        sed '/^%TF.CreationDate,/d;/^G04 Created by KiCad (PCBNEW 10.0.4) date /d' \
            "../$name/balanced/artwork/controller-$ext" >"$name-$ext"
        if test "$ext" != B_Cu.gbl && test "$ext" != In2_Cu.g2 && test "$name" = rimfinish;then
            cmp "rimin2-$ext" "rimfinish-$ext"
        fi
    done
    sed '/^; DRILL file /d;/^; #@! TF.CreationDate,/d' "../$name/post/controller.drl" >"$name.drl"
done
cmp rimin2.drl rimfinish.drl
shasum -a256 --quiet -c "$here/plots.sha256"
sh "$here/../rim/sweep.sh"
# Start from U262's 524-sample sweep. Retain all 131 points per layer, check
# each exported reference plane against this board and pin results separately.
# shellcheck disable=SC2016
sed -e 's/^here=.*/here=$study/' -e '/^shasum /d' "$here/../finegrid/range.sh" >range.sh
study="$here" sh range.sh >samples.tmp
mv samples.tmp samples.tsv
awk '$2!="B.Cu"' samples.tsv >other-samples.tsv
awk '$2!="B.Cu"' "$here/../rimin2/samples.tsv" >other-prior.tsv
cmp other-samples.tsv other-prior.tsv
awk '$1=="sample" && $2=="B.Cu" {if(NR==FNR){area[$3]=$5;count[$3]=$4;next}
    if (!($3 in area) || $5>area[$3] || $4>count[$3])exit 1
    if ($4!=0 || $5!=0)exit 1
    n++} END{exit n!=131}' "$here/../rimin2/samples.tsv" samples.tsv
awk '!($1=="balanced" && ($2=="B.Cu" || $2=="In2.Cu") && $3=="RIM_SENSE")' ../rimin2/post/all.tsv >prior-nonrim
awk '!($1=="balanced" && ($2=="B.Cu" || $2=="In2.Cu") && $3=="RIM_SENSE")' post/all.tsv >new-nonrim
cmp prior-nonrim new-nonrim
awk '$1=="balanced" && $3=="RIM_SENSE" {if ($2=="B.Cu" && $4==10 && $5==18.563533) rear++;
    if ($2=="In2.Cu" && $4==10 && $5==5.214214) inner++} END{exit rear!=1 || inner!=1}' post/all.tsv
(cd balanced;shasum -a256 --quiet -c saved.sha256)
