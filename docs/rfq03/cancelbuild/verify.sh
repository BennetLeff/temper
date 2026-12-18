#!/bin/sh
# Append only the turn cancellation change to the U260 target replay.
set -eu
phase=$(cd "$(dirname "$0")" && pwd)
export phase
(cd "$phase";shasum -a256 --quiet -c software.sha256)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
# shellcheck disable=SC2016
sed -e 's@^timing=.*@timing="$phase/../turntime"@' \
    -e 's@timing/insert.sh@phase/insert.sh@' -e '/^echo .U260/d' "$phase/../turntime/target.sh" >"$tmp/driver"
grep -Fq 'phase/insert.sh' "$tmp/driver"
sh "$tmp/driver" "${1:?original root}"
echo 'U291 matched two INHIBITED turn cancellation builds.'
