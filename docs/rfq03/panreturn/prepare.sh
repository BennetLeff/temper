#!/bin/sh
set -eu
: "${study_dir:?}" "${pan:?}"
sh "$pan/prepare.sh"
# Move the fake clock wrap from the startup sequence into the replacement window.
grep -Fq 'clock_ms = UINT32_MAX - 80u;' test/bridge.inc
sed -i.bak 's/UINT32_MAX - 80u/UINT32_MAX - 500u/' test/bridge.inc
cp "$study_dir/bridge.c" test/
sed '/^extern pan_status_t mock_presence/,$d' "$pan/detector.c" >test/detector.c
cat "$study_dir/classify.inc" >>test/detector.c
