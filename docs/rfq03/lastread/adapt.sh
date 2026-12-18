# shellcheck shell=sh
set -eu
: "${work:?}" "${latest:?}" "${confirm:?}" "${variant:?}"
sed '/^sed .*knob_polled/,$d' "$confirm/adapt.sh" >"$work/adapt.sh"
# shellcheck disable=SC1091
. "$work/adapt.sh"
case "$variant" in
    control) edge='bool pol_ok = exp_read(MCP23S08_IPOL,';extra=3;control=1;;
    order) edge='bool read_ok = exp_read(MCP23S08_GPIO,';extra=3;control=0;;
    final) edge='bool last_ok = exp_read(MCP23S08_GPIO,';extra=4;control=0;;
    *) exit 2;;
esac
awk -v edge="$edge" '
  {print}
  /if \(knob_polled && start_demand\) \{/ {print "            confirm_begin();"; begin++}
  index($0,edge) {print "            confirm_end();"; end++}
  END{exit !(begin==1 && end==1)}
' "$work/timed.c" >"$work/hook.c"
mv "$work/hook.c" "$work/timed.c"
{
printf '#define EXTRA %s\n#define CONTROL %s\n' "$extra" "$control"
sed -e 's/AFTER_STOP, AFTER_BACK, AFTER_RELEASE$/AFTER_STOP, AFTER_BACK, AFTER_RELEASE, FINAL_FAIL, BRIEF_STOP, BRIEF_BACK, BRIEF_RELEASE, MISSED_STOP, MISSED_BACK, MISSED_RELEASE, LATE_IPOL, GAP_STOP, GAP_BACK, GAP_RELEASE/' \
    -e 's/"AfterRelease"}/"AfterRelease","FinalGPIO","BriefStop","BriefBack","BriefRelease","MissedStop","MissedBack","MissedRelease","LateIPOL","GapStop","GapBack","GapRelease"}/' \
    -e 's/mode <= AFTER_RELEASE/mode <= GAP_RELEASE/' \
    -e 's/micros == 508/micros == 478 + 10 * EXTRA/g;s/delay < 70/delay < 100 - 10 * EXTRA/g' \
    -e 's/sweep(113, 69/sweep(113, 99 - 10 * EXTRA/;s/sweep(113, 70/sweep(113, 100 - 10 * EXTRA/' \
    -e 's/3\*held_checks,30\*held_checks/EXTRA*held_checks,10*EXTRA*held_checks/' \
    -e 's/mode >= AFTER_STOP/expected_start()/' \
    -e '/mode <= GAP_RELEASE; mode++) {/a\
        if ((EXTRA == 3 && mode == FINAL_FAIL) || (CONTROL && mode == LATE_IPOL)) continue;
' -e '/if (t == 341 && mode == AFTER_STOP)/c\
    if (t == 340 && ((!CONTROL && mode == AFTER_STOP) || mode == FINAL_FAIL || ((CONTROL || EXTRA == 4) && mode == BRIEF_STOP))) assert(button_is_pressed(BUTTON_STOP));\
    if (t == 341 && ((CONTROL && mode == AFTER_STOP) || mode == MISSED_STOP || mode == LATE_IPOL)) assert(button_is_pressed(BUTTON_STOP));
' "$work/probe.c"
} >"$work/latest.c"
cp "$latest/audit.inc" "$work/"
compile "$work/latest.c"
"$work/probe"
