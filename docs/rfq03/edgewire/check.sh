#!/bin/sh
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "$1" && pwd)
(cd "$here"; shasum -a256 --quiet -c results.sha256)
# Reconstruct the precise alternative and compare to archived s57 before
# deriving anything from the verified common endpoints.
sh "$here/../u61path/check.sh" "$root"
sh "$here/../readback/check.sh" "$root"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cd "$tmp"
rustc --edition 2021 -Dwarnings "$here/simulate.rs" -o solve
ngspice -b -n "$here/link.cir" >spice.log
./solve >bounds.tsv
cmp "$here/bounds.tsv" bounds.tsv
cmp "$here/signals.tsv" signals.tsv
cat bounds.tsv
for mutation in 's/2.2k/22k/' 's/47k/470k/' 's/2n$/4n/' 's/29.7k/14.85k/' 's/1660/1560/g'; do
    sed "$mutation" "$here/link.cir" >bad.cir
    rm traces.dat
    ngspice -b -n bad.cir >spice.log
    test -s traces.dat
    if ./solve >failed 2>&1; then echo "Accepted $mutation";exit 1; fi
    grep -q panicked failed
done
echo 'U477 verified the proposed sink link, 3456 corner cases and five rejected circuit changes. Model only.'
