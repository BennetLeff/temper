#!/bin/sh
set -eu
export LC_ALL=C
timing=$(cd "$(dirname "$0")" && pwd)
export timing
(cd "$timing";shasum -a256 --quiet -c results.sha256 target.sha256)
(cd "$timing/../expiry";shasum -a256 --quiet -c results.sha256)
driver=$(mktemp)
trap 'rm -f "$driver"' EXIT
# shellcheck disable=SC2016
sed -e 's@^study=.*@study="$timing/../input"@' -e '/^for trial in/,$d' "$timing/../input/check.sh" >"$driver"
cat >>"$driver" <<'DRIVER'
expiry="$here/expiry"
(
    cd "$work"
    for p in "$here/firmware-audit/back.patch" "$study/sample.patch" "$expiry/turn.patch";do
        patch -s -F0 -p1 -i "$p"
    done
    shasum -a256 --quiet -c "$expiry/patched.sha256"
    sed -n '/^static unsigned turn_count_locked/,/^\/\* UI task only/p' ui_esp32.c >full.inc
    patch -s -F0 -p1 -i "$timing/compact.patch"
    shasum -a256 --quiet -c "$timing/patched.sha256"
)
compile "$study/overlap.c"
"$work/probe" > "$work/transport.txt"
sed '1,/^U231$/d' "$study/results.txt" | cmp - "$work/transport.txt"
sed -i.bak 's/clock_ms = UINT32_MAX - 80u/clock_ms = UINT32_MAX - 375u/' "$work/transport.inc"
compile "$expiry/ages.c"
"$work/probe" >"$work/ages"
sed '1,/^turn.patch$/d' "$expiry/results.tsv" | tail -n +2 >"$work/prior"

tail -n +2 "$work/ages" | cmp - "$work/prior"
head -1 "$work/ages"
compile "$timing/compare.c"
"$work/probe"
echo 'U259 matched the 64-bit turn queue across all prefix splits and ordered streams.'
DRIVER
sh "$driver" "${1:?original root}"
