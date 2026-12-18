#!/bin/sh
set -eu
sh "${phase:?target directory}/../framebuild/insert.sh" "$1"
# shellcheck disable=SC2016
sed '/liftguard.*patched.sha256/a\
(cd main/platform && patch -s -F0 -p1 -i "$phase/../freshstart/demand.patch" && shasum -a256 --quiet -c "$phase/../freshstart/patched.sha256")
' "$1" >"$1.next"
grep -Fq 'freshstart/demand.patch' "$1.next"
sh -n "$1.next"
mv "$1.next" "$1"
