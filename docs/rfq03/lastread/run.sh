#!/bin/sh
set -eu
here=$(cd "$(dirname "$0")" && pwd)
export latest="$here" confirm="$here/../startconfirm" wake="$here/../startwindow" soon="$here/../freshstart"
for module in "$confirm" "$soon" "$soon/../jitterguard";do
    (cd "$module";shasum -a256 --quiet -c results.sha256)
done
tmp=$(mktemp)
trap 'rm -f "$tmp"' EXIT
# shellcheck disable=SC2016
sed -e 's@^study=.*@study="$soon/../jitterguard"@' -e 's@checkroot/cases.sh@latest/cases.sh@' \
    -e 's@checkroot/results.tsv@latest/results.tsv@' "$soon/../jitterguard/run.sh" >"$tmp"
grep -Fq 'latest/cases.sh' "$tmp"
sh "$tmp" "${1:?original root}"
