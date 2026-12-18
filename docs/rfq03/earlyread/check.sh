#!/bin/sh
# U284–286. Run at the U260 boundary before all of its transport and expiry regressions.
set -eu
candidate=$(cd "$(dirname "$0")" && pwd)
export candidate
(cd "$candidate";shasum -a256 --quiet -c results.sha256)
(cd "$candidate/../readphase";shasum -a256 --quiet -c results.sha256)
tmp=$(mktemp)
trap 'rm -f "$tmp"' EXIT
# shellcheck disable=SC2016
sed -e 's@^timing=.*@timing="$candidate/../turntime"@' -e '/^compile .*overlap.c/i\
CASES
' "$candidate/../turntime/check.sh" | sed -e "/^CASES/r $candidate/cases.sh" -e '/^CASES/d' >"$tmp"
grep -q 'early compact cancel' "$tmp"
sh "$tmp" "${1:?original root}"
echo 'U286 verified queue cancellation and rejected premature Hall publication.'
