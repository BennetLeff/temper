#!/bin/sh
set -eu
: "${study_dir:?}" "${group:?}" "${driver:?}" "${mode:?}"
sh "$group/prepare.sh"
if test "$driver" = stop; then
    cp "$study_dir/bridge.c" test/
elif test "$mode" = dual; then
    # Hall and publication move 10 simulated us later. Resume on first GPIO only.
    sed -i.bak -e "s/start_sub_us == 478/start_sub_us == 488/" -e "s/micros == 518/micros == 528/" \
        -e "s/if (!active || bus.tick != 341)/if (!active || bus.tick != 341 || actor != PAUSE)/" test/bridge.c
fi
# All 1300 clean UI iterations make exactly two GPIO reads on the repeat variant.
if test "$mode" = dual; then
    grep -q 'bus.gpio_reads == 1300' test/bridge.inc
    sed -i.bak 's/bus.gpio_reads == 1300/bus.gpio_reads == 2600/' test/bridge.inc
fi
