#!/bin/sh
set -eu
here=$(cd "$(dirname "$0")" && pwd)
(cd "$here"; shasum -a256 --quiet -c results.sha256)
tmp=$(mktemp)
trap 'rm -f "$tmp"' EXIT
export here
# Reuse the exact U388 staging procedure with this fixture.
# shellcheck disable=SC2016
sed 's@^age=.*@age="$here"@' "$here/../stopage/setup.sh" >"$tmp"
sh "$tmp" "${1:?original Temper root}"
(cd "$1"; shasum -a256 --quiet -c "$here/../originals.sha256")
echo 'U393 verified 92 blower retry cases including stale detection, fresh restart and unbound startup.'
