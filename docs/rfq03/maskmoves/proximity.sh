#!/bin/sh
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
cp "$1/balanced/geometry.tsv" before.tsv
awk -f "$here/../viascan/model.awk" moves.tsv before.tsv >model
sort model >after.tsv
sed '/^fn main()/,/^}/d' "$here/../clock/sweep.rs" >full.rs
cat "$here/../viaexposure/risk.rs" >>full.rs
rustc -O --edition 2021 -Dwarnings full.rs -o full
./full >predicted.tsv
awk 'NR>1 && (($7<$6 && $7<0.500) || $11>$10){print;bad++} END{exit bad>0}' predicted.tsv
