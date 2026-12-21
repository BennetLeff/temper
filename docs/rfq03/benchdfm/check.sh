#!/usr/bin/env bash
# Regenerate in scratch. A second argument retains all output for inspection.
set -euo pipefail
export TZ=UTC LC_ALL=C
q=$(cd "$(dirname "$0")" && pwd -P)
n="$q/../benchcam"
case ${1:-} in
    --archive|--rebuild) ;;
    *) echo 'Usage: bash check.sh --archive|--rebuild [new output directory]' >&2; exit 2 ;;
esac
if test "$#" = 1; then
    tmp=$(mktemp -d)
    trap 'rm -rf "$tmp"' EXIT
    set -- "$1" "$tmp/out"
fi
test "$#" = 2
mkdir "$2"
out=$(cd "$2" && pwd -P)
bash "$n/check.sh" "$1" "$out/work"
cd "$out/work"
echo '40c160b05d8bbdf8ddf2cd31258e8a11ddca73734e16f9ab1a9566b1ce30a652  readback/Bench1-Bare-HOLD.zip' | shasum -a 256 -c -
cp "$q/catalog.tsv" .
rustc --edition 2021 -Dwarnings -O "$q/mapping.rs" -o mapper
rustc --edition 2021 -Dwarnings -O "$q/rings.rs" -o rings
./mapper
./rings > J11.tsv
for item in J11.tsv External.csv Full-review-BOM.csv Mapping.tsv JLC5-BOM.csv JLC5-CPL.csv JLC5-review.gtp; do
    cmp "$item" "$q/$item"
done
# Use copies for every fault. Require a specific diagnosis.
mkdir -p trial/assembly trial/fab
cp catalog.tsv geo trial/
cp assembly/{SMT-BOM.csv,SMT-CPL.csv,Top-review.gtp,Pad-map.csv} trial/assembly/
cp fab/* trial/fab/
(
    cd trial
    reject() {
        if "../$1" >"$2.log" 2>&1; then echo "Accepted $2" >&2; exit 1; fi
        grep -Fq "$3" "$2.log" || { cat "$2.log" >&2; exit 1; }
        echo "Rejected $2"
    }
    sed '/^SN74LVC1G17DBVR[[:space:]]/s/Texas Instruments/TECH PUBLIC/' ../catalog.tsv > catalog.tsv
    reject mapper wrong-maker 'maker mismatch SN74LVC1G17DBVR'
    cp ../catalog.tsv .
    sed 's/X86612500Y-145050000D03/X86712500Y-145050000D03/' ../assembly/Top-review.gtp > assembly/Top-review.gtp
    reject mapper shifted-U88 'partial paste mismatch'
    sed 's/X97000000Y-181500000D03/X97100000Y-181500000D03/' ../fab/section-In1_Cu.g1 > fab/section-In1_Cu.g1
    reject rings shifted-J11 'J11 flash missing or duplicated'
)
cd "$out"
mkdir -p packet/{fab,JLC5,benchdfm,benchio,fixture}
cp work/readback/{Bench1-Bare-HOLD.zip,Fabrication.md,HOLD.md,Drills.csv,Inspection.csv} packet/fab/
cp work/J11.tsv "$q/Quote.md" "$n/sections.tsv" packet/fab/
cp work/JLC5-* packet/JLC5/
cp work/{catalog.tsv,External.csv,Full-review-BOM.csv,Mapping.tsv} "$q/Sourcing.md" packet/benchdfm/
cp work/assembly/SMT-CPL.csv packet/benchdfm/Full-review-CPL.csv
cp "$q/../benchio/stock.tsv" packet/benchio/
cp "$q"/Fixture* packet/fixture/
cp work/assembly/{Harness.tsv,Connectors.svg} packet/fixture/
cp "$q/Packet.md" packet/README.md
cp work/Temper-Bench1-Order-Review.zip packet/
(
    cd packet
    find . -type f | sort | while IFS= read -r file; do
        if test "$file" != ./manifest.sha256; then shasum -a 256 "$file"; fi
    done > manifest.sha256
    find . -type f -exec touch -t 202612200000.00 {} +
    find . -type f | sort | zip -X -q ../Temper-Bench1-DFM.zip -@
)
unzip -q Temper-Bench1-DFM.zip -d reopened
(cd reopened; shasum -a 256 --quiet -c manifest.sha256)
shasum -a 256 Temper-Bench1-DFM.zip
cmp Temper-Bench1-DFM.zip "$q/Temper-Bench1-DFM.zip"
echo "DFM $1 replay passed. No inventory, supplier or physical acceptance implied."
