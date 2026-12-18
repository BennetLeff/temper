#!/bin/sh
set -eu
sh "${phase:?target directory}/../demandbuild/insert.sh" "$1"
# shellcheck disable=SC2016
sed '/freshstart.*patched.sha256/a\
(cd main/platform && patch -s -F0 -p1 -i "$phase/../freshstart/age.patch" && shasum -a256 --quiet -c "$phase/../freshstart/bounded.sha256")
' "$1" >"$1.next"
grep -Fq 'freshstart/age.patch' "$1.next"
sh -n "$1.next"
mv "$1.next" "$1"
