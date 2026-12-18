#!/bin/sh
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
parent=$1
cp "$here/../frontdrill/thermal.txt" .
cp "$here/../viascan/moves.tsv" retained.tsv
awk -f "$here/candidates.awk" "$here/../viafan/mask.tsv" "$here/../viafan/nets.tsv" "$parent/post/trial.nm" >targets.tsv
cmp targets.tsv "$here/targets.tsv"
sed -e '/^fn main()/,$d' -e 's/{collections::BTreeSet, fs}/fs/' "$here/../clock/sweep.rs" >all.rs
sed -n -e '1p' -e '/^#\[derive(Default)\]/,/^type Key/{ /^type Key/!p; }' "$here/../viaexposure/risk.rs" >>all.rs
sed 's@fs::read_to_string("post/trial.native").unwrap()@include_str!("targets.tsv")@' "$here/../viascan/scan.rs" >>all.rs
rustc --edition 2021 -O -Dwarnings all.rs -o run
tmp=$PWD
(cd "$parent";"$tmp/run") >moves.tsv
