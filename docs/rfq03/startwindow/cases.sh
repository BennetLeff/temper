# shellcheck shell=sh
set -eu
: "${work:?}" "${checkroot:?}" "${soon:?}" "${wake:?}"
(cd "$work"
 patch -s -F0 -p1 -i "$checkroot/raw.patch"
 shasum -a256 --quiet -c "$checkroot/stagger-raw.sha256"
 patch -s -F0 -p1 -i "$soon/../liftguard/frame.patch"
 shasum -a256 --quiet -c "$soon/../liftguard/patched.sha256"
 patch -s -F0 -p1 -i "$soon/demand.patch"
 shasum -a256 --quiet -c "$soon/patched.sha256"
 patch -s -F0 -p1 -i "$soon/age.patch"
 shasum -a256 --quiet -c "$soon/bounded.sha256"
)
# Reproduce the immediate U345 parent with its original timing fixture.
sed '/bool released = controls_ok/i\
        window(false, knob_polled, temp_polled);
    /if (!screen) {/i\
        window(true, knob_polled, temp_polled);
    ' "$work/ui_esp32.c" >"$work/timed.c"
sed 's|"ui_esp32.c"|"timed.c"|' "$work/transport.inc" >"$work/timed.inc"
compile "$soon/probe.c"
"$work/probe" bounded >"$work/control.tsv"
sed -n '/^profile bounded/,$p' "$soon/results.tsv" |cmp - "$work/control.tsv"
cat "$work/control.tsv"
(cd "$work"
 patch -s -F0 -p1 -i "$wake/wake.patch"
 shasum -a256 --quiet -c "$wake/patched.sha256")
shasum -a256 --quiet -c "$soon/transport.sha256"
grep '^#define CONTROL_LOOP_PERIOD_MS ' main/main.c > "$work/period.h"
cp "$work/ui_esp32.c" main/platform/ui_esp32.c
compile test/test_ui_transport.c
"$work/probe"
sed '/bool released = controls_ok/i\
        window(false);
    /if (!screen) {/i\
        window(true);
    /if (present && now - last_tmag >= interval)/i\
        begin_poll();
    ' "$work/ui_esp32.c" >"$work/timed.c"
sed -e 's|"ui_esp32.c"|"timed.c"|' \
    -e '/^#define xSemaphoreTake/s/ (assert/ ((b)==2 ? park(t) : (assert/' \
    -e '/^#define xSemaphoreTake/s/++mutex)$/++mutex))/' \
    -e '/^#define xSemaphoreGive/c\
#define xSemaphoreGive(b) ((b)==2 ? (signal_ready(),1) : (assert((b) && mutex == 1),--mutex,1))' \
    "$work/transport.inc" >"$work/timed.inc"
compile "$wake/probe.c"
"$work/probe"
