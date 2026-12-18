#!/bin/sh
# Reuse U403 inventory, the normalized paste readback and U274's polygon reader.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
a=$1
b=$2
sh "$here/../stitchedmask/run.sh" "$a" "$b"
cmp plots.tsv "$here/../stitchedmask/plots.tsv"
cmp limits.tsv "$here/../stitchedmask/limits.tsv"
cp "$a/plots/rim.art" baseline.art
cp "$a/plots/rim.F_Paste.gtp" baseline.gtp
cp "$a/plots/rim.B_Paste.gbp" baseline.gbp
for file in F_Paste.gtp B_Paste.gbp;do
    sed '/^%TF.CreationDate,/d;/^G04 Created by KiCad/d' "$b/plotted/art/controller-$file" >"$file"
done
shasum -a256 --quiet -c "$here/baseline.sha256"
cmp baseline.gbp B_Paste.gbp
awk -f "$here/../clockstitch/paste.awk" F_Paste.gtp | cmp - "$b/plotted/actual"
cp "$here/priority.rs" .
sed -n '/^fn first_pair(/,/^}/p' "$here/../maskerror/error.rs" >threshold.rs
# U357 orders each column top to bottom. U337's rectangular control
# starts at the bottom, as expected by the original U274 reader.
sed -e '/^fn evaluate(/,$d' -e 's/{collections::BTreeMap, fs}/collections::BTreeMap/' \
    -e 's/let row = .*% 3.*;/let row = if custom {(i%3) as i64} else {[2,0,1][i%3]};/' \
    -e 's/^fn /pub fn /' -e '/^const LAND:/d' -e '/^pub fn area(/,/^}/d' "$here/../scallop/verify.rs" >polygon.rs
rustc --edition 2021 -O -Dwarnings -C overflow-checks=yes priority.rs -o priority
./priority
