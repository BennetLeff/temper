#!/bin/sh
# Run from verify-ui.sh against the verified disposable R8 overlay only.
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "${1:?Temper root}" && pwd)
src=$(cd "${2:?disposable R8 overlay}" && pwd)
(cd "$here/.."; shasum -a 256 --quiet -c "$here/basis.sha256")
(cd "$root"; make hardware-baseline-check
 sh scripts/check_hardware_baseline.sh --board hardware/native21-stage15b/section.kicad_pcb
 shasum -a 256 --quiet -c "$here/../margin/inputs.sha256")
(cd "$src"; shasum -a 256 --quiet -c "$here/../integrated.sha256"
 shasum -a 256 --quiet -c "$here/firmware.sha256")
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cd "$tmp"
rustc --edition 2021 -Dwarnings "$here/bridge.rs" -o bridge
ngspice -n -b "$here/bridge.cir" > spice.log
./bridge > result
awk '/^static platform_permit_t s_permit;/ {keep=1}
     keep {print}
     /^void power_bias_step\(/ {found=1}
     found && /^}/ {exit}' "$src/main/platform/platform_esp32.c" > adapter.inc
p=$src/components/power
cc -std=c11 -Wall -Wextra -Werror -UNDEBUG -fsanitize=address,undefined -fno-sanitize-recover=all \
    -I. -I"$src" -I"$src/test" -I"$src/components/hal/include" -I"$src/components/platform/include" \
    -I"$src/components/sensors/include" -I"$p/include" "$here/probe.c" \
    "$src/components/platform/platform_logic.c" "$p/n21_binding.c" "$p/n21_signal.c" \
    "$p/power_service.c" "$p/fullbridge_adapter.c" "$p/burst_scheduler.c" "$p/input_limits.c" \
    "$p/blower_aux.c" "$p/line_zc.c" "$p/tank_freq.c" -lm -o probe
./probe < levels.txt >> result
cat result
cmp result "$here/results.txt"
mv spice.log reference
for key in early high start low fast; do
    sed "s/^${key} .*/${key} = 1.0/" reference > spice.log
    if ./bridge > rejected 2>&1; then exit 1; fi
    grep -Fq "SPICE $key" rejected
done
echo 'Rejected five independently changed J4 transient measurements.'
