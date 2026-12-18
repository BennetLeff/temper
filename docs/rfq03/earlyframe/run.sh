#!/bin/sh
# Host-only copy of the U479 receiver, U486 handoff fixture and U538 line.
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
parent=$(cd "$here/.." && pwd)
root=$(cd "$1" && pwd)
w=$(mktemp -d)
trap 'rm -rf "$w"' EXIT
cd "$w"
for d in edgeframe j16bias runproof; do
    (cd "$parent/$d"; shasum -a256 --quiet -c results.sha256)
    cp -R "$parent/$d" "$d"
done
for d in edgewire fieldcheck input edgebind j4hold; do
    ln -s "$parent/$d" "$d"
done
patch -s -p1 -F0 -i "$parent/framespan/timing.patch"
mkdir u593
cp edgeframe/receiver.h u593/
patch -s -p1 -F0 -i "$parent/phaseorder/phase.patch"
mkdir u612
cp edgeframe/receiver.h u612/
patch -s -p1 -F0 -i "$here/early.patch"
# Use the original input directory when resolving indexes and firmware.
build(){
    cc -std=c11 -O2 -Wall -Wextra -Werror -UNDEBUG -fsanitize=address,undefined -fno-sanitize-recover=all "$@"
}
rustc --edition 2021 -Dwarnings -O "$here/grid.rs" -o grid
./grid
mkdir tight
sed 's/2350/2320/g' edgeframe/receiver.h >tight/receiver.h
for variant in 479 593 612 622 624;do
    case "$variant" in
        479) include="$parent/edgeframe";;
        593) include=u593;;
        612) include=u612;;
        622) include=edgeframe;;
        624) include=tight;;
    esac
    build -DFORMAT="$variant" -I"$include" "$here/windows.c" -o windows
    ./windows
done
build edgeframe/encoder.c -o encode
build edgeframe/trial.c -o trial
./encode
./encode --deck >pwl
grep '^Vsend ' j16bias/drive.cir | cmp - pwl
rustc --edition 2021 -Dwarnings -O j16bias/bias.rs -o solve
sed '/^Rup1 /d;s/^Rup2 m1 /Rup2 rail /' j16bias/drive.cir >short.cir
for mode in full short; do
    if test "$mode" = full; then deck=j16bias/drive.cir; else deck=short.cir; fi
    for nf in 2 4 5; do
        for k in 39 47; do
            sed "s/5n$/${nf}n/;s/47k/${k}k/g" "$deck" >pulse.cir
            rm -f traces.dat signals.tsv
            ngspice -b -n pulse.cir >spice.log 2>&1 || { tail -12 spice.log >&2; exit 1; }
            ./solve "$mode" "${nf}000" "${k}000"
            ./trial signals.tsv >result
            if test -f reference; then cmp reference result; else cp result reference; fi
            if test "$mode-$nf-$k" = full-4-47; then cp signals.tsv tape.tsv; fi
        done
    done
done
cat reference
echo '12 traces verified at 101 switching thresholds on each of five channels.'
# The previous host probe takes its stimulus path from the study directory.
# Work only on a disposable script and the independent four-nF tape.
# shellcheck disable=SC2016
sed 's|"$pair/../edgewire/signals.tsv"|"$pair/../tape.tsv"|' "$parent/runproof/probe.sh" >runproof/probe.sh
# shellcheck disable=SC2016
grep -Fq '"$pair/../tape.tsv"' runproof/probe.sh
export original_study="$parent/input"
# shellcheck disable=SC2016
sed 's@study="$pair/../input"@study="$original_study"@' "$parent/runproof/setup.sh" >runproof/setup.sh
sh runproof/setup.sh "$root" >report || { tail -15 report >&2; exit 1; }
sed -n '/^variant[[:space:]]/,$p' report >observed
sed '$d' observed >before
sed '$d' "$parent/runproof/outcomes.tsv" | cmp - before
echo 'All 20 prior handoff results reproduced, including the exposure during release.'
tail -1 observed
