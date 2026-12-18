#!/bin/sh
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
trial=$(cd "${1:?U337 shaped controller directory}" && pwd)
(cd "$here";shasum -a256 --quiet -c results.sha256)
(cd "$trial";shasum -a256 --quiet -c "$here/../dualroute/outputs.sha256" "$here/../maskangle/native.sha256")
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cd "$tmp"
sh "$here/run.sh" "$trial" >envelope.tsv
for file in angles.tsv envelope.tsv thresholds.tsv;do
    cmp "$file" "$here/$file"
done
rustc --edition 2021 -Dwarnings -O --test fit.rs -o tests
./tests
# With the hash check behind us, independently move the right mask opening
# by one micron without changing the native pad.
sed -i.bak '/^Mask[[:space:]]F[[:space:]]FID3[[:space:]]/s/211950000/211951000/' rim.art
if ./fit >rejected 2>error;then exit 1;fi
grep -q 'off-center native fiducial' error
echo 'U369 verified three mask datums, continuous residual limits and the two-left-mark counterexample.'
