#!/bin/sh
set -eu
: "${pan:?}" "${fault:?}"
test -f .scratch
sh "$pan/prepare.sh"
cp "$fault/bridge.c" test/
sed '/^extern pan_status_t mock_presence/,$d' "$pan/detector.c" >test/detector.c
cat "$fault/inject.inc" >>test/detector.c
