#!/bin/sh
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "${1:?original Temper root}" && pwd)
identity(){
    (cd "$here";shasum -a256 --quiet -c results.sha256)
    for dir in edgewire j16bias j16filter;do
        (cd "$here/../$dir";shasum -a256 --quiet -c results.sha256)
    done
    (cd "$root";shasum -a256 --quiet -c "$here/../originals.sha256" "$here/../margin/inputs.sha256")
}
identity
(cd "$root";make hardware-baseline-check
 sh scripts/check_hardware_baseline.sh --board hardware/native21-stage15b/section.kicad_pcb)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cd "$tmp"
rustc -Dwarnings --edition 2021 -O "$here/limit.rs" -o solve
spice(){
    ngspice -b -n "$1" >"$2.log" 2>&1 || { tail -8 "$2.log";exit 1; }
    grep -q '^No. of Data Rows' "$2.log"
}
spice "$here/boundary.cir" spice
spice "$here/pulse.cir" pulse
./solve >actual
cmp actual "$here/results.tsv"
cat actual
echo 'U565 checked 12 load profiles, six boundary pairs and the settled LOW counterexample.'
./solve --screen 4000 13000 100 1
./solve --screen 3500 11000 22.5 5
./solve --screen 4000 13000 0 none
deny(){
    if ./solve --screen "$@" >error 2>&1;then echo "Accepted $*";exit 1;fi
    grep -q 'Outside trial' error
}
deny 4001 13000 100 1
deny 4000 13001 100 1
deny 4000 13000 101 1
deny 4000 13000 100 0.9
deny 4000 20000 0 none
deny 4000 NaN 0 none
deny 4000 13000 -1 1
deny 4000 13000 0 inf
deny 4000 13000
echo 'U566 checked the load screen and rejected nine invalid or out-of-range inputs.'
reject(){
    sed "$3" "$here/$1.cir" >bad.cir
    if cmp -s bad.cir "$here/$1.cir";then echo "Inactive $3";exit 1;fi
    spice bad.cir "$2"
    if ./solve >attempt 2>failure;then echo "Accepted $3";exit 1;fi
    grep -q 'SPICE mismatch' failure
    spice "$here/$1.cir" "$2"
}
reject boundary spice 's/15225p/15224p/'
reject boundary spice 's/4858p/4857p/'
reject boundary spice 's/4643p/4642p/'
reject boundary spice 's/50n/500n/'
reject pulse pulse 's/1980/1500/'
reject pulse pulse 's/1002p/392p/'
identity
echo 'U567 verified the original filter load bounds and rejected six altered simulations. Hardware held.'
