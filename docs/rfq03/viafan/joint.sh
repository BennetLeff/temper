#!/bin/sh
set -eu
export LC_ALL=C
study=$(cd "$(dirname "$0")" && pwd)
export study
parent=$(cd "$1" && pwd)
root=$(cd "$2" && pwd)
# Reuse U295 with an independently checked parent and the same U275 contour.
# shellcheck disable=SC2016
sed 's@^here=.*@here="$study"@' "$study/../assembled/build.sh" >shaped.sh
sh shaped.sh "$parent" "$root"
sh "$study/../assembled/export.sh" "$parent"
