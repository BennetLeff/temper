#!/bin/sh
set -eu
sh "${phase:?target directory}/../agebuild/insert.sh" "$1"
# shellcheck disable=SC2016
sed '/freshstart.*bounded.sha256/a\
(cd main/platform && patch -s -F0 -p1 -i "$phase/../startwindow/wake.patch" && shasum -a256 --quiet -c "$phase/../startwindow/patched.sha256")
' "$1" >"$1.next"
grep -Fq 'startwindow/wake.patch' "$1.next"
sh -n "$1.next"
mv "$1.next" "$1"
