#!/bin/sh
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
for delta in framespan/timing.patch phaseorder/phase.patch earlyframe/early.patch;do
    patch -s -p1 -F0 -i "$parent/$delta"
done
cc -std=c11 -Wall -Wextra -Werror -UNDEBUG -O2 -fsanitize=address,undefined \
   -fno-sanitize-recover=all -Iedgeframe "$here/sample.c" -o observe
python3 -IB "$here/model.py" >tape.txt
./observe <tape.txt
rustc --edition 2021 -O -Dwarnings "$here/bounds.rs" -o bounds
./bounds >bounds.txt
ngspice -n -b "$here/contact.cir" >spice.log 2>&1
python3 -IB "$here/compare.py" bounds.txt spice.log
cat bounds.txt
