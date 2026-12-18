#!/bin/sh
set -eu
# shellcheck disable=SC2016
sed '/queuebuild\/applied.sha256/a\
(cd main/platform && patch -s -F0 -p1 -i "$timing/compact.patch" && shasum -a256 --quiet -c "$timing/patched.sha256")
' "$1" >"$1.new"
grep -Fq 'compact.patch' "$1.new"
sh -n "$1.new"
mv "$1.new" "$1"
