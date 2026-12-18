#!/bin/sh
# Host-only R8 comparison. Every mutation stays in a fresh temp directory.
set -eu
export LC_ALL=C
case $# in 1) ;; *) exit 2;; esac
study=$(cd "$(dirname "$0")" && pwd)
here=$(cd "$study/.." && pwd)
src=$(cd "$here/../.." && pwd)
root=$(cd "${1:?original root}" && pwd)
fw="$root/worktrees/fw-unified/firmware"
order="$root/worktrees/ps-unified/zapote/power-stage-120v/validation-results/08-manufacturing-package/native-21/owner-items/order"
base=2a8d15a7b28bed9b8f87bd4f79bb26428467f12a
(cd "$fw/.."; sh scripts/assert-base.sh "$base")
(cd "$root"; make hardware-baseline-check
 sh scripts/check_hardware_baseline.sh --board hardware/native21-stage15b/section.kicad_pcb)
(cd "$study"; shasum -a 256 --quiet -c results.sha256)
(cd "$here/firmware-audit"; shasum -a 256 --quiet -c results.sha256)
(cd "$order"; shasum -a 256 --quiet -c "$study/parent.sha256")
(cd "$fw"; shasum -a 256 --quiet -c "$order/pilot-r6/base.sha256")
(cd "$src"; shasum -a 256 --quiet -c "$here/firmware.sha256")
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cd "$work"
mkdir r8
cp -R "$fw" r8/fw
(
    cd r8/fw
    for p in pilot-r6/firmware.patch pilot-r7/diagnostic.patch pilot-r8/diagnostic.patch; do
        patch -s -F0 -p1 -i "$order/$p"
        shasum -a 256 --quiet -c "$order/${p%/*}/tested.sha256"
    done
)
# Reuse the integrated U47 overlay. Skip the independent U30 comparison.
sed -n '/^cd r8\/fw$/,/^shasum -a 256 --quiet -c .*integrated.sha256/p' "$here/verify-ui.sh" |
    sed '/u30\/controls.sh/d' > overlay.sh
# shellcheck disable=SC1091
. ./overlay.sh
shasum -a 256 --quiet -c "$here/integrated.sha256"
shasum -a 256 --quiet -c "$here/firmware-audit/inputs.sha256"
shasum -a 256 --quiet -c "$study/src.sha256"
# Exercise three versions with the same fake bus and the same compiler flags.
compile() {
    cc -std=c11 -O2 -Wall -Wextra -Werror -UNDEBUG -fsanitize=address,undefined -fno-sanitize-recover=all \
        -I"$work" -Itest -Icomponents/platform/include -Imain/platform -Imain -Icomponents/sensors/include \
        -Icomponents/hal/include -Icomponents/power/include -I. "$1" components/platform/ui_qual.c \
        components/platform/platform_logic.c components/sensors/tmag5170.c components/sensors/knob.c \
        components/sensors/tmp122.c -lm -o "$work/probe"
}
sed -e 's/^int main(void)$/int transport_suite(void)/' \
    -e 's|"../main/platform/ui_esp32.c"|"ui_esp32.c"|' test/test_ui_transport.c > "$work/plain.inc"
sed -e '/if (bus.sensor == 8) {/a\
        consume(99);
' -e '/uint8_t addr = p\[1\];/a\
        if (p[0] == 0x41) consume(addr);
' "$work/plain.inc" > "$work/transport.inc"
cp main/platform/ui_esp32.c "$work/"
for trial in R8 U152 U231; do
    case "$trial" in
        U152) (cd "$work"; patch -s -F0 -p1 -i "$here/firmware-audit/back.patch");;
        U231) (cd "$work"; patch -s -F0 -p1 -i "$study/sample.patch");;
    esac
    echo "$trial"
    compile "$study/overlap.c"
    "$work/probe"
done > "$work/results.txt"
cat "$work/results.txt"
cmp "$study/results.txt" "$work/results.txt"
cp "$work/plain.inc" "$work/transport.inc"
compile "$here/firmware-audit/back.c"
"$work/probe" > "$work/age.txt"
sed '1,/^Host-only release and age requirements$/d' "$here/firmware-audit/results.txt" > "$work/expected.txt"
cmp "$work/age.txt" "$work/expected.txt"
shasum -a 256 --quiet -c "$study/src.sha256"
echo 'INPUT_U229_U231_OK host timing only, J4 hold remains'
