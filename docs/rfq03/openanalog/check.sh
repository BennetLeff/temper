#!/bin/sh
# Read the compiled source and KiCad review copy without changing either.
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "${1:?original Temper root}" && pwd)
frozen=$(cd "${2:?exact frozen directory}" && pwd)
pcb=$(cd "${3:-$frozen/../pcb}" && pwd)
erc="$pcb/lib.json"
if test -f "$pcb/local.json";then erc="$pcb/local.json";fi
identity(){
    (cd "$here";shasum -a256 --quiet -c results.sha256)
    (cd "$root";shasum -a256 --quiet -c "$here/../originals.sha256" "$here/../margin/inputs.sha256"
        echo 'beecdd6b498179c6977b75cc3c3090646a1de679701ed273242933eb037c14f7  worktrees/fw-unified/firmware/components/control/thermal_mgmt.h' |shasum -a256 --quiet -c -)
    (cd "$frozen";sed 's|  frozen/|  |' "$here/../sourceboard/compiled.sha256" | shasum -a256 --quiet -c -)
    (cd "$pcb";grep '  controller.kicad_sch$' "$here/../sourceboard/trial.sha256" |shasum -a256 --quiet -c -)
}
identity
(cd "$root";make hardware-baseline-check;sh scripts/check_hardware_baseline.sh --board hardware/native21-stage15b/section.kicad_pcb)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cd "$tmp"
export KICAD_CONFIG_HOME="$tmp/config" KICAD_CACHE_HOME="$tmp/cache"
test "$(kicad-cli version)" = 10.0.4
cp "$pcb/controller.kicad_sch" .
kicad-cli sch export netlist --format kicadxml -o net.xml controller.kicad_sch >export.log 2>&1 || { tail -6 export.log;exit 1; }
jq -e '.kicad_version=="10.0.4" and ([.sheets[].violations[]]|length==28 and all(.type=="isolated_pin_label" and .severity=="warning" and (.items|length)==1))' "$erc" >/dev/null
jq -r '.sheets[].violations[].items[0]|[.description,.uuid]|@tsv' "$erc" |sort >erc.tsv
cmp erc.tsv "$here/../sourceboard/singletons.tsv"
cp "$frozen/default.net" "$frozen/default.csv" .
jq -r '.components[]|[.address,.attributes.mpn,.attributes.value//""]|@tsv' "$frozen/resolved-components.json" >values.tsv
rustc -Dwarnings --edition 2021 "$here/analog.rs" -o solve
./solve >actual
cmp components.tsv "$here/components.tsv"
cmp actual "$here/results.tsv"
cat actual
echo 'U574 verified three RT selections using address-resolved MPNs, exact BOMs and divider endpoints.'
echo 'U575 checked CT and MR configurations and retained the slow rail-fault counterexample.'
reject(){
    mv "$1" saved
    sed "$2" saved >"$1"
    if cmp -s "$1" saved;then echo "Inactive $2";exit 1;fi
    if ./solve >attempt 2>failure;then echo "Accepted $2";exit 1;fi
    grep -q panicked failure
    mv saved "$1"
}
reject default.net 's/(name "ccf")/(name "ccf_changed")/'
reject default.net 's/(name "u_3v3-rt")/(name "wrong")/'
reject values.tsv 's/TPS62933DRLR/TPS62933FDRLR/g'
reject values.tsv 's/16.5kohm/15.5kohm/'
reject values.tsv 's/100nF/10nF/'
reject net.xml 's/REF2025AIDDCR/TLV3201AIDBVR/g'
reject default.csv 's/TPS389001DSER,/TPS389033DSER,/'
reject erc.tsv '/ibufgn/d'
identity
echo 'U576 verified 12 analog and regulator pin dispositions and rejected eight mutations. ERC warnings retained.'
