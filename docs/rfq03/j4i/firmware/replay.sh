#!/usr/bin/env bash
# No changes to the source checkout, target build, or hardware.
set -euo pipefail
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd -P)
fw=$(cd "${1:?Pass fw-unified/firmware}" && pwd -P)
if [[ $# -ge 2 ]]; then exports=$(cd "$2" && pwd -P); fi
if [[ $# == 3 ]]; then controller=$(cd "$3" && pwd -P); fi
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
ulimit -c 0
export TMPDIR="$tmp"
originals() { (cd "$fw" && shasum -a256 --quiet -c "$here/inputs.sha256"); }
originals
mkdir -p "$tmp/source/test" "$tmp/source/components/power/include"
cd "$tmp/source"
while read -r hash file; do
    mkdir -p "$(dirname "$file")"
    cp "$fw/$file" "$file"
done <"$here/inputs.sha256"
shasum -a256 --quiet -c "$here/inputs.sha256"
flags=(-std=gnu11 -DHOST_BUILD -UNDEBUG -Wall -Wextra -Werror -Icomponents/power/include -Icomponents/hal/include -Itest -fsanitize=address,undefined -fno-sanitize-recover=all)
src=(components/power/{n21_binding,n21_signal,power_service,fullbridge_adapter,burst_scheduler,input_limits,blower_aux,line_zc,tank_freq,energy_link,energy_supervisor}.c)
build() {
    clang "${flags[@]}" "${src[@]}" "$@" -lm -o "$tmp/test"
    "$tmp/test"
}
suite() {
    build test/test_n21_binding.c
    build test/test_power_adapter.c
}
echo "Original source"
suite
patch -s -F0 -p1 <"$here/j11.patch"
shasum -a256 --quiet -c "$here/patched.sha256"
patch -s -F0 -p1 <"$here/timestamp.patch"
shasum -a256 --quiet -c "$here/timestamp.sha256"
echo "J11 patch with existing mode settings"
suite
echo "J11 opt-in with simulated independent ARMED input"
build "$here/test_j11.c"
echo "J11 callback on emulated U8 P03 with the real controller register plan"
build "$here/test_p03.c" "$here/p03.c" components/hal/controller_board.c
echo "Opt-in grant timestamp contract"
build "$here/test_timestamp.c"
originals
echo "31 source and header hashes checked before and after"
if [[ $# -ge 2 ]]; then
    clang "${flags[@]}" "${src[@]}" "$here/loop.c" "$here/p03.c" components/hal/controller_board.c -lm -o "$tmp/loop"
    rustc --edition 2021 -O -Dwarnings --cfg j4h --cfg j4i --cfg j4i_host --test "$here/../../j4g/guard.rs" -o "$tmp/linked"
    (cd "$exports" && J4I_LOOP="$tmp/loop" "$tmp/linked" --exact supervisor::coupled_host --nocapture > "$tmp/link.log")
    grep '18 coupled trials' "$tmp/link.log"
    originals
fi
if [[ $# == 3 ]]; then
    patch -s -F0 -p1 < "$here/../../j4j/readback.patch"
    shasum -a256 --quiet -c "$here/../../j4j/readback.sha256"
    suite > "$tmp/owner.log"
    build "$here/test_timestamp.c" > "$tmp/timing.log"
    clang "${flags[@]}" "${src[@]}" -DJ4J "$here/loop.c" "$here/p03.c" components/hal/controller_board.c -lm -o "$tmp/loop_j"
    rustc --edition 2021 -O -Dwarnings --cfg j4h --cfg j4i --cfg j4i_host --cfg j4j --test "$here/../../j4g/guard.rs" -o "$tmp/linked_j"
    for mode in strict timed; do
        (cd "$exports" && J4J_MODE="$mode" J4J_CTRL="$controller" J4I_LOOP="$tmp/loop_j" "$tmp/linked_j" --exact supervisor::coupled_host --nocapture > "$tmp/link_j.log")
        printf '%s ' "$mode"
        grep 'J4-J coupled' "$tmp/link_j.log"
    done
    originals
fi
