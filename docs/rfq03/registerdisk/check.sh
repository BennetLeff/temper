#!/bin/sh
set -eu
here=$(cd "$(dirname "$0")" && pwd)
profile=$2
case "$profile" in
    u307|u321|u325) ;;
    *) exit 1;;
esac
(cd "$here";shasum -a256 --quiet -c results.sha256)
out=$(mktemp)
trap 'rm -f "$out"' EXIT
sh "$here/run.sh" "$1" >"$out"
cmp "$out" "$here/$profile.tsv"
echo "Verified continuous translation bounds for $profile."
