#!/bin/sh
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "${1:?original Temper root}" && pwd)
(cd "$root" && make hardware-baseline-check &&
 sh scripts/check_hardware_baseline.sh --board hardware/native21-stage15b/section.kicad_pcb)
archive="$root/worktrees/ps-unified/zapote/power-stage-120v/validation-results/08-manufacturing-package/native-21/owner-items/order/quote-jlc/Temper-RFQ03-QUOTE-ONLY.zip"
printf '8e496ef32ef50aff237feb4780daa034602fcaa299b82836aa8c59498809d09c  %s\n' "$archive" | shasum -a256 --quiet -c -
(cd "$here" && shasum -a256 --quiet -c sources.sha256)
t=$(mktemp -d)
trap 'rm -rf "$t"' EXIT
cd "$t"
unzip -q "$archive"
shasum -a256 --quiet -c CONTENTS.sha256
cmp requirements.tsv "$here/../parts/requirements.tsv"
cp "$here/lookups.tsv" "$here/daily.tsv" .
rustc --edition 2021 -Dwarnings "$here/reconcile.rs" -o reconcile
./reconcile > balances.tsv
cmp "$here/balances.tsv" balances.tsv

# Mutate disposable copies after the hash checks to exercise the actual joins.
reject_change() {
    mv "$1" original
    sed "$2" original > "$1"
    if cmp -s original "$1"; then echo "No change for $2" >&2; exit 1; fi
    if ./reconcile > test.tsv 2> test.log; then
        echo "Unexpected acceptance of $2" >&2
        exit 1
    fi
    grep -q 'panicked' test.log
    mv original "$1"
}
reject_change lookups.tsv '/^C702191/s/33DBVR/33DBVRG4/'
reject_change lookups.tsv '/^AD8436ARQZ-R7/d'
reject_change lookups.tsv '/^C1509297/s/11	/115	/'
reject_change daily.tsv '/^C45783	/d'
reject_change daily.tsv '/^C45783	/s/CL21A226MAQNNNE/CL21A226MAQNNN/'
reject_change r8/REVIEW-cpl.csv '/^U14,/s/Top/Bottom/'
reject_change ui/REVIEW-ui-bom.csv 's/KSC321GLFS/Y31B11117FPLFS/'
reject_change r8/REVIEW-bom.csv 's/^430451600,/0430451600,/'
# Removing the drawing's leading zero keeps the same BOM but must change the report.
sed 's/0430451600/430451600/' "$here/../parts/requirements.tsv" > requirements.tsv
./reconcile > test.tsv
if cmp -s balances.tsv test.tsv; then echo "Lost J4 drawing identity" >&2; exit 1; fi
echo '119 BOM rows, 396 references, 1,147 fitted. 20 live and 90 daily codes replayed. Nine controls passed.'
