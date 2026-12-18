#!/bin/sh
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
prior=$1
shasum -a256 --quiet -c "$here/outputs.sha256"
for f in oblong.F_Paste.gtp oblong.F_Mask.gts oblong.B_Mask.gbs oblong.B_Paste.gbp oblong.NPTH.drl contacts.tsv;do
    cmp "$prior/plots/$f" "plots/$f"
done
sed 's/^X36[.]2Y-52[.]3$/X36.335Y-52.165/' "$prior/plots/oblong.PTH.drl" |sort >translated
sort plots/oblong.PTH.drl|cmp - translated
sed '1,2d;/^fn inspect(/,$d' "$here/../stencil/inspect.rs" >shapes.rs
sed 's/moved.len(), 27/moved.len(), 34/' "$here/../viafan/mask.rs" >mask.rs
cp plots/rim.art plots/rim.nm "$here/../viafan/nets.rs" .
cat "$here/../maskmoves/moves.tsv" "$here/../rimland/moves.tsv" "$here/../maskreserve/moves.tsv" >moves.tsv
rustc --edition 2021 -O -Dwarnings mask.rs -o masks
./masks >mask.tsv
rustc --edition 2021 -O -Dwarnings nets.rs -o nets
./nets >nets.tsv
for f in mask.tsv grid.tsv nets.tsv;do cmp "$f" "$here/../maskreserve/$f";done
sh "$here/../registerdisk/run.sh" "$PWD/plots" >actual.tsv
cmp actual.tsv "$here/continuous.tsv"
echo 'U337 verified unchanged paste and mask, one shifted drill and the predicted registration envelope.'
