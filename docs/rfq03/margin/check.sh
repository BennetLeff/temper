#!/bin/sh
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
cd "${1:?pass Temper root}"
make hardware-baseline-check
sh scripts/check_hardware_baseline.sh --board hardware/native21-stage15b/section.kicad_pcb
shasum -a 256 --quiet -c "$here/inputs.sha256"
grep -Fq '.start_check_us = 2000u,' worktrees/fw-unified/firmware/components/power/n21_binding.c
for cfg in worktrees/fw-unified/firmware/config.h "$here/../../../firmware/config.h"; do
    grep -Fxq '#define BIAS_GOOD_PERMIT_RISE_MS 2' "$cfg"
    grep -Fxq '#define BIAS_GOOD_PERMIT_FALL_MS 2' "$cfg"
done
t=$(mktemp -d)
trap 'rm -rf "$t"' EXIT
cd "$t"
rustc --edition 2021 -Dwarnings "$here/step.rs" -o step
ngspice -n -b "$here/step.cir" > spice.log
./step > result
cat result
cmp result "$here/result.txt"
mv spice.log original
for key in up down high low unplugged loaded; do
    sed "s/^${key} .*/${key} = 1.0/" original > spice.log
    if ./step > defect 2>&1; then exit 1; fi
    grep -Fq "SPICE $key:" defect
done
echo 'Rejected six independently corrupted transient results.'
