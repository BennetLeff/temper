#!/bin/sh
set -eu
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "${1:?original root}" && pwd)
(cd "$here" && shasum -a256 --quiet -c results.sha256)
sh "$here/../availability/check.sh" "$root"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cd "$work"
rustc --edition 2021 -Dwarnings "$here/reconcile.rs" -o reconcile
cp "$here/lookups.tsv" "$here/distributors.tsv" .
./reconcile >balances.tsv
cmp balances.tsv "$here/balances.tsv"
cmp routes.tsv "$here/routes.tsv"
cat routes.tsv
reject() {
    sed "$2" "$here/$1" >"$1"
    if cmp -s "$here/$1" "$1"; then echo "Ineffective control $2"; exit 1; fi
    if ./reconcile >out 2>err; then echo "Accepted $2";exit 1;fi
    grep -q 'panicked' err
    cp "$here/$1" .
}
reject lookups.tsv '/^C1509297/d'
reject lookups.tsv '/^C1509297/s/)	1	/)	11	/'
reject lookups.tsv '/^C702191/s/3823A/3823/'
reject lookups.tsv '/^C495329/s/2026-12-18/2026-12-15/'
reject lookups.tsv '/^C43695307/s/DBVRG4/DBVR/'
reject lookups.tsv '/^C2980297/s/WROOM-1U/WROOM-1/'
reject lookups.tsv '/^C277731/p'
reject distributors.tsv '/595-PS3823A/s/DBVRG4/DBVR/g'
reject distributors.tsv '/TPS389001/s/	125	/	2	/'
reject distributors.tsv '/^digikey.*AD8436/s/exact/prefix/'
reject distributors.tsv '/^digikey.*AD8436/s/1007/0/'
echo 'U452 reproduced 107 of 110 fitted balances, three holds and eleven rejected changes.'
rustc --edition 2021 -Dwarnings "$here/brief.rs" -o brief
cp "$here/../parts/JLC-SUPPLY.md" .
./reconcile >balances.tsv
./brief
for mutation in 's/181.4500/181.5500/' 's/3823A-33DBVR, C/3823-33DBVR, C/' 's/needs written approval/is approved/' 's/595-TPS389001DSER/595-TPS389001DSET/' 's/Y increasing downward/Y increasing upward/'; do
    sed "$mutation" "$here/../parts/JLC-SUPPLY.md" >JLC-SUPPLY.md
    if ./brief >out 2>err; then echo "Accepted $mutation";exit 1;fi
    grep -q 'panicked' err
done
echo 'U465 verified three quote lines and 31 land centers. Five altered drafts rejected. Unsent.'
