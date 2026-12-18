#!/bin/sh
set -eu
export LC_ALL=C
expiry=$(cd "$(dirname "$0")" && pwd)
export expiry
(cd "$expiry"; shasum -a 256 --quiet -c results.sha256)
driver=$(mktemp)
trap 'rm -f "$driver"' EXIT
# shellcheck disable=SC2016
sed -e 's@^study=.*@study="$expiry/../input"@' -e '/^for trial in/,$d' \
    "$expiry/../input/check.sh" > "$driver"
cat >> "$driver" <<'DRIVER'
(cd "$work"; patch -s -F0 -p1 -i "$here/firmware-audit/back.patch")
cp "$work/transport.inc" "$work/initial.inc"
for patchfile in "$study/sample.patch" "$expiry/turn.patch"; do
    (cd "$work"; patch -s -F0 -p1 -i "$patchfile")
    sed 's/clock_ms = UINT32_MAX - 80u/clock_ms = UINT32_MAX - 375u/' "$work/initial.inc" >"$work/transport.inc"
    compile "$expiry/ages.c"
    echo "${patchfile##*/}"
    "$work/probe"
done >"$work/measured.tsv"
(cd "$work"; shasum -a 256 --quiet -c "$expiry/patched.sha256")
cat "$work/measured.tsv"
cmp "$work/measured.tsv" "$expiry/results.tsv"
cp "$work/initial.inc" "$work/transport.inc"
compile "$study/overlap.c"
"$work/probe" >"$work/transport.txt"
sed '1,/^U231$/d' "$study/results.txt" >"$work/expected.txt"
cmp "$work/transport.txt" "$work/expected.txt"
echo 'EXPIRY_U244_U246_OK host queue only, hold remains'
DRIVER
sh "$driver" "${1:?original root}"
