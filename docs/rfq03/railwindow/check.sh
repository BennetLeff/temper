#!/bin/sh
# Temporary numerical trial. Neither the Atopile build nor a board file is rewritten.
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "${1:?original Temper root}" && pwd)
frozen=$(cd "${2:?exact frozen directory}" && pwd)
identity(){
    (cd "$here";shasum -a256 --quiet -c results.sha256)
    (cd "$root";shasum -a256 --quiet -c "$here/../originals.sha256" "$here/../margin/inputs.sha256")
    (cd "$frozen";sed 's|  frozen/|  |' "$here/../sourceboard/compiled.sha256" |shasum -a256 --quiet -c -)
}
identity
(cd "$root";make hardware-baseline-check
 sh scripts/check_hardware_baseline.sh --board hardware/native21-stage15b/section.kicad_pcb)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cd "$tmp"
awk -F'"' '/\(net \(code /{name=$4} /\(node \(ref /{print $2 "." $4 "\t" name}' "$frozen/default.net" >pins.tsv
jq -r '.components[]|[.address|split("::")[1]]+[.attributes.mpn,.attributes.value//""]|@tsv' "$frozen/resolved-components.json" >values.tsv
rustc --edition 2021 -O -Dwarnings "$here/window.rs" -o solve
step(){
    ngspice -b -n "$1" >step.log 2>&1 || { tail -10 step.log;exit 1; }
    test "$(grep -Ec '^(uv|ov)time +=' step.log)" = 2
}
step "$here/step.cir"
spice(){
    ngspice -b -n "$1" >spice.log 2>&1 || { tail -10 spice.log;exit 1; }
    test "$(grep -Ec '^(uv|ov)(trip|rel) +=' spice.log)" = 4
}
spice "$here/dc.cir"
./solve >actual
cmp actual "$here/results.tsv"
cat actual
echo 'U589 checked allowable detector error and widths under ripple, leakage, feedback and recovery limits.'
echo 'U590 checked all 2048 channel corners and both margins for the replacement divider.'
for point in Cu Co;do
    sed "/^$point /s/181.5n/160n/" "$here/step.cir" >bad.cir
    step bad.cir
    if ./solve >attempt 2>fail;then echo "Accepted $point";exit 1;fi
    grep -q 'step disagreement' fail
done
step "$here/step.cir"
for change in 's/4.100096/4.096/' 's/2789.0646/2800/' 's/2062.266/2050/g' 's/336600/560000/g' 's/571200/330000/g' 's/100n/500n/g' 's/50m/0m/' 's/0.8$/0.4/';do
    sed "$change" "$here/dc.cir" >bad.cir
    if cmp -s bad.cir "$here/dc.cir";then echo "Inactive $change";exit 1;fi
    spice bad.cir
    if ./solve >attempt 2>fail;then echo "Accepted $change";exit 1;fi
    grep -q 'SPICE disagreement' fail
done
spice "$here/dc.cir"
for file in pins values;do
    mv "$file.tsv" saved
    sed 's/rail_sense/not_sense/g' saved >"$file.tsv"
    if ./solve >attempt 2>failure;then echo "Accepted $file mutation";exit 1;fi
    grep -q panicked failure
    mv saved "$file.tsv"
done
identity
echo 'U591 verified the conditional precision window and rejected twelve changes. Shutdown timing remains open.'
