#!/bin/sh
# Called by verify-ui.sh on its hash-checked, disposable R8 preparation.
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
src=$(cd "$here/../../.." && pwd)
base=2a8d15a7b28bed9b8f87bd4f79bb26428467f12a
# The local series and the published U30 commit have this identical Git tree.
prior=3cfbe4394e080e377dcf6b6dd49b63a81c822b87
git -C "$src" cat-file -e "$prior^{tree}"
temp=$(mktemp -d)
trap 'rm -rf "$temp"' EXIT
cp -R "${1:?prepared R8 parent}/fw" "$1/zapote" "$temp/"
cd "$temp/fw"
git -C "$src" diff --no-ext-diff --no-color "$base" "$prior" -- firmware > "$temp/old.diff"
patch -s -F0 -p2 -i "$temp/old.diff"
shasum -a 256 --quiet -c "$here/integrated.sha256"
# Apply the additional tests only. Never patch the U30 production files.
git -C "$src" diff --no-ext-diff --no-color "$prior" -- firmware/test > "$temp/tests.diff"
patch -s -F0 -p2 -i "$temp/tests.diff"
# The two driver assertions abort on the old implementation. Run them
# separately so a failure cannot mask the other. All test bodies stay intact.
sed 's/^int main(void)$/int all_cases(void)/' test/test_ui_transport.c > "$temp/suite"
cat "$temp/suite" > test/test_ui_transport.c
cat >> test/test_ui_transport.c <<'C'
#include <signal.h>
#include <stdlib.h>
static void expected_abort(int sig) { (void)sig; _Exit(3); }
int main(int argc, char **argv) {
    if (signal(SIGABRT, expected_abort) == SIG_ERR) return 2;
    (void)argv;
    setbuf(stdout, NULL);
    if (argc == 1) test_stop_pulses();
    else test_stalled_task();
    return 0;
}
C
cd ..
cmake -S fw/test -B host > setup.log 2>&1 || { tail -20 setup.log; exit 1; }
cmake --build host -j4 --target test_state_machine_only test_c1_runtime_only test_ui_transport > build.log 2>&1 ||
    { tail -20 build.log; exit 1; }
reproduce() {
    log=$1
    shift
    if "$@" > "$log" 2>&1; then echo "Unexpected success for U30 control $log" >&2; exit 1; fi
}
reproduce sm host/test_state_machine_only
reproduce c1 host/test_c1_runtime_only
reproduce pulse host/test_ui_transport
reproduce stall host/test_ui_transport pause
grep -q '!missed' pulse
grep -q 'before.set_age_ms + 101' stall
{
    sed -n 's/^test_state_machine.c:[0-9]*:\(.*:FAIL:.*\)$/\1/p' sm
    sed -n 's/^test_c1_runtime.c:[0-9]*:\(.*:FAIL:.*\)$/\1/p' c1
    grep '^Missed ' pulse
    grep '^Paused ' stall
} > actual.txt
cmp "$here/expected.txt" actual.txt || { cat actual.txt; exit 1; }
echo 'U30 negative controls reproduced the eleven state and timer failures, missed Stop pulses and frozen Hall age.'
