#!/bin/sh
set -eu
here=$(cd "$(dirname "$0")" && pwd)
(cd "$here";shasum -a256 --quiet -c results.sha256)
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
sh "$here/run.sh" "${1:?original root}" >"$work/log" || { tail -10 "$work/log";exit 1; }
cd "$work"
sed -n '/^compact ticks/,$p' log >trace
shasum -a256 --quiet -c "$here/trace.sha256"
grep -v '^miss' trace >summary
cmp summary "$here/summary.tsv"
cat summary
echo 'U277 verified both polling schedules across 120 stimulus times and ten phases.'
