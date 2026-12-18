#!/bin/sh
set -eu
: "${pan:?}"
test -f .scratch
sed '/^static void calls(/,$d' test/bridge.c >test/handoff.inc
sed -i.bak -e 's/^pan_status_t detect_pan_presence(/pan_status_t mock_presence(/' \
    -e 's/^float get_pan_impedance(/float mock_impedance(/' test/bridge_stubs.c
cp "$pan/bridge.c" "$pan/detector.c" test/
mkdir test/pan_sdk test/pan_sdk/driver test/pan_sdk/freertos
for name in driver/mcpwm_prelude esp_timer esp_rom_sys freertos/FreeRTOS freertos/task esp_log; do
    touch "test/pan_sdk/$name.h"
done
