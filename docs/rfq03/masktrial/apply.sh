#!/bin/sh
# Apply the 32 movements once to the new rim parent, using the U306 editor.
set -eu
export LC_ALL=C
trial=$(cd "$(dirname "$0")" && pwd)
export trial
# shellcheck disable=SC2016
sed -e 's@^study=.*@study="$trial"@' -e 's@/viascan/@/maskmoves/@g' \
    -e 's@study/in2.sha256@study/rim.sha256@g' "$trial/../viafan/apply.sh" >apply.sh
sh apply.sh "$1" "$2"
