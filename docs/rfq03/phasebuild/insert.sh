#!/bin/sh
set -eu
sh "${timing:?U260 directory}/insert.sh" "$1"
# shellcheck disable=SC2016
sed '/compact[.]patch/a\
(cd main/platform && patch -s -F0 -p1 -i "$phase/../readphase/stagger.patch" && shasum -a256 --quiet -c "$phase/../readphase/patched.sha256")
' "$1" >"$1.next"
grep -Fq 'stagger.patch' "$1.next"
sh -n "$1.next"
mv "$1.next" "$1"
