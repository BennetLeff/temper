#!/bin/sh
set -eu
sh "${phase:?target directory}/../wakebuild/insert.sh" "$1"
# shellcheck disable=SC2016
sed '/startwindow.*patched.sha256/a\
(cd main/platform && patch -s -F0 -p1 -i "$phase/../startconfirm/confirm.patch" && shasum -a256 --quiet -c "$phase/../startconfirm/patched.sha256")
' "$1" >"$1.next"
grep -Fq 'startconfirm/confirm.patch' "$1.next"
sh -n "$1.next"
mv "$1.next" "$1"
