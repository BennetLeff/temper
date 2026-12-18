#!/bin/sh
# Offline numerical replay only.
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "${1:?original Temper root}" && pwd)
prior="$here/../stopchannel"
verify(){
    (cd "$root";shasum -a256 --quiet -c "$here/../originals.sha256")
    (cd "$here";shasum -a256 --quiet -c results.sha256)
    (cd "$prior";shasum -a256 --quiet -c results.sha256)
}
(cd "$root";make hardware-baseline-check
 sh scripts/check_hardware_baseline.sh --board hardware/native21-stage15b/section.kicad_pcb)
verify
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cd "$tmp"
ngspice -n -b "$prior/line.cir" >spice.log
ngspice -n -b "$prior/pulse.cir" >pulse.log
ngspice -n -b "$here/line.cir" >fast.log
rustc --edition 2021 -Dwarnings "$here/screen.rs" -o screen
./screen >results.txt
head -n "$(wc -l <"$prior/results.txt" | tr -d ' ')" results.txt | cmp - "$prior/results.txt"
cmp "$here/results.txt" results.txt
cat results.txt
mv fast.log original
for key in n_a n_b a_a a_b b_a b_b x_a x_b nom_a nom_b; do
    sed "s/^$key .*$/$key = 1.0/" original >fast.log
    if ./screen >out 2>err; then echo "Accepted altered result $key";exit 1;fi
    grep -Eq "(crossing|voltage) $key" err
done
# Re-evaluate after an actual circuit mutation. Pin checks above apply to
# the original study, while this process uses its own disposable deck.
sed 's/params: u=300 d=300/params: u=1000 d=1000/' "$here/line.cir" >changed.cir
ngspice -n -b changed.cir >fast.log 2>&1
if ./screen >out 2>err;then echo "Accepted changed divider";exit 1;fi
grep -Fq 'voltage n_a' err
verify
echo 'U492 verified the modeled 4 us veto through 10 nF per terminal. No hardware release.'
