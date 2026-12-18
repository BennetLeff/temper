#!/bin/sh
set -eu
here=$(cd "$(dirname "$0")" && pwd)
export lift="$here"
(cd "$lift/../jitterguard";shasum -a256 --quiet -c results.sha256)
tmp=$(mktemp)
trap 'rm -f "$tmp"' EXIT
# shellcheck disable=SC2016
sed -e 's@^study=.*@study="$lift/../jitterguard"@' -e 's@checkroot/cases.sh@lift/cases.sh@' \
    -e 's@checkroot/results.tsv@lift/results.tsv@' "$lift/../jitterguard/run.sh" >"$tmp"
grep -Fq 'lift/cases.sh' "$tmp"
sh "$tmp" "${1:?original root}"
