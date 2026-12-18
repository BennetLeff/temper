#!/bin/sh
set -eu
here=$(cd "$(dirname "$0")" && pwd)
export soon="$here"
(cd "$soon/../jitterguard";shasum -a256 --quiet -c results.sha256)
tmp=$(mktemp)
trap 'rm -f "$tmp"' EXIT
# shellcheck disable=SC2016
sed -e 's@^study=.*@study="$soon/../jitterguard"@' -e 's@checkroot/cases.sh@soon/cases.sh@' \
    -e 's@checkroot/results.tsv@soon/results.tsv@' "$soon/../jitterguard/run.sh" >"$tmp"
grep -Fq 'soon/cases.sh' "$tmp"
sh "$tmp" "${1:?original root}"
