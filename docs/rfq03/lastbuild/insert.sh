#!/bin/sh
set -eu
sh "${phase:?target directory}/../confirmbuild/insert.sh" "$1"
# shellcheck disable=SC2016
sed '/startconfirm.*patched.sha256/a\
(cd main/platform && patch -s -F0 -p1 -i "$phase/../lastread/final.patch" && shasum -a256 --quiet -c "$phase/../lastread/patched.sha256")
' "$1" >"$1.next"
grep -Fq 'lastread/final.patch' "$1.next"
sh -n "$1.next"
mv "$1.next" "$1"
