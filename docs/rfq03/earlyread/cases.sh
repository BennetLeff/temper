# shellcheck shell=sh
set -eu
: "${work:?}" "${candidate:?}" "${here:?}"
# Inside the U259 scratch driver, after checking the U260 applied source.
cp "$work/ui_esp32.c" "$work/compact.c"
{
for mode in early compact cancel;do
    (
        cd "$work"
        cp compact.c ui_esp32.c
        case "$mode" in
            early)
                sed '/^        \/\* Knob: one TMAG/i\
REJECTED
' compact.c | sed -e "/REJECTED/r $candidate/premature.inc" -e '/REJECTED/d' >ui_esp32.c
                grep -q 'Negative control must stay' ui_esp32.c;;
            cancel)
                patch -s -F0 -p1 -i "$candidate/cancel.patch"
                shasum -a256 --quiet -c "$candidate/patched.sha256";;
        esac
    )
    compile "$candidate/probe.c"
    "$work/probe" "$mode"
    if test "$mode" != early;then
        compile "$candidate/edge.c"
        "$work/probe" "$mode"
    fi
done
} >"$work/observed"
cat "$work/observed"
cmp "$work/observed" "$candidate/results.tsv"
# Reuse the U270 collision harness on the cancellation copy, retaining
# U260's original Hall deadline and all recorded clean and fault results.
shasum -a256 --quiet -c "$here/phasefit/rates.sha256"
shasum -a256 --quiet -c "$here/polling/io.sha256"
grep '^#define CONTROL_LOOP_PERIOD_MS ' main/main.c > "$work/period.h"
grep '^#define CTRL_I2C_HZ ' components/hal/include/controller_pins.h >> "$work/period.h"
sed '/bool released = controls_ok/i\
        window(false, knob_polled, temp_polled);
    /if (!screen) {/i\
        window(true, knob_polled, temp_polled);
    ' "$work/ui_esp32.c" >"$work/timed.c"
sed 's|"ui_esp32.c"|"timed.c"|' "$work/transport.inc" >"$work/timed.inc"
compile "$here/readphase/replay.c"
"$work/probe" compact >"$work/timing"
sed '/^stagger ticks/,$d' "$here/readphase/results.tsv" | cmp - "$work/timing"
echo "Matched U260 polling results including the two-tick starvation control."
