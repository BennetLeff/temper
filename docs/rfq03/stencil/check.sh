#!/bin/sh
# Extend the verified U127 replay before its disposable directory disappears.
set -eu
export LC_ALL=C
stencil=$(cd "$(dirname "$0")" && pwd)
chassis="$stencil/../offset/chassis"
export stencil chassis
root=$(cd "${1:?original Temper root}" && pwd)
identity(){
    (cd "$stencil";shasum -a 256 --quiet -c results.sha256)
    (cd "$chassis";shasum -a 256 --quiet -c results.sha256)
}
identity
runner=$(mktemp)
trap 'rm -f "$runner"' EXIT
# shellcheck disable=SC2016
sed -e 's@^returns=.*@returns="$stencil/../returns"@' \
    -e '/^END_OFFSET$/i\
sh "$stencil/audit.sh" "$root"\
sh "$stencil/../j7/locate.sh"\
sh "$chassis/measure.sh" "$root"
' "$stencil/../returns/check.sh" >"$runner"
# shellcheck disable=SC2016
grep -Fqx 'sh "$stencil/audit.sh" "$root"' "$runner"
# shellcheck disable=SC2016
grep -Fqx 'sh "$stencil/../j7/locate.sh"' "$runner"
# shellcheck disable=SC2016
grep -Fqx 'sh "$chassis/measure.sh" "$root"' "$runner"
sh "$runner" "$root" --offset
identity
