#!/usr/bin/env bash
# No patches or outputs in the development checkout.
set -euo pipefail
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd -P)
fw=${1:-"$here/../../../../../fw-unified/firmware"}
stage=$(mktemp -d)
trap 'rm -rf "$stage"' EXIT
cd "$fw"
shasum -a 256 --quiet -c "$here/inputs.sha256"
awk '{print $2}' "$here/inputs.sha256" | tar -cf - -T - | (cd "$stage"; tar -xf -)
cd "$stage"
shasum -a 256 --quiet -c "$here/inputs.sha256"
p=components/power
flags=(-std=c11 -Wall -Wextra -Werror -UNDEBUG -Itest -I"$p" -I"$p/include" -Icomponents/hal/include)
src=("$p"/{n21_signal,power_service,fullbridge_adapter,burst_scheduler,input_limits,blower_aux,line_zc,tank_freq}.c)
cc "${flags[@]}" test/test_n21_binding.c "$p/n21_binding.c" "${src[@]}" -lm -o baseline
./baseline
cc "${flags[@]}" "$here/verify.c" "$here/handoff.c" "${src[@]}" -lm -o handoff
./handoff
