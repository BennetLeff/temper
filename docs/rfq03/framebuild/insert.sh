#!/bin/sh
set -eu
sh "${phase:?target directory}/../releasebuild/insert.sh" "$1"
# shellcheck disable=SC2016
sed '/jitterguard\/stagger-raw.sha256/a\
(cd main/platform && patch -s -F0 -p1 -i "$phase/../liftguard/frame.patch" && shasum -a256 --quiet -c "$phase/../liftguard/patched.sha256")
' "$1" >"$1.next"
grep -Fq 'liftguard/frame.patch' "$1.next"
sh -n "$1.next"
mv "$1.next" "$1"
