#!/bin/sh
set -eu
export LC_ALL=C
cd "$(dirname "$0")"
shasum -a 256 -c --quiet results.sha256
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
here=$PWD
rustc --edition 2021 -Dwarnings -O verify.rs -o "$work/verify"
cd "$work"
cp "$here/level.inc" .
./verify >observed
cmp observed "$here/results.tsv"
cat observed
reject() {
    sed "$1" "$here/level.inc" >level.inc
    if cmp -s level.inc "$here/level.inc"; then exit 1; fi
    if ./verify >bad 2>&1; then echo "Accepted $1"; exit 1; fi
    if ! grep -F 'clock_a 990 950' bad | grep -Fq 'measured'; then tail bad; exit 1; fi
}
reject 's/Ron=10 /Ron=100 /'
reject 's/Shigh h 0 inv/Shigh h 0 clk/'
reject 's/Clow l 0 {c}/Clow l 0 1.2n/'
echo 'Three switched-network mutations rejected at the expected voltage checks.'
