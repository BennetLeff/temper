#!/bin/sh
set -eu
study_dir=$(cd "$(dirname "$0")" && pwd)
export study_dir
export group="$study_dir/../requestguard"
(cd "$study_dir"; shasum -a256 --quiet -c results.sha256)
for dir in requestguard stopage handoff entryage blowerretry panpath; do
    (cd "$study_dir/../$dir"; shasum -a256 --quiet -c results.sha256)
done
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
# Start with the same disposable code and controls as U404.
# shellcheck disable=SC2016
sed -e 's@^age=.*@age="$group/../stopage"@' -e 's@age/replay.sh@study_dir/replay.sh@' "$group/../stopage/setup.sh" >"$tmp/setup"
sh "$tmp/setup" "${1:?original Temper root}"
(cd "$1"; shasum -a256 --quiet -c "$study_dir/../originals.sha256")
echo 'U410 verified both Stop reads, pin timing, lock coverage and inhibited power. Host only.'
