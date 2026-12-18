#!/bin/sh
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "$1" && pwd)
shift
test "$#" -eq 0 || test "$#" -eq 3 || { echo 'Optional inputs are extra pieces, minimum loaded pockets and minimum end length in mm.' >&2; exit 2; }
quote="$root/worktrees/ps-unified/zapote/power-stage-120v/validation-results/08-manufacturing-package/native-21/owner-items/order/quote-jlc"
identity(){
    (cd "$root"; make hardware-baseline-check
     sh scripts/check_hardware_baseline.sh --board hardware/native21-stage15b/section.kicad_pcb
     shasum -a256 --quiet -c "$here/../originals.sha256")
    (cd "$here"; shasum -a256 --quiet -c results.sha256)
    (cd "$quote"; echo '8e496ef32ef50aff237feb4780daa034602fcaa299b82836aa8c59498809d09c  Temper-RFQ03-QUOTE-ONLY.zip' |shasum -a256 --quiet -c -)
}
identity
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cd "$tmp"
unzip -q "$quote/Temper-RFQ03-QUOTE-ONLY.zip" requirements.tsv
cp "$here/"*.tsv "$here/../lotcheck/balances.tsv" "$here/../lotcheck/distributors.tsv" "$here/../stockroute/routes.tsv" "$here/../netidentity/mapping.tsv" .
rustc --edition 2021 -Dwarnings "$here/screen.rs" -o screen
./screen
# Synthetic boundary cases only. Verify that presentation never turns into stock.
./screen 2 10 400 >case1
./screen 2998 0 0 >case2
./screen 0 0 0 >case3
cat case1 case2 case3 |cmp - examples.tsv
reject(){
    cp "$1" original
    sed "$2" original >"$1"
    if cmp -s "$1" original || ./screen >bad 2>&1;then echo "Missed $2";exit 1;fi
    grep -q "$3" bad || { head -7 bad;exit 1; }
    mv original "$1"
}
reject identity.tsv 's/DBVR[.]A/DBVR/' 'TI identity'
reject identity.tsv 's/alias_of_DBVRG4/RFQ/' 'TI identity'
reject identity.tsv 's/obsolete/active/' 'TI identity'
reject tape.tsv 's/180.0/178.0/' 'carrier geometry'
reject tape.tsv 's/Q3/Q1/' 'carrier geometry'
reject observations.tsv 's/296-37124-6-ND/296-37124-1-ND/' 'supplier route'
reject observations.tsv 's/TPS3823A-33DBVR/TPS3823-33DBVR/' 'supplier route'
reject observations.tsv 's/TPS3823A-33DBVR/TPS3823A-33DBVRG4/' 'supplier route'
reject observations.tsv 's/2026-12-18/2026-12-17/' 'stale observation'
reject balances.tsv '/r8 U21/s/r8 U21/r8 U22/' 'load count'
reject carriers.tsv 's/457[.]2/381.0/' 'leader'
reject carriers.tsv 's/381[.]0$/457.2/' 'trailer'
if test "$#" -eq 3;then
    printf 'SKU\tloaded_pieces\tfirst_to_last_center_mm\tstrip_screen\tdisposition\n'
    ./screen "$@"
fi
identity
echo 'U585 verified exact U21 carrier identities and lot sizing. Twelve controls rejected. Procurement and manufacturing remain on hold.'
