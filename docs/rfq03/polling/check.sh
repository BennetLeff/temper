#!/bin/sh
set -eu
export LC_ALL=C
poll=$(cd "$(dirname "$0")" && pwd)
export poll
(cd "$poll";shasum -a256 --quiet -c results.sha256)
(cd "$poll/../expiry";shasum -a256 --quiet -c results.sha256)
driver=$(mktemp)
trap 'rm -f "$driver"' EXIT
# shellcheck disable=SC2016
sed -e 's@^study=.*@study="$poll/../input"@' -e '/^for trial in/,$d' \
    "$poll/../input/check.sh" >"$driver"
cat >>"$driver" <<'DRIVER'
shasum -a256 --quiet -c "$here/phasefit/rates.sha256"
grep -Fxq 'CONFIG_FREERTOS_HZ=1000' sdkconfig.defaults
grep '^#define CONTROL_LOOP_PERIOD_MS ' main/main.c > "$work/period.h"
grep '^#define CTRL_I2C_HZ ' components/hal/include/controller_pins.h >> "$work/period.h"
for file in "$here/firmware-audit/back.patch" "$study/sample.patch" "$here/expiry/turn.patch";do
    (cd "$work";patch -s -F0 -p1 -i "$file")
done
(cd "$work"; shasum -a256 --quiet -c "$here/expiry/patched.sha256")
shasum -a256 components/hal/include/controller_pins.h components/hal/esp32/controller_board_esp32.c >"$work/io.sha256"
cmp "$work/io.sha256" "$poll/io.sha256"
# Bracket publication outside the UI mux, leaving the original logic intact.
sed '/bool released = controls_ok/i\
        window(false, knob_polled, temp_polled);
/if (!screen) {/i\
        window(true, knob_polled, temp_polled);
' "$work/ui_esp32.c" >"$work/timed.c"
sed 's|"ui_esp32.c"|"timed.c"|' "$work/transport.inc" >"$work/timed.inc"
compile "$poll/timing.c"
"$work/probe" > "$work/trace.tsv"
cat "$work/trace.tsv"
cmp "$work/trace.tsv" "$poll/trace.tsv"
echo 'POLLING_U255_U257_OK host phase only, hold remains'
DRIVER
sh "$driver" "${1:?original root}"
