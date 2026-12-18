#!/bin/sh
set -eu
here=$(cd "$(dirname "$0")" && pwd)
src=$(cd "$1" && pwd)
(cd "$src";shasum -a256 --quiet -c "$here/../history/inputs.sha256"
 grep -Fxq 'CONFIG_FREERTOS_HZ=1000' sdkconfig.defaults)
p="$src/components/power"
hal="$src/components/hal"
mkdir -p components/power
unit=components/power/n21_binding.c
cp "$src/$unit" "$unit"
sed -n '/^static bool hw_read_status(/,/^}/p; /^static void hw_delay_us(/,/^}/p; /^static bool hw_interlock_reset_pulse(/,/^}/p' "$p/n21_hw_esp32.c" >hardware.inc
for variant in 0 1 2;do
    case "$variant" in
    1) patch -s -F0 -p1 -i "$here/../protection/reset.patch"
       echo "9a613e74b492c98708e70f20c2f2e8f06b064662e58d782fb74358c0ce417d58  $unit" |shasum -a256 --quiet -c -;;
    2) patch -s -F0 -p1 -i "$here/wait.patch";;
    esac
    cc -std=c11 -O2 -Wall -Wextra -Werror -UNDEBUG -fsanitize=address,undefined -fno-sanitize-recover=all \
        -DVARIANT="$variant" -I. -I"$src/test" -I"$p/include" -I"$hal/include" "$here/host.c" "$unit" \
        "$hal/controller_board.c" "$p/n21_signal.c" "$p/power_service.c" "$p/fullbridge_adapter.c" \
        "$p/burst_scheduler.c" "$p/input_limits.c" "$p/blower_aux.c" "$p/line_zc.c" "$p/tank_freq.c" -lm -o "host$variant"
    "./host$variant"
done
printf '%s  %s\n' 9dd85fb5a60bc53f93faa2863f41bd1d76dfb7fecdee9b1679be883c0e35ac5f "$unit" | shasum -a256 --quiet -c -
