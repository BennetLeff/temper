#!/bin/sh
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "${1:?original Temper root}" && pwd)
(cd "$here"; shasum -a256 --quiet -c results.sha256)
(cd "$root"; shasum -a256 --quiet -c "$here/../originals.sha256")
sh "$here/../margin/check.sh" "$root"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cd "$tmp"
cp "$here/../u61path/endpoints.tsv" .
rustc --edition 2021 -Dwarnings "$here/bounds.rs" -o bounds
ngspice -n -b "$here/screen.cir" >original
cp original spice.log
./bounds >result
cmp result "$here/limits.txt"
cat result
# Successful validation requires all nine independent operating points.
for key in base_h base_f base_g trial_h trial_f trial_g edge_h edge_f edge_g; do
    sed "s/^v($key) = .*/v($key) = 0/" original >spice.log
    if ./bounds >error 2>&1; then exit 1; fi
    grep -Fq "v($key) = ngspice" error
done
cp original spice.log
sed 's/R103.1/R103.7/' "$here/../u61path/endpoints.tsv" >endpoints.tsv
if ./bounds >error 2>&1; then exit 1; fi
grep -Fq 'R103.1' error
echo 'U461 verified conflicting passive feedback and short-circuit constraints. Archived s57 only.'
