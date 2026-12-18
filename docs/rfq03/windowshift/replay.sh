#!/bin/sh
# Keep the U262 script pinned. Inspect its actual export before scratch cleanup.
set -eu
shifted=$(cd "$(dirname "$0")" && pwd)
export shifted
(cd "$shifted/../finegrid";shasum -a256 --quiet -c results.sha256)
tmp=$(mktemp)
trap 'rm -f "$tmp"' EXIT
# shellcheck disable=SC2016
sed 's@^here=.*@here="$shifted/../finegrid"@' "$shifted/../finegrid/check.sh" >"$tmp"
# shellcheck disable=SC2016
echo '(cd plots;sh "$shifted/check.sh" oblong.art)' >>"$tmp"
sh "$tmp" "$1"
