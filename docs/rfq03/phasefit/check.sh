#!/bin/sh
set -eu
export LC_ALL=C
phase=$(cd "$(dirname "$0")" && pwd)
export phase
(cd "$phase"; shasum -a 256 --quiet -c results.sha256)
driver=$(mktemp)
trap 'rm -f "$driver"' EXIT
# Import U231's hash-checked preparation, compilation and mock SPI callback.
# shellcheck disable=SC2016
sed -e 's@^study=.*@study="$phase/../input"@' -e '/^for trial in/,$d' \
    "$phase/../input/check.sh" > "$driver"
cat >> "$driver" <<'DRIVER'
shasum -a256 --quiet -c "$phase/rates.sha256"
grep -Fxq 'CONFIG_FREERTOS_HZ=1000' sdkconfig.defaults
grep '^#define CONTROL_LOOP_PERIOD_MS ' main/main.c > "$work/period.h"
for patchfile in "$here/firmware-audit/back.patch" "$study/sample.patch"; do
    (cd "$work"; patch -s -F0 -p1 -i "$patchfile")
    compile "$phase/cadence.c"
    echo "$patchfile" | sed 's|.*/||'
    "$work/probe"
    name=${patchfile##*/}
    cmp handoff.tsv "$phase/${name%.patch}.tsv"
done > "$work/log.tsv"
cat "$work/log.tsv"
cmp "$work/log.tsv" "$phase/results.tsv"
echo 'PHASEFIT_U236_U237_OK modeled schedules only, hold remains'
DRIVER
sh "$driver" "${1:?original root}"
