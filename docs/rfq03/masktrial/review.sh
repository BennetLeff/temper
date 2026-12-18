#!/bin/sh
set -eu
export LC_ALL=C
trial=$(cd "$(dirname "$0")" && pwd)
export trial
# Use the same clock, analog, rim and native copper comparisons as U306.
# shellcheck disable=SC2016
sed -e 's@^study=.*@study="$trial"@' -e 's@study/in2.sha256@study/rim.sha256@g' \
    -e 's@/viascan/predicted.tsv@/maskmoves/predicted.tsv@' -e '/^echo .U306/d' "$trial/../viafan/review.sh" >review.sh
sh review.sh "$1" "$2"
echo 'U320 verified 32 via movements, 141 proximity rows and all 524 rim samples.'
