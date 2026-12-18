#!/bin/sh
set -eu
trial=$(cd "$(dirname "$0")" && pwd)
export trial
# Only U4 may change between these boards. Retain the aperture and
# cross-layer checks, then compare U321 to the new placement separately.
# shellcheck disable=SC2016
sed 's@^here=.*@here="$trial"@' "$trial/../assembled/build.sh" >shaped.sh
sh shaped.sh "$1" "$2"
# shellcheck disable=SC2016
sed -e 's@^here=.*@here="$trial"@' -e '/^awk /d' -e '/^head -1 /d' "$trial/../assembled/export.sh" >compare.sh
sh compare.sh "$1"
