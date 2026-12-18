#!/bin/sh
# Recompute the 13-move subset on its actual geometry (not just the 22-move list).
set -eu
here=$(cd "$(dirname "$0")" && pwd)
export LC_ALL=C
cp "$1/balanced/geometry.tsv" before.tsv
cp balanced/geometry.tsv after.tsv
sed '/^fn main()/,/^}/d' "$here/../clock/sweep.rs" >check.rs
cat "$here/../viaexposure/risk.rs" >>check.rs
rustc --edition 2021 -O -Dwarnings check.rs -o risk
./risk >retained-pairs.tsv
awk 'NR>1 && (($7<$6 && $7<0.500) || $11>$10){print;bad++} END{exit bad>0}' retained-pairs.tsv
