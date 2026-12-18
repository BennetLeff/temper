#!/bin/sh
set -eu
sh "${timing:?U260 directory}/insert.sh" "$1"
# shellcheck disable=SC2016
sed '/compact[.]patch/a\
(cd main/platform && patch -s -F0 -p1 -i "$phase/../earlyread/cancel.patch" && shasum -a256 --quiet -c "$phase/../earlyread/patched.sha256")\
(cd main/platform && patch -s -F0 -p1 -i "$phase/../readphase/stagger.patch" && shasum -a256 --quiet -c "$phase/../turnguard/combined.sha256")\
(cd main/platform && patch -s -F0 -p1 -i "$phase/../turnguard/release.patch" && shasum -a256 --quiet -c "$phase/../turnguard/patched.sha256")
' "$1" >"$1.next"
grep -Fq "release.patch" "$1.next"
sh -n "$1.next"
mv "$1.next" "$1"
