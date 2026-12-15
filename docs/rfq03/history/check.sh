#!/bin/sh
# Run on the R8 host copy from verify-ui.sh. Never invoke an ESP32 driver.
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
src=$(cd "${1:?R8 overlay}" && pwd)
(cd "$src"; shasum -a 256 --quiet -c "$here/inputs.sha256")
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cd "$work"
p="$src/components/power"
hal="$src/components/hal"
mkdir -p components/power
unit=components/power/n21_binding.c
cp "$src/$unit" "$unit"
patch -s -F0 -p1 -i "$here/../protection/reset.patch"
echo '9a613e74b492c98708e70f20c2f2e8f06b064662e58d782fb74358c0ce417d58  components/power/n21_binding.c' | shasum -a 256 --quiet -c -
sed -n '/^static bool hw_read_status(/,/^}/p' "$p/n21_hw_esp32.c" > status.inc
cc -std=c11 -O2 -Wall -Wextra -Werror -UNDEBUG -fsanitize=address,undefined -fno-sanitize-recover=all \
    -I. -I"$src/test" -I"$p/include" -I"$hal/include" "$here/test.c" "$unit" \
    "$hal/controller_board.c" "$p/n21_signal.c" "$p/power_service.c" "$p/fullbridge_adapter.c" \
    "$p/burst_scheduler.c" "$p/input_limits.c" "$p/blower_aux.c" "$p/line_zc.c" "$p/tank_freq.c" -lm -o trial
./trial > result
cmp "$here/results.txt" result
cat result
