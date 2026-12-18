#!/bin/sh
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
trial=$(cd "${1:?U337 controller directory required}" && pwd)
(cd "$here";shasum -a256 --quiet -c results.sha256)
(cd "$trial";shasum -a256 --quiet -c "$here/../dualroute/outputs.sha256" "$here/../maskangle/native.sha256")
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cd "$tmp"
sh "$here/run.sh" "$trial" >envelope.tsv
for file in envelope.tsv exposure.tsv tradeoff.tsv; do
    cmp "$file" "$here/$file"
done
rustc --edition 2021 -C overflow-checks=yes -O -Dwarnings --test error.rs -o controls
./controls
# Corrupt only the scratch identity behind a newly reachable opening.
sed -i.bak '/C70\.2$/s/selv_gnd/wrong_net/' rim.nm
if ./solve >rejected 2>error; then exit 1; fi
grep -q 'via and pad net differ' error
echo 'U387 verified local mask and drill budgets, three-mark tradeoffs and independent rear limits.'
