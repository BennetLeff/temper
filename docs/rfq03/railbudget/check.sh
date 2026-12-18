#!/bin/sh
# Offline U591 extension. No edits to input files or board designs.
set -eu
export LC_ALL=C
test "$#" -eq 2
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "${1:?original Temper root}" && pwd)
frozen=$(cd "${2:?exact compiled frozen directory}" && pwd)
identity(){
    (cd "$here";shasum -a256 --quiet -c results.sha256)
    (cd "$here/../railwindow";shasum -a256 --quiet -c results.sha256)
    (cd "$root";shasum -a256 --quiet -c "$here/../originals.sha256" "$here/../margin/inputs.sha256")
    (cd "$frozen";sed 's|  frozen/|  |' "$here/../sourceboard/compiled.sha256" |shasum -a256 --quiet -c -)
}
identity
(cd "$root"; make hardware-baseline-check
 sh scripts/check_hardware_baseline.sh --board hardware/native21-stage15b/section.kicad_pcb)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cd "$tmp"
awk -F'"' '/\(net \(code /{name=$4} /\(node \(ref /{print $2 "." $4 "\t" name}' "$frozen/default.net" >pins.tsv
jq -r '.components[]|[.address|split("::")[1]]+[.attributes.mpn,.attributes.value//""]|@tsv' "$frozen/resolved-components.json" >values.tsv
rustc --edition 2021 -O -Dwarnings "$here/budget.rs" -o solve
spice(){
    ngspice -b -n "$1" >"$2.log" 2>&1 || { tail -16 "$2.log";exit 1; }
    case "$2" in
        ripple) test "$(grep -Ec '^(vmean|vlow|vhigh) +=' ripple.log)" = 3;;
        step) test "$(grep -Ec '^(uv|ov)(time|peak|end) +=' step.log)" = 6;;
        *) exit 1;;
    esac
}
spice "$here/ripple.cir" ripple
spice "$here/step.cir" step
./solve >actual
cmp actual "$here/results.tsv"
cat actual
echo 'U615 verified the ideal fixed-gain limit and the asymmetric ripple example.'
echo 'U616 verified the conditional 52.8 uF rail budget at 150 and 300 nA.'
reject(){
    if ./solve >out 2>err;then echo "Unexpected pass on $1";exit 1;fi
    grep -q "$1" err || { tail -12 err;exit 1; }
}
change(){
    sed "$2" "$here/$1.cir" >bad.cir
    if cmp -s bad.cir "$here/$1.cir";then echo "Inactive $2";exit 1;fi
    spice bad.cir "$1"
    reject 'SPICE disagreement'
}
change ripple 's/26.4u/32u/'
change ripple 's/444.444444444n/555.555555555n/'
spice "$here/ripple.cir" ripple
for expr in 's/825n/700n/' 's/82.5n/75n/' 's/675n/600n/' 's/67.5n/70n/' \
            's/323400/560000/' 's/548800/330000/' 's/918$/915/' 's/51u 0.1 51.001u/49u 0.1 49.001u/';do
    change step "$expr"
done
spice "$here/step.cir" step
mv pins.tsv orig
sed 's/^L1.2/L1.4/' orig >pins.tsv
reject 'panicked'
mv orig pins.tsv
mv values.tsv orig
sed '/^c_out3c/s/22uF/12uF/' orig >values.tsv
reject 'C8 part'
mv orig values.tsv
./solve >recheck
cmp recheck actual
identity
echo 'U617 verified the two-stage filter bounds and rejected twelve controls. Shutdown timing remains open.'
