#!/bin/sh
# No device target. Use only copies of the measured receiver and host trials.
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
parent=$(cd "$here/.." && pwd)
w=$(mktemp -d)
trap 'rm -rf "$w"' EXIT
cd "$w"
for dir in edgeframe j16bias runproof;do
    cp -R "$parent/$dir" "$dir"
done
patch -s -p1 -F0 -i "$parent/framespan/timing.patch"
mkdir short
cp edgeframe/receiver.h short/
patch -s -p1 -F0 -i "$parent/phaseorder/phase.patch"
for dir in short edgeframe;do
    if test "$dir" = short;then mode=0;else mode=1;fi
    cc -std=c11 -Wall -Wextra -Werror -UNDEBUG -O2 -fsanitize=address,undefined \
        -fno-sanitize-recover=all -I"$dir" -DLONG_FIRST="$mode" "$here/sample.c" -o "test-$dir"
done
printf 'pin_pF\tlonger_us\tobserver\tshort_2us\tlong_2us\tlonger\tshort_missing\tlong_missing\tshort_2us_V\tlong_2us_V\tlonger_V\n'
for pf in 1052 1152;do
    for width in 22 40 72;do
        off=$((3928+width))
        sed -e "s/4000\\./$off./g" -e "s/1152p/${pf}p/g" "$here/pulse.cir" >case.cir
        rm -f wave.dat
        ngspice -n -b case.cir >spice.log 2>&1 || { tail -10 spice.log >&2;exit 1; }
        for dir in short edgeframe;do
            "./test-$dir" "$pf" "$width" <wave.dat
        done
    done
done
mkdir limit
ln -s "$parent/edgewire" edgewire
sed '/^    pub fn limits() {/,$d' "$parent/j16limit/limit.rs" >limit/test.rs
cat "$here/recovery.rs" >>limit/test.rs
printf '}\nfn main(){limit::recovery()}\n' >>limit/test.rs
rustc --edition 2021 -Dwarnings -O limit/test.rs -o recovery
./recovery
