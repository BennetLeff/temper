#!/bin/sh
set -eu
export LC_ALL=C
test -f .scratch && test -f post/planes.tsv || exit 1
here=$(cd "$(dirname "$0")" && pwd)
sh "$here/relocate.sh" "$1"
sh "$here/../j7/run.sh" "$1"
sh "$here/../j7/read.sh" "$1"
sh "$here/export.sh" "$1"
cd stencil
python3 -IB "$here/readback.py"
rustc --edition 2021 -Dwarnings -O "$here/inspect.rs" -o inspect
./inspect >contacts.tsv 2>summary.txt || { tail -10 summary.txt;exit 1; }
cat summary.txt
sh "$here/negative.sh"
cmp ../moved/lengths.tsv "$here/lengths.tsv"
for file in contacts.tsv plots.tsv summary.txt;do cmp "$file" "$here/$file";done
