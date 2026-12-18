#!/bin/sh
set -eu
export LC_ALL=C
study_root=$(cd "$(dirname "$0")" && pwd)
export study_root
(cd "$study_root";shasum -a256 --quiet -c results.sha256)
timing="$study_root/../turntime"
export timing
(cd "$timing";shasum -a256 --quiet -c results.sha256 target.sha256)
(cd "$timing/../expiry";shasum -a256 --quiet -c results.sha256)
driver=$(mktemp)
trap 'rm -f "$driver"' EXIT
# shellcheck disable=SC2016
sed -e 's@^study=.*@study="$timing/../input"@' -e '/^for trial in/,$d' "$timing/../input/check.sh" >"$driver"
cat >>"$driver" <<'DRIVER'
expiry="$here/expiry"
(
    cd "$work"
    for p in "$here/firmware-audit/back.patch" "$study/sample.patch" "$expiry/turn.patch";do
        patch -s -F0 -p1 -i "$p"
    done
    shasum -a256 --quiet -c "$expiry/patched.sha256"
    sed -n '/^static unsigned turn_count_locked/,/^\/\* UI task only/p' ui_esp32.c >full.inc
    patch -s -F0 -p1 -i "$timing/compact.patch"
    shasum -a256 --quiet -c "$timing/patched.sha256"
)
shasum -a256 --quiet -c "$here/phasefit/rates.sha256"
shasum -a256 --quiet -c "$here/polling/io.sha256"
grep '^#define CONTROL_LOOP_PERIOD_MS ' main/main.c > "$work/period.h"
grep '^#define CTRL_I2C_HZ ' components/hal/include/controller_pins.h >> "$work/period.h"
{
for mode in compact stagger;do
    if [ "$mode" = stagger ];then
        (cd "$work"; patch -s -F0 -p1 -i "$study_root/stagger.patch";shasum -a256 --quiet -c "$study_root/patched.sha256")
    fi
    sed '/bool released = controls_ok/i\
        window(false, knob_polled, temp_polled);
    /if (!screen) {/i\
        window(true, knob_polled, temp_polled);
    ' "$work/ui_esp32.c" >"$work/timed.c"
    sed 's|"ui_esp32.c"|"timed.c"|' "$work/transport.inc" >"$work/timed.inc"
    compile "$study_root/replay.c"
    "$work/probe" "$mode"
done
# Preserve all U231 cases. Move only the ten Hall-specific probes to
# actual staggered Hall frames (the mock asserts that each hook ran).
sed 's/for (when = 350; when <= 395; when += 5) {/for (unsigned i = 0; i < 10; ++i) {\
        static const unsigned ticks[] = {352,356,361,366,371,375,380,385,390,394};\
        when = ticks[i];/' "$study/overlap.c" >"$work/overlap.c"
compile "$work/overlap.c"
"$work/probe" >"$work/transport.txt"
cat "$work/transport.txt"
sed -i.bak 's/clock_ms = UINT32_MAX - 80u/clock_ms = UINT32_MAX - 375u/' "$work/transport.inc"
# Align the second motion with an exact multiple of the new 19 ms cycle.
sed -e 's/origin + TMAG5170_POLL_MS/origin + 4u/' -e 's/,80,/,76,/g' \
    -e 's/{180,76,/{176,76,/' -e 's/{101,100,/{115,114,/g' -e 's/{1001,1000,/{989,988,/g' \
    "$expiry/ages.c" >"$work/ages.c"
compile "$work/ages.c"
"$work/probe"
compile "$timing/compare.c"
"$work/probe"
} >"$work/results.tsv"
cat "$work/results.tsv"
cmp "$work/results.tsv" "$study_root/results.tsv"
echo "READPHASE_U270_U272_OK host stagger only, hold remains"
DRIVER
sh "$driver" "${1:?original root}"
