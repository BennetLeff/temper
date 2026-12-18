#!/bin/sh
set -eu
sh "${phase:?target directory}/../lastbuild/insert.sh" "$1"
# shellcheck disable=SC2016
sed '/lastread.*patched.sha256/a\
shasum -a256 --quiet -c "$phase/../blowerretry/base.sha256" && patch -s -F0 -p1 -i "$phase/../blowerretry/deny.patch" && shasum -a256 --quiet -c "$phase/../blowerretry/fixed.sha256"
' "$1" >"$1.next"
grep -Fq 'blowerretry/deny.patch' "$1.next"
cat >>"$1.next" <<'TAIL'
sh "$phase/link.sh" "$PWD"
TAIL
sh -n "$1.next"
mv "$1.next" "$1"
