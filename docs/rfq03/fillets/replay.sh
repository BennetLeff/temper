#!/bin/sh
# Verify rounding on the pinned U275 export before its disposable cleanup.
set -eu
rounding=$(cd "$(dirname "$0")" && pwd)
export rounding
tmp=$(mktemp)
trap 'rm -f "$tmp"' EXIT
# shellcheck disable=SC2016
sed -e 's@^here=.*@here="$rounding/../scallop"@' -e '/sh "$here\/inspect.sh"/a\
        if test "$profile" = equal;then sh "$rounding/check.sh";fi
' "$rounding/../scallop/check.sh" >"$tmp"
grep -q 'rounding/check.sh' "$tmp"
sh "$tmp" "$1"
