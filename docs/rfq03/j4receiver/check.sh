#!/bin/sh
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
cd "$here"
shasum -a 256 --quiet -c inputs.sha256
grep -Fxq '#define BIAS_GOOD_PERMIT_RISE_MS 2' ../../../firmware/config.h
grep -Fxq '#define BIAS_GOOD_PERMIT_FALL_MS 2' ../../../firmware/config.h
# Optional owner checkout adds source and local datasheet verification.
if [ "$#" -gt 0 ]; then
    (cd "$1"
     shasum -a 256 --quiet -c "$here/../interface/inputs.sha256"
     shasum -a 256 --quiet -c "$here/sources.sha256"
     grep -Fq '.start_check_us = 2000u,' worktrees/fw-unified/firmware/components/power/n21_binding.c
    )
fi
t=$(mktemp -d)
trap 'rm -rf "$t"' EXIT
cd "$t"
rustc --edition 2021 -Dwarnings "$here/check.rs" -o check
ngspice -n -b "$here/check.cir" > spice.log
./check > result
cmp "$here/results.txt" result
cat result
mv spice.log original
for key in rise fall high low floating falsehigh discharge; do
    sed "s/^$key .*/$key = 1.0/" original > spice.log
    if ./check > defect 2>&1; then exit 1; fi
    grep -Fq "SPICE $key:" defect
done
echo 'Rejected seven altered ngspice measurements. No hardware release.'
