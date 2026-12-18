#!/bin/sh
set -eu
export LC_ALL=C
trial=$(cd "$(dirname "$0")" && pwd)
export trial
# shellcheck disable=SC2016
sed -e 's@^here=.*@here="$trial"@' -e 's@here/parent.sha256@here/../masktrial/parent.sha256@' \
 -e '/^case .*profile/d' -e 's@here/thermal.txt@here/../frontdrill/thermal.txt@' \
 "$trial/../frontdrill/build.sh" >stage.sh
sh stage.sh "$1" "$2"
