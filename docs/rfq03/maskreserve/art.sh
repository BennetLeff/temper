#!/bin/sh
# U325 openings, two appearances of the center in different source records.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
mkdir art
cd art
for f in rim.art rim.nm;do
    awk 'BEGIN{FS=OFS="\t"} $3==36200000 && $4==52300000 {
        if(!(($1=="hole" && $2=="ct_mon") || ($1=="ViaDrill" && $2=="Plated" && $5==300000)))exit 1
        $3=36335000;$4=52165000;n++
    } {print}END{if(n!=1)exit 1}' "$1/plots/$f" >"$f"
done
sed '1,2d;/^fn inspect(/,$d' "$here/../stencil/inspect.rs" >shapes.rs
sed 's/moved.len(), 27/moved.len(), 34/' "$here/../viafan/mask.rs" >mask.rs
cat "$here/../maskmoves/moves.tsv" "$here/../rimland/moves.tsv" "$here/moves.tsv" >moves.tsv
cp "$here/../viafan/nets.rs" .
rustc --edition 2021 -O -Dwarnings mask.rs -o masks
./masks >mask.tsv 2>mask.log
rustc --edition 2021 -O -Dwarnings nets.rs -o nets
./nets >nets.tsv 2>nets.log
