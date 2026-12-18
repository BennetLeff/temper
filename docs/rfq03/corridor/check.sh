#!/bin/sh
# Use the original pinned R8 import, U92 placement and U100 underside replay.
set -eu
export LC_ALL=C
corridor=$(cd "$(dirname "$0")" && pwd)
export corridor
root=$(cd "${1:?original Temper root}" && pwd)
clock="$corridor/../clock"
identity(){
    (cd "$corridor";shasum -a 256 --quiet -c results.sha256)
    (cd "$clock";shasum -a 256 --quiet -c results.sha256)
    (cd "$root/worktrees/ctrl-c51/zapote/controller";shasum -a 256 --quiet -c "$clock/rules.sha256")
}
identity
runner=$(mktemp)
trap 'rm -f "$runner"' EXIT
# Substitute the new trials after U100, retaining both input checks and cleanup.
# shellcheck disable=SC2016
sed -e 's@^extension=.*@extension="$corridor/../terminals"@' \
    -e 's@^sh "$extension/boards.sh" "$root"$@sh "$corridor/boards.sh" "$root"@' \
    -e 's@^sh "$extension/audit.sh"$@sh "$corridor/review.sh" "$root"@' \
    "$corridor/../terminals/check.sh" >"$runner"
# shellcheck disable=SC2016
grep -Fqx 'sh "$corridor/boards.sh" "$root"' "$runner"
# shellcheck disable=SC2016
grep -Fqx 'sh "$corridor/review.sh" "$root"' "$runner"
sh "$runner" "$root"
identity
