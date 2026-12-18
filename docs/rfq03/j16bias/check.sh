#!/bin/sh
# Run from the integration checkout. All KiCad operations use disposable copies.
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "${1:?original Temper root}" && pwd)
src="$root/worktrees/ctrl-c51/zapote/controller/evidence/c53-order/standard-vias/board"
frame="$here/../edgeframe"
identity(){
    (cd "$here"; shasum -a256 --quiet -c results.sha256)
    for d in edgewire edgeframe wireloss; do
        (cd "$here/../$d"; shasum -a256 --quiet -c results.sha256)
    done
    (cd "$root"
        make hardware-baseline-check
        sh scripts/check_hardware_baseline.sh --board hardware/native21-stage15b/section.kicad_pcb
        shasum -a256 --quiet -c "$here/../originals.sha256" "$here/../margin/inputs.sha256")
}
identity
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT
cd "$scratch"
export KICAD_CONFIG_HOME="$scratch/config" KICAD_CACHE_HOME="$scratch/cache"
test "$(kicad-cli version)" = 10.0.4
rustc --edition 2021 -Dwarnings -O "$here/bias.rs" -o solve
mkdir base all
cp "$src/controller.kicad_sch" "$src/controller.kicad_pcb" base/
(cd base
    patch -s -p1 -F0 -i "$here/../j4split/feedback.patch"
    grep '  controller.kicad_sch$' "$here/../j4split/merged.sha256" | shasum -a256 --quiet -c -)
./solve prepare
(cd all
    grep '  controller.kicad_sch$' "$here/../j16gap/trial.sha256" | shasum -a256 --quiet -c -
    kicad-cli sch export netlist --format kicadxml -o net.xml controller.kicad_sch >export.log 2>&1 || { tail -10 export.log; exit 1; })
awk -F'"' '/<net code=/ {net=$4} /<node ref=/ {print "split\t" $2 "." $4 "\t" net "\t" $(NF-1)}' all/net.xml >split.tsv
awk -F'\t' '$2 ~ /^(J4\.(1|9)|J16\.[12]|U4\.28|R12[34]\.[12]|R103\.[12]|C97\.[12]|U9\.2|U37\.4)$/' split.tsv |sort |cmp - "$here/receiver.tsv"
awk -F'\t' 'NR>1 {print $1 "\t" $2 "\t" $4 "\t" $6}' "$here/../interface/endpoints.tsv" >nets.tsv
cat split.tsv >>nets.tsv
rustc --edition 2021 -Dwarnings "$here/../j16return/returns.rs" -o returns
./returns nets.tsv
sed '/^split.R124\.1[[:space:]]/s/bias_good_j16/bias_good_j4/' nets.tsv >bad.tsv
if ./returns bad.tsv >failure 2>&1; then echo 'Accepted old receiver'; exit 1; fi
grep -q panicked failure

for source in trial encoder; do
    cc -std=c11 -O1 -Wall -Wextra -Werror -UNDEBUG -fsanitize=address,undefined -fno-sanitize-recover=all \
      "$frame/$source.c" -o "$source"
done
./encoder --deck >pwl
grep '^Vsend ' "$here/drive.cir" | cmp - pwl
spice(){
    rm -f traces.dat decay.dat
    ngspice -b -n "$1" >spice.log 2>&1 || { tail -12 spice.log; exit 1; }
}
./solve sweep >actual
sed '/^Rup1 /d;s/^Rup2 m1 /Rup2 rail /' "$here/drive.cir" >short.cir
for mode in full short; do
    if test "$mode" = full; then deck="$here/drive.cir"; else deck=short.cir; fi
    for nf in 2 5; do
        for k in 39 47; do
            sed "s/5n$/${nf}n/;s/47k/${k}k/g" "$deck" >pulse.cir
            spice pulse.cir
            ./solve "$mode" "${nf}000" "${k}000"
            ./encoder >out
            ./trial signals.tsv >>out
            cmp "$frame/results.txt" out
        done
    done
done
cat out
echo 'U538 verified U531 receiver endpoints, 11,520 edge cases and eight ngspice pulse sets.'
spice "$here/decay.cir"
./solve decay >>actual
sed 's/supply=3.6/supply=3.0/' "$here/decay.cir" >three.cir
spice three.cir
./solve three >>actual
cmp "$here/results.tsv" actual
cat actual
echo 'U539 verified hard ties, six capacitances and 7,680 charged cases including the 30 nF miss.'
# Each changed deck must be runnable and then rejected by the independent calculation.
reject(){
    sed "$3" "$here/$1.cir" >bad.cir
    if cmp -s "$here/$1.cir" bad.cir; then echo "Inactive mutation $3"; exit 1; fi
    spice bad.cir
    if test "$1" = drive; then test -s traces.dat; else test -s decay.dat; fi
    if ./solve "$2" >attempt 2>failure; then echo "Accepted $3"; exit 1; fi
    grep -q panicked failure
}
reject drive 'full' 's/1960/2200/'
reject drive 'full' 's/47k/470k/'
reject drive 'full' 's/5n$/6n/'
reject drive 'full' 's/3240/3320/'
reject decay 'decay' '/^Rd5 /d'
reject decay 'decay' 's/25u/125u/'
reject decay 'decay' 's/20n /30n /'
reject decay 'decay' 's/Icheck 0 check 1u/Icheck 0 check 10u/'
identity
echo 'U540 verified 3 V Schmitt input screens and rejected nine mutations. Model only. Keep disconnected.'
