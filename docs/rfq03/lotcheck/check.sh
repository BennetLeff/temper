#!/bin/sh
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "$1" && pwd)
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
identity(){
    (cd "$here";shasum -a256 --quiet -c results.sha256)
    (cd "$root";make hardware-baseline-check
        sh scripts/check_hardware_baseline.sh --board hardware/native21-stage15b/section.kicad_pcb
        shasum -a256 --quiet -c "$here/../originals.sha256")
}
identity
sh "$here/../availability/check.sh" "$root"
cd "$work"
rustc --edition 2021 -Dwarnings "$here/reconcile.rs" -o reconcile
cp "$here/daily.tsv" "$here/live.tsv" "$here/distributors.tsv" .
./reconcile >balances.tsv
cmp balances.tsv "$here/balances.tsv"
head -8 balances.tsv
reject(){
    sed "$2" "$here/$1" >"$1"
    if cmp -s "$here/$1" "$1";then echo "Inactive control $2";exit 1;fi
    if ./reconcile >out 2>err && cmp -s out balances.tsv;then echo "Unexpected match $2";exit 1;fi
    cp "$here/$1" .
}
reject daily.tsv '/^C702191/d'
reject daily.tsv '/^C495329/s/ARQZ-R7/ARQZ/'
reject daily.tsv '/^C350561/s/2026-12-18/2026-12-17/'
reject live.tsv '/^C702191/d'
reject live.tsv '/^TPS3823A-33DBVR/s/3823A/3823/g'
reject live.tsv '/^C495329/p'
reject live.tsv '/^C1509297/s/78	/84	/'
reject live.tsv '/^C2877606/s/17	/31	/'
reject live.tsv '/^C50396276/s/GHR-02/GHR-03/'
reject distributors.tsv '/595-PS3823A/s/DBVRG4/DBVR/g'
reject distributors.tsv '/296-37124/s/3823A/3823/'
reject distributors.tsv '/595-TPS3823A/d'
identity
echo 'U552 verified 109 of 110 fitted balances covered. U21 lacks three before losses. Twelve alterations rejected.'
