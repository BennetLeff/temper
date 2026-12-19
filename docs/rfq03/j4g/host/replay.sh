#!/usr/bin/env bash
# Mac host only, using the pinned dirty firmware files. No target calls.
set -euo pipefail
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd -P)
cd "${1:?Pass the absolute path of fw-unified/firmware}"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
ulimit -c 0
export TMPDIR="$work"
flags=(-std=gnu11 -DHOST_BUILD -UNDEBUG -Wall -Wextra -Werror -Icomponents/power/include -Icomponents/hal/include -Itest -fsanitize=address,undefined -fno-sanitize-recover=all)
src=(components/power/{n21_signal,power_service,fullbridge_adapter,burst_scheduler,input_limits,blower_aux,line_zc,tank_freq}.c)
owner=test/test_n21_binding.c
binding=components/power/n21_binding.c
clang "${flags[@]}" -MM -MT unit "$owner" "$binding" "${src[@]}" >"$work/includes"
awk '{for(i=1;i<=NF;i++) if($i!="unit:" && $i!="\\") print $i}' "$work/includes" | sort -u | while read -r f; do shasum -a 256 "$f"; done >"$work/inputs"
cmp "$here/inputs.sha256" "$work/inputs"
build() {
    clang "${flags[@]}" "${src[@]}" "$@" -lm -o "$work/test"
    "$work/test"
}
echo 'Unmodified owner suite'
build "$owner" "$binding"
cp "$binding" "$work/n21_binding.c"
(cd "$work" && patch -s -F 0 -p1 <"$here/trial.patch")
echo 'Owner behavior'
build -DTRIAL=0 "$here/check.c" "$binding"
echo 'Host trial'
build -DTRIAL=1 "$here/check.c" "$work/n21_binding.c"
echo 'Host trial with five revised expectations, no test skipped'
cp "$owner" "$work/test_n21_binding.c"
(cd "$work" && patch -s -F 0 -p1 <"$here/expectations.patch")
build "$work/test_n21_binding.c" "$work/n21_binding.c"
shasum -a 256 -c "$here/inputs.sha256" >/dev/null
echo 'Source hashes matched before and after.'
