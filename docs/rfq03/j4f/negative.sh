#!/bin/sh
# Run only on exported records in a new scratch directory.
set -eu
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
origin=$PWD
cd "$work"
reject() {
    sed "$1" "$origin/pins" >pins
    if cmp -s pins "$origin/pins" || "$origin/../verify" >rejected 2>&1; then
        echo "Expected rejection of $1" >&2
        exit 1
    fi
    grep -q 'assertion.*failed' rejected
}
reject '/^new	J4\.1	/s/bias_good/v15_selv/'
reject '/^r8	J4\.9	/s/permit/bias_good/'
reject '/^new	TP12\.1	/s/v15_selv/bias_good/'
reject '/^new	U61\.2	/s/j4_first/v3v3/'
reject '/^newsch	U54\.6	/s/j4_ready/j4_clrn/'
reject '/^new	R14\.1	/s/permit_safe/permit/'
reject '/^new	U54\.1	/s/SN74LVC1G74DCTR/SN74LVC1G123DCTR/'
reject '/^new	TP17\.1	/d'
# Replay the exact old pad locations, keeping the other candidate copper.
awk '$1=="P" && $3=="C173" {$5+=1700000} {print}' "$origin/geom" >geom
if "$origin/../placement" >rejected 2>&1; then exit 1; fi
grep -Fq '("C173", "2") near ct_mon' rejected
echo 'Rejected eight endpoint and part mutations plus the superseded C173 position.'
