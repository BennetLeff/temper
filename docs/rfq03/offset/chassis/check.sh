#!/bin/sh
# Rebuild the controller and then measure the same balanced board in R43.
set -eu
export LC_ALL=C
chassis=$(cd "$(dirname "$0")" && pwd)
export chassis
root=$(cd "${1:?original Temper root}" && pwd)
identity(){
    (cd "$chassis"; shasum -a 256 --quiet -c results.sha256)
}
identity
runner=$(mktemp)
trap 'rm -f "$runner"' EXIT
# The scratch directory is removed by the parent runner. Extend it before cleanup.
# shellcheck disable=SC2016
sed -e 's@^returns=.*@returns="$chassis/../../returns"@' \
    -e '/^END_OFFSET$/i\
sh "$chassis/measure.sh" "$root"
' "$chassis/../../returns/check.sh" >"$runner"
# shellcheck disable=SC2016
grep -Fqx 'sh "$chassis/measure.sh" "$root"' "$runner"
sh "$runner" "$root" --offset
identity
