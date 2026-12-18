#!/bin/sh
set -eu
group=$(cd "$(dirname "$0")" && pwd)
export group
(cd "$group"; shasum -a256 --quiet -c results.sha256)
for dir in stopage handoff entryage blowerretry panpath; do
    (cd "$group/../$dir"; shasum -a256 --quiet -c results.sha256)
done
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
# Reuse U388's verified materialization through U366.
# shellcheck disable=SC2016
sed -e 's@^age=.*@age="$group/../stopage"@' -e 's@age/replay.sh@group/replay.sh@' "$group/../stopage/setup.sh" >"$tmp/setup"
sh "$tmp/setup" "${1:?original Temper root}"
(cd "$1"; shasum -a256 --quiet -c "$group/../originals.sha256")
echo 'U406 verified four host replays with the combined button, Stop and blower changes.'
