#!/bin/sh
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
prior=$1
shasum -a256 --quiet -c "$here/outputs.sha256"
cmp plots/contacts.tsv "$here/../viafan/contacts.tsv"
for ext in F_Paste.gtp F_Mask.gts;do
    sed -e 's/X179964102Y-29058346D03/X180009102Y-29058346D03/' \
        -e 's/X181614102Y-29058346D03/X181659102Y-29058346D03/' \
        -e 's/X177534026Y-41003678D03/X177634026Y-40953678D03/' \
        -e 's/X177534026Y-39353678D03/X177634026Y-39303678D03/' \
        "$prior/plots/oblong.$ext" >translated
    cmp translated "plots/oblong.$ext"
done
for ext in B_Mask.gbs B_Paste.gbp NPTH.drl;do
    cmp "$prior/plots/oblong.$ext" "plots/oblong.$ext"
done
sed '1,2d;/^fn inspect(/,$d' "$here/../stencil/inspect.rs" >shapes.rs
sed 's/moved.len(), 27/moved.len(), 33/' "$here/../viafan/mask.rs" >mask.rs
cp plots/rim.art plots/rim.nm "$here/../viafan/nets.rs" .
cat "$here/../maskmoves/moves.tsv" "$here/moves.tsv" >moves.tsv
rustc --edition 2021 -O -Dwarnings mask.rs -o masks
./masks >mask.tsv
rustc --edition 2021 -O -Dwarnings nets.rs -o nets
./nets >nets.tsv
sed 's/X182600000Y-29300000D03/X182720000Y-29420000D03/' "$prior/plots/oblong.In3_Cu.g3" |cmp - plots/oblong.In3_Cu.g3
sed 's/^X182[.]6Y-29[.]3$/X182.72Y-29.42/' "$prior/plots/oblong.PTH.drl" |sort >translated
sort plots/oblong.PTH.drl |cmp - translated
for f in mask.tsv grid.tsv nets.tsv;do cmp "$f" "$here/$f";done
echo 'U325 verified the four relocated paste and mask openings and one shifted drill.'
