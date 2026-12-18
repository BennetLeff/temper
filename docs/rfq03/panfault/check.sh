#!/bin/sh
set -eu
fault=$(cd "$(dirname "$0")" && pwd)
export fault
export group="$fault/../requestguard"
for dir in panfault requestguard stopage handoff entryage blowerretry panpath; do
    (cd "$fault/../$dir"; shasum -a256 --quiet -c results.sha256)
done
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT
export scratch
# Materialize U404 from its verified sources in the original sandbox.
# shellcheck disable=SC2016
sed -e 's@^age=.*@age="$group/../stopage"@' -e 's@age/replay.sh@scratch/replay.sh@' \
    "$group/../stopage/setup.sh" >"$scratch/setup"
sed '/^cp test\/CMakeLists.txt/,$d' "$group/replay.sh" >"$scratch/replay.sh"
# shellcheck disable=SC2016
printf '%s\n' '. "$fault/replay.sh"' >>"$scratch/replay.sh"
sh "$scratch/setup" "${1:?original Temper root}"
(cd "$1"; shasum -a256 --quiet -c "$fault/../originals.sha256")
echo 'U413 compared detector loss against valid absence in four states with the power service unbound.'
