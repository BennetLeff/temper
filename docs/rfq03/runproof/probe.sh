#!/bin/sh
set -eu
: "$1" "$2" "${pair:?}"
p="$1/components/power"
shasum -a256 --quiet -c "$pair/../j4hold/firmware.sha256"
patch -s -F0 -p1 -i "$pair/../edgebind/frame.patch" >&2
shasum -a256 --quiet -c "$pair/../edgebind/applied.sha256"
printf 'variant\tinput\tpads_released_under_request\tgate_at_return\tordered_stops\n'
for guarded in 0 1; do
    if test "$guarded" = 1; then
        patch -s -F0 -p1 -i "$pair/withhold.patch" >&2
        shasum -a256 --quiet -c "$pair/applied.sha256"
    fi
    cc -std=c11 -O1 -Wall -Wextra -Werror -UNDEBUG -fsanitize=address,undefined -fno-sanitize-recover=all \
       -DRECHECK="$guarded" -I"$pair/../edgeframe" -I. -Itest -Icomponents/hal/include -Icomponents/platform/include \
       -Icomponents/sensors/include -I"$p/include" "$pair/late.c" components/platform/platform_logic.c \
       "$p/n21_binding.c" "$p/n21_signal.c" "$p/power_service.c" "$p/fullbridge_adapter.c" \
       "$p/burst_scheduler.c" "$p/input_limits.c" "$p/blower_aux.c" "$p/line_zc.c" "$p/tank_freq.c" -lm -o "$2/mock"
    "$2/mock" "$pair/../edgewire/signals.tsv"
done
