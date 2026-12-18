#!/bin/sh
# Run inside the U234 plots directory. An optional fourth plot must have
# the same decoded records except for the nine predicted dimensions.
set -eu
export LC_ALL=C
test "$#" -le 1
here=$(cd "$(dirname "$0")" && pwd)
(cd "$here"; shasum -a256 --quiet -c results.sha256)
shasum -a256 --quiet -c "$here/../windows/outputs.sha256" "$here/lands.sha256"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
rustc --edition 2021 -Dwarnings --test "$here/bounds.rs" -o "$tmp/tests"
"$tmp/tests"
rustc --edition 2021 -Dwarnings "$here/bounds.rs" -o "$tmp/bounds"
"$tmp/bounds" "$@" >"$tmp/limits.tsv"
cmp "$tmp/limits.tsv" "$here/limits.tsv"
if test "$#" = 1;then
    echo 'U242 matched the fourth plot against all predicted records.'
fi
echo 'U242 verified U4 rigid-motion bounds and equal-area geometry.'
