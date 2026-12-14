#!/bin/sh
# Recover the U41 R8 adapter and platform logic in an isolated copy.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
src=$(cd "$here/../../.." && pwd)
prior=37aaa83466257cde31430644f3235f4a80d5f4c0
temp=$(mktemp -d)
trap 'rm -rf "$temp"' EXIT
cp -R "${1:?integrated R8 firmware}" "$temp/fw"
cd "$temp/fw"
git -C "$src" diff --no-ext-diff --no-color "$prior" -- firmware > "$temp/changes.diff"
patch -s -R -F0 -p2 -i "$temp/changes.diff"
shasum -a 256 --quiet -c "$here/integrated.sha256"
shasum -a 256 --quiet -c "$here/adapter.sha256"
status=0
sh "$here/../pairing/sample.sh" . > "$temp/old" || status=$?
cat "$temp/old"
test "$status" = 3
grep -Fxq 'False trips: idle 6000/8000, run 6000/8000, early 999/1000, gap 999/1000, stale 1/2.' "$temp/old"
