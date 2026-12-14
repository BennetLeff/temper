#!/bin/sh
# Compile the actual power_bias_step from a disposable U41 or current R8 tree.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
src=$(cd "${1:?firmware source directory}" && pwd)
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cd "$work"
awk '/^static platform_permit_t s_permit;/ {keep=1}
     keep {print}
     /^void power_bias_step\(/ {found=1}
     found && /^}/ {exit}' "$src/main/platform/platform_esp32.c" > adapter.inc
cc -std=c11 -Wall -Wextra -Werror -UNDEBUG -fsanitize=address,undefined -fno-sanitize-recover=all \
    -I. -I"$src" -I"$src/components/platform/include" -I"$src/components/power/include" \
    -I"$src/components/hal/include" -I"$src/components/sensors/include" \
    "$here/sample.c" "$src/components/platform/platform_logic.c" -lm -o sample
./sample
