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
rustc --edition 2021 -O -Dwarnings "$here/rail.rs" -o solve
spice(){
    ngspice -b -n "$1" >spice.log 2>&1 || { tail -10 spice.log;exit 1; }
    test "$(grep -Ec '^[a-z0-9]+_[sv] +=' spice.log)" = 9
}
spice "$here/step.cir"
./solve >actual
cmp actual "$here/results.tsv"
cat actual
echo 'U580 checked five window codes, supervisor limits and the documented regulator corners.'
echo 'U581 compared two divider changes against the static, recovery and disturbance screens.'
for change in 's/63240/56200/' 's/60760/62000/g' 's/0.9u/0.5u/' 's/1.1u/1.5u/' 's/1.5u/3u/' 's/3.150)/3.148)/';do
    sed "$change" "$here/step.cir" >bad.cir
    if cmp -s bad.cir "$here/step.cir";then echo "Inactive $change";exit 1;fi
    spice bad.cir
    if ./solve >attempt 2>fail;then echo "Accepted $change";exit 1;fi
    grep -q 'SPICE disagreement' fail
done
spice "$here/step.cir"
for file in pins values;do
    mv "$file.tsv" saved
    sed 's/rail_sense/not_sense/g' saved >"$file.tsv"
    if ./solve >attempt 2>failure;then echo "Accepted $file mutation";exit 1;fi
    grep -q panicked failure
    mv saved "$file.tsv"
done
identity
echo 'U582 verified passive threshold timing and rejected eight changes. End-to-end detection remains open.'
