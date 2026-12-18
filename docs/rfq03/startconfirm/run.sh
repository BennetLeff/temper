#!/bin/sh
set -eu
here=$(cd "$(dirname "$0")" && pwd)
export confirm="$here" wake="$here/../startwindow" soon="$here/../freshstart"
(cd "$soon";shasum -a256 --quiet -c results.sha256)
(cd "$soon/../jitterguard";shasum -a256 --quiet -c results.sha256)
tmp=$(mktemp)
trap 'rm -f "$tmp"' EXIT
# shellcheck disable=SC2016
sed -e 's@^study=.*@study="$soon/../jitterguard"@' -e 's@checkroot/cases.sh@confirm/cases.sh@' \
    -e 's@checkroot/results.tsv@confirm/results.tsv@' "$soon/../jitterguard/run.sh" >"$tmp"
grep -Fq 'confirm/cases.sh' "$tmp"
sh "$tmp" "${1:?original root}"
