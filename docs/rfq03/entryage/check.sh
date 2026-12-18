#!/bin/sh
set -eu
entry=$(cd "$(dirname "$0")" && pwd)
export entry
(cd "$entry"; shasum -a256 --quiet -c results.sha256)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
# Reuse U388's verified materialization through U366.
# shellcheck disable=SC2016
sed -e 's@^age=.*@age="$entry/../stopage"@' -e 's@age/replay.sh@entry/replay.sh@' "$entry/../stopage/setup.sh" >"$tmp/setup"
sh "$tmp/setup" "${1:?original Temper root}"
(cd "$1"; shasum -a256 --quiet -c "$entry/../originals.sha256")
echo 'U397 verified button handoff expiry, mid-poll vetoes, fresh retries and the final sampling limit.'
