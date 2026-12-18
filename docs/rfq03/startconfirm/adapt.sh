# shellcheck shell=sh
set -eu
: "${work:?}" "${wake:?}" "${confirm:?}"
sed -e '/^static void consume(unsigned addr);/a\
static bool audit(unsigned addr);\
static void confirm_begin(void);\
static void confirm_end(void);
' -e 's/    LATE_STOP$/    LATE_STOP, BAD_GPIO, BAD_DIR, BAD_POL, CHANGED_DIR, CHANGED_POL, AFTER_STOP, AFTER_BACK, AFTER_RELEASE/' \
-e 's/offset == 113/(offset == 113 || offset == 479)/' \
-e 's/micros == 478/micros == 508/g' \
-e 's/delay < 100/delay < 70/' \
-e 's/sweep(113, 99/sweep(113, 69/;s/sweep(113, 100/sweep(113, 70/' \
-e 's/mode <= LATE_STOP/mode <= AFTER_RELEASE/' \
-e 's/"LateStop"}/"LateStop","GPIOError","DirectionError","PolarityError","DirectionChange","PolarityChange","AfterStop","AfterBack","AfterRelease"}/' \
-e 's/mode >= LATE_RELEASE/mode >= AFTER_STOP/' \
-e '/if (t == 341 && mode == LATE_STOP)/i\
    if (t == 340 && (mode == LATE_STOP || (mode >= BAD_GPIO && mode <= CHANGED_POL))) assert(button_is_pressed(BUTTON_STOP));\
    if (t == 341 && mode == AFTER_STOP) assert(button_is_pressed(BUTTON_STOP));
' -e '/^int main(void)/i\
#include "audit.inc"
' -e '/^    printf("latest_wait_open_us/i\
    printf("held_checks %u extra_transfers %u extra_us %u\\n",held_checks,3*held_checks,30*held_checks);\
    assert(held_checks==37);
' "$wake/probe.c" >"$work/probe.c"
sed '/if (p\[0\] == 0x41) consume(addr);/a\
        if (p[0] == 0x41 && audit(addr)) return -1;
' "$work/timed.inc" >"$work/confirm.inc"
mv "$work/confirm.inc" "$work/timed.inc"
sed '/if (knob_polled && start_demand) {/a\
            confirm_begin();
    /bool pol_ok = exp_read(MCP23S08_IPOL, &polarity);/a\
            confirm_end();
    ' "$work/timed.c" >"$work/confirmed.c"
mv "$work/confirmed.c" "$work/timed.c"
cp "$confirm/audit.inc" "$work/"
compile "$work/probe.c"
"$work/probe"
