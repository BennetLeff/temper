#!/bin/sh
# Run on the hash-checked combined R8 overlay, using only the UI host doubles.
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
src=$(cd "${1:?combined R8 overlay}" && pwd)
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cd "$src"
shasum -a 256 --quiet -c "$here/../integrated.sha256"
shasum -a 256 --quiet -c "$here/inputs.sha256"
# Retain the harness unmodified except for its runner's name.
sed 's/^int main(void)$/int transport_suite(void)/' test/test_ui_transport.c > "$work/transport.inc"
compile_probe() {
    cc -std=c11 -O2 -Wall -Wextra -Werror -UNDEBUG -fsanitize=address,undefined -fno-sanitize-recover=all \
        -I"$work" -Itest -Icomponents/platform/include -Imain/platform -Imain -Icomponents/sensors/include \
        -Icomponents/hal/include -Icomponents/power/include -I. "$here/back.c" components/platform/ui_qual.c \
        components/platform/platform_logic.c components/sensors/tmag5170.c components/sensors/knob.c \
        components/sensors/tmp122.c -lm -o "$work/back"
}
compile_probe
echo 'R8 diagnostic source' > "$work/results.txt"
"$work/back" >> "$work/results.txt"
cp main/platform/ui_esp32.c "$work/"
(cd "$work"; patch -s -p1 -F0 -i "$here/back.patch")
sed -i.bak 's|"../main/platform/ui_esp32.c"|"ui_esp32.c"|' "$work/transport.inc"
compile_probe
echo 'Host-only release and age requirements' >> "$work/results.txt"
"$work/back" >> "$work/results.txt"
cat "$work/results.txt"
cmp "$here/results.txt" "$work/results.txt" >&2
