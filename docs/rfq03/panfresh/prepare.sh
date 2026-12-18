#!/bin/sh
set -eu
: "${parent:?}" "${study_dir:?}" "${pan:?}" "${variant:?}"
sh "$pan/prepare.sh"
grep -Fq 'clock_ms = UINT32_MAX - 80u;' test/bridge.inc
sed -i.bak 's/UINT32_MAX - 80u/UINT32_MAX - 500u/' test/bridge.inc
sed -e '/^extern pan_status_t mock_presence/,$d' -e '/^#define power_service_pan_pulse/i\
extern int64_t capture_clock_us(void);\
#define esp_timer_get_time capture_clock_us
' "$pan/detector.c" >test/detector.c
if test "$variant" = control; then
    cp "$parent/bridge.c" test/
    echo 'int64_t capture_clock_us(void) { return esp_timer_get_time(); }' >>test/bridge.c
    sed 's/= analyze_edges(edges);/= complete_window(edges);/' "$parent/classify.inc" >>test/detector.c
else
    sed '/^static const char \*pattern/,$d' "$parent/bridge.c" >test/bridge.c
    cat "$study_dir/scenarios.inc" >>test/bridge.c
    cat "$study_dir/feed.inc" >>test/detector.c
fi
