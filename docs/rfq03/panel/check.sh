#!/bin/sh
# Read the original RFQ and component data only. All extractions and binaries are disposable.
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "${1:?original Temper root}" && pwd)
ord="$root/worktrees/ps-unified/zapote/power-stage-120v/validation-results/08-manufacturing-package/native-21/owner-items/order"
(cd "$root" && make hardware-baseline-check &&
 sh scripts/check_hardware_baseline.sh --board hardware/native21-stage15b/section.kicad_pcb)
(cd "$ord" && shasum -a256 --quiet -c "$here/inputs.sha256")
(cd "$here" && shasum -a256 --quiet -c sourcing.sha256)
t=$(mktemp -d)
trap 'rm -rf "$t"' EXIT
cd "$t"
unzip -q "$ord/quote-jlc/Temper-RFQ03-QUOTE-ONLY.zip"
shasum -a256 --quiet -c CONTENTS.sha256
cmp requirements.tsv "$here/../parts/requirements.tsv"
cmp edge-screen.tsv "$ord/edge-screen/edge-screen.tsv"
for job in r8 ui tab; do unzip -q "$job"/*.zip -d "$job/cam"; done
cp "$ord/body-rfq03/bodies.tsv" "$ord/edge-screen/all-placements.tsv" .
cp "$here/../parts/balances.tsv" old.tsv
cp "$here/stock.tsv" "$here/"*.rs "$ord/cam-rfq03/support.rs" .
# Reuse the original X2 and drill reader, run the original six-face checks first.
sed 's/^fn main()/fn replay_cam()/' "$ord/cam-rfq03/cam.rs" > reader.rs
rustc -O --edition 2021 -Dwarnings --test plan.rs -o tests
./tests
rustc -O --edition 2021 -Dwarnings plan.rs -o plan
./plan > original.txt
cmp original.txt "$ord/cam-rfq03/result.txt"
for output in clearances.tsv alternate.tsv sensitivity.tsv separation.svg availability.tsv; do
    cmp "$output" "$here/$output"
done
awk -F '\t' 'NR>1 && $7<0 {print $1,$2,$7;short++} END{if(NR!=111 || short!=2) exit 1}' availability.tsv
awk -F '\t' 'NR>1 && $5!="0" {exit 1} END{if(NR!=7)exit 1}' "$here/suffixes.tsv"
(cd "$ord" && shasum -a256 --quiet -c "$here/inputs.sha256")
echo 'The three proposed panels and 110 recorded JLC stock observations reproduced. No factory acceptance.'
