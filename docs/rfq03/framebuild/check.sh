#!/bin/sh
# The unmodified host suite must reject this timing experiment for the known reason.
set -eu
export LC_ALL=C
phase=$(cd "$(dirname "$0")" && pwd)
export phase
(cd "$phase";shasum -a256 --quiet -c results.sha256 software.sha256)
log=$(mktemp)
trap 'rm -f "$log"' EXIT
status=0
sh "$phase/verify.sh" "$1" >"$log" 2>&1 || status=$?
cat "$log"
test "$status" -eq 1
test "$(grep -c '^Assertion failed:' "$log")" = 1
grep -Fxq 'Assertion failed: (button_is_pressed(BUTTON_START)), function controls, file test_ui_transport.c, line 312.' "$log"
grep -Fxq '98% tests passed, 1 tests failed out of 46' "$log"
grep -Eq '^[[:space:]]+35 - ui_transport_tests \(Subprocess aborted\)$' "$log"
echo 'U340 rejected the same-frame trial on the unchanged Start assertion, 45/46 host tests passed.'
