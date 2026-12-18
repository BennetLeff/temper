# shellcheck shell=sh
set -eu
: "${work:?}" "${checkroot:?}" "${soon:?}"
(cd "$work";patch -s -F0 -p1 -i "$checkroot/raw.patch";shasum -a256 --quiet -c "$checkroot/stagger-raw.sha256")
(cd "$work"
 patch -s -F0 -p1 -i "$soon/../liftguard/frame.patch"
 shasum -a256 --quiet -c "$soon/../liftguard/patched.sha256")
shasum -a256 --quiet -c "$soon/transport.sha256"
grep '^#define CONTROL_LOOP_PERIOD_MS ' main/main.c > "$work/period.h"
for mode in strict demand bounded; do
    if test "$mode" != strict;then
        if test "$mode" = demand;then p=demand;key=patched;else p=age;key=bounded;fi
        (cd "$work";patch -s -F0 -p1 -i "$soon/$p.patch";shasum -a256 --quiet -c "$soon/$key.sha256")
        cp "$work/ui_esp32.c" main/platform/ui_esp32.c
        compile test/test_ui_transport.c
        "$work/probe"
    fi
    sed '/bool released = controls_ok/i\
        window(false, knob_polled, temp_polled);
    /if (!screen) {/i\
        window(true, knob_polled, temp_polled);
    ' "$work/ui_esp32.c" >"$work/timed.c"
    sed 's|"ui_esp32.c"|"timed.c"|' "$work/transport.inc" >"$work/timed.inc"
    compile "$soon/probe.c"
    "$work/probe" "$mode"
done
