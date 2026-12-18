#!/bin/sh
# Read-only access to both controls. Recompute proposals and their full-board pairs.
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
base=$(cd "${1:?U280 directory}" && pwd)
retained=$(cd "${2:?U294 directory}" && pwd)
(cd "$here";shasum -a256 --quiet -c results.sha256)
(cd "$base";shasum -a256 --quiet -c "$here/parent.sha256")
(cd "$retained";shasum -a256 --quiet -c "$here/../frontdrill/retained.sha256")
cmp "$base/analog.txt" "$retained/analog.txt"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cd "$tmp"
cp "$here/../frontdrill/thermal.txt" "$here/../frontdrill/retained.tsv" .
sed -e '/^fn main()/,$d' -e 's/{collections::BTreeSet, fs}/fs/' "$here/../clock/sweep.rs" >all.rs
sed -n -e '1p' -e '/^#\[derive(Default)\]/,/^type Key/{ /^type Key/!p; }' "$here/../viaexposure/risk.rs" >>all.rs
cat "$here/scan.rs" >>all.rs
rustc --edition 2021 -O -Dwarnings --test all.rs -o tests
./tests
rustc --edition 2021 -O -Dwarnings all.rs -o run
(cd "$retained";"$tmp/run") >moves.tsv
cmp moves.tsv "$here/moves.tsv"
cp "$base/balanced/geometry.tsv" before.tsv
awk -f "$here/model.awk" moves.tsv before.tsv >model
sort model >after.tsv
sed '/^fn main()/,/^}/d' "$here/../clock/sweep.rs" >full.rs
cat "$here/../viaexposure/risk.rs" >>full.rs
rustc -O --edition 2021 -Dwarnings full.rs -o full
./full >predicted.tsv
cmp predicted.tsv "$here/predicted.tsv"
awk 'NR>1 && (($7<$6 && $7<0.500) || $11>$10){print;bad++} END{exit bad>0}' predicted.tsv
echo 'U304 verified the two-axis selection and all combined via proximity comparisons.'
