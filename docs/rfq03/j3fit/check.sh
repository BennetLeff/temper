#!/bin/sh
# Rebuild from pinned R8-VIA inputs and discard both temporary controller boards.
set -eu
export LC_ALL=C
j3fit=$(cd "$(dirname "$0")" && pwd)
stencil="$j3fit/../stencil"
chassis="$j3fit/../offset/chassis"
export j3fit stencil chassis
root=$(cd "${1:?original Temper root}" && pwd)
identity(){
    for dir in "$stencil" "$chassis" "$j3fit";do
        (cd "$dir";shasum -a 256 --quiet -c results.sha256)
    done
}
identity
runner=$(mktemp)
trap 'rm -f "$runner"' EXIT
# shellcheck disable=SC2016
sed -e 's@^returns=.*@returns="$stencil/../returns"@' \
    -e '/^END_OFFSET$/i\
sh "$stencil/audit.sh" "$root"\
sh "$stencil/../j7/locate.sh"\
sh "$j3fit/run.sh" "$root"\
(cd j3fit;sh "$j3fit/chassis.sh" "$root";cmp fit.tsv "$j3fit/fit.tsv")
' "$stencil/../returns/check.sh" >"$runner"
# shellcheck disable=SC2016
grep -Fqx 'sh "$j3fit/run.sh" "$root"' "$runner"
sh "$runner" "$root" --offset
identity
