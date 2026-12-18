#!/bin/sh
# Preserve the independent pair and read the symbol from two additional builds.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
(cd "$here";shasum -a256 --quiet -c build.sha256)
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
sh "$here/target.sh" "$1" >"$work/build" || { tail -20 "$work/build"; exit 1; }
cat "$work/build"
tail -5 "$work/build" | head -4 | cmp - "$here/images.sha256"
sh "$here/measure.sh" "$1" >"$work/size" || { tail -20 "$work/size"; exit 1; }
cat "$work/size"
awk '$2=="s_ui"' "$work/size" | cmp - "$here/sizes.txt"
echo 'U261 verified both ESP32-S3 UI symbol sizes against pinned ELFs.'
