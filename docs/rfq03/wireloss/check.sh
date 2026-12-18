#!/bin/sh
set -eu
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "$1" && pwd)
(cd "$root";make hardware-baseline-check
 sh scripts/check_hardware_baseline.sh --board hardware/native21-stage15b/section.kicad_pcb
 shasum -a256 --quiet -c "$here/../originals.sha256" "$here/../margin/inputs.sha256")
(cd "$here/../edgewire"; shasum -a256 --quiet -c results.sha256)
(cd "$here"; shasum -a256 --quiet -c results.sha256)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cd "$tmp"
rustc --edition 2021 -Dwarnings "$here/loss.rs" -o solve
sed 's/3\.6/3.0/g;s/trace\.dat/three.dat/' "$here/loss.cir" >three.cir
ngspice -b -n three.cir >spice.log
ngspice -b -n "$here/loss.cir" >>spice.log
./solve >actual
cmp actual "$here/results.tsv"
cat actual
for change in 's/2222/22220/' 's/25u/125u/' 's/4n/10n/' 's/101000/10100/g' 's/Icheck 0 check 1u/Icheck 0 check 10u/';do
    sed "$change" "$here/loss.cir" >bad.cir
    rm trace.dat
    ngspice -b -n bad.cir >spice.log
    test -s trace.dat
    if ./solve >attempt 2>failure; then
        if cmp -s attempt "$here/results.tsv"; then echo "Accepted $change"; exit 1; fi
    else
        grep -q panicked failure
    fi
done
echo 'U495 verified charged line decay, slow logic edges and the 3 V Schmitt trial. No redesign approved.'
