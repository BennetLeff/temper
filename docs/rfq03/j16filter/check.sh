#!/bin/sh
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "${1:?original Temper root}" && pwd)
identity(){
    (cd "$here";shasum -a256 --quiet -c results.sha256)
    (cd "$here/../j16bias";shasum -a256 --quiet -c results.sha256)
    (cd "$root";shasum -a256 --quiet -c "$here/../originals.sha256" "$here/../margin/inputs.sha256"
     echo '5a24a7560da9e685716ded111058af6e391a20dcba49112b8cd2299e49fd5f30  worktrees/fw-unified/firmware/README.md' |shasum -a256 --quiet -c -)
}
identity
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cd "$tmp"
touch .scratch
sh "$here/adapt.sh"
sh new/check.sh "$root" >replay.log 2>&1 || { tail -20 replay.log; exit 1; }
grep -q '^U540 verified ' replay.log
grep -E 'maximum residual|^U53[89] verified' replay.log
echo 'U556 checked the 390 pF candidate under the U538–540 conditions including 20 nF charged pin timing.'
rustc --edition 2021 -O -Dwarnings "$here/filter.rs" -o filter
spice(){
    rm -f filter.dat
    ngspice -b -n "$1" >spice.log 2>&1 || { tail -8 spice.log; exit 1; }
    test -s filter.dat
}
spice "$here/filter.cir"
./filter >calc.tsv
cmp calc.tsv "$here/calc.tsv"
cat calc.tsv
for change in 's/426.5p/411.5p/' 's/50n/500n/' 's/12830.4/16038/' 's/392p/1002p/' 's/2.0001u/3.0001u/';do
    sed "$change" "$here/filter.cir" >bad.cir
    if cmp -s bad.cir "$here/filter.cir";then echo "Inactive $change";exit 1;fi
    spice bad.cir
    if ./filter >attempt 2>failure;then echo "Accepted $change";exit 1;fi
    grep -q 'points, residual' failure
done
echo 'U557 checked 51,200 additional charged cases and rejected five altered simulations.'
sh "$here/overlay.sh" "$root"
identity
echo 'U558 verified the C97 field trial and 1,063 unchanged connections. Pulse filtering regresses. Hold.'
