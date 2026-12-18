#!/bin/sh
# Host only. Extract the firmware functions, patch a scratch copy and compare.
set -eu
export LC_ALL=C
cd "$(dirname "$0")"
verify() {
    if command -v sha256sum >/dev/null; then
        sha256sum --quiet -c results.sha256
    else
        shasum -a 256 --quiet -c results.sha256
    fi
}
verify
fw=../../../firmware
hal="$fw/components/hal"
safety="$fw/components/safety"
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT
mkdir -p "$d/firmware/components/power"
cp "$fw/components/power/COMMISSIONING.md" "$d/firmware/components/power/"
patch -s -F0 -p1 -d "$d" <commissioning.patch
grep -q '0.9–2.5 s' "$d/firmware/components/power/COMMISSIONING.md"
sed -n '/^bool safety_sup_run_ok(void) {$/,/^}$/p' "$safety/safety.c" >"$d/accessor.inc"
sed -n '/^#define WDI_GPIO_NUM /p' "$safety/safety.h" >"$d/feed.inc"
sed -n '/^static bool wdi_state = false/p; /^void watchdog_hardware_feed(void) {$/,/^}$/p' \
    "$safety/safety.c" >>"$d/feed.inc"
cc -std=c11 -Wall -Wextra -Werror -UNDEBUG -I"$d" -I"$hal/include" readback.c "$hal/controller_board.c" -o "$d/probe"
"$d/probe" >"$d/readback.tsv"
cmp "$d/readback.tsv" readback.tsv
python3 -IB review.py "$d/readback.tsv"
verify
