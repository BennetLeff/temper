#!/bin/sh
set -eu
study_dir=$(cd "$(dirname "$0")" && pwd)
export study_dir
export group="$study_dir/../requestguard" fault="$study_dir/../panfault"
for dir in panfresh panreturn panfault stopread requestguard stopage handoff entryage blowerretry panpath; do
    (cd "$study_dir/../$dir"; shasum -a256 --quiet -c results.sha256)
done
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
# Run in U404's disposable copy after the original R8 identity checks.
# shellcheck disable=SC2016
sed -e 's@^age=.*@age="$group/../stopage"@' -e 's@age/replay.sh@study_dir/replay.sh@' "$group/../stopage/setup.sh" >"$tmp/setup"
sh "$tmp/setup" "${1:?original Temper root}"
(cd "$1"; shasum -a256 --quiet -c "$study_dir/../originals.sha256")
echo 'U425 verified capture identity, clock wrap and stale detector responses with power inhibited.'
