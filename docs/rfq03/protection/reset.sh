#!/bin/sh
# Run only against the disposable R8 sources produced in verify-ui.sh.
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
src=$(cd "${1:?R8 overlay}" && pwd)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cd "$tmp"
hal="$src/components/hal"
p="$src/components/power"
(cd "$hal"; echo 'b20c16ce7502774649a9ff8451ae3f8a680bb32961e8c133037b09417c3715a2  controller_board.c' | shasum -a 256 --quiet -c -)
expander() {
    cc -std=c11 -Wall -Wextra -Werror -UNDEBUG -fsanitize=address,undefined -fno-sanitize-recover=all \
        -I"$hal/include" -I"$p/include" "$here/expander.c" "$1" -o decode
}
expander "$hal/controller_board.c"
./decode
sed '/\.rtd_fault = /s/!= 0/== 0/' "$hal/controller_board.c" > reversed.c
expander reversed.c
if ./decode > reversed.log 2>&1; then exit 1; fi
grep -Fxq 'P11 polarity mismatch at 0x0000' reversed.log
echo 'Rejected reversed RTD polarity in the hardware abstraction layer.'
mkdir -p components/power
unit=components/power/n21_binding.c
cp "$src/$unit" "$unit"
echo '9508af214ab409ba461160d371296d3285af80adf5e80a72e9751521fbfdaab8  components/power/n21_binding.c' | shasum -a 256 --quiet -c -
(cd "$src"; echo 'af1f915e8dc69fd8e1de50574c94cf74033d76dd5a236955153ea5415c2c1173  test/test_n21_binding.c' | shasum -a 256 --quiet -c -)
build() {
    out=$1
    shift
    cc -std=c11 -Wall -Wextra -Werror -UNDEBUG -fsanitize=address,undefined -fno-sanitize-recover=all \
        -I"$src/test" -I"$p/include" -I"$src/components/hal/include" "$@" \
        "$p/n21_signal.c" "$p/power_service.c" "$p/fullbridge_adapter.c" \
        "$p/burst_scheduler.c" "$p/input_limits.c" "$p/blower_aux.c" "$p/line_zc.c" "$p/tank_freq.c" -lm -o "$out"
}
probe() {
    cp "$unit" probe.c
    echo 'bool trial_wait(n21_binding_t *b, uint64_t t, uint32_t us) { return wait_since(b, t, us); }' >> probe.c
    build probe probe.c "$here/reset_test.c"
    ./probe > "$1"
    cat "$1"
}
echo 'R8 host control'
probe before
grep -Fxq 'First request delay 0 us. Adverse schedules accepted 17/17. Backward clock accepted at reset 1, wait 1.' before
patch -s -F0 -p1 -i "$here/reset.patch"
echo '9a613e74b492c98708e70f20c2f2e8f06b064662e58d782fb74358c0ce417d58  components/power/n21_binding.c' | shasum -a 256 --quiet -c -
echo 'Separate host candidate'
probe after
grep -Fxq 'First request delay 1000 us. Adverse schedules accepted 0/17. Backward clock accepted at reset 0, wait 0.' after
grep -Fxq 'Residual: 200 us fault entirely between observations was invisible.' after
build suite "$unit" "$src/test/test_n21_binding.c"
./suite
