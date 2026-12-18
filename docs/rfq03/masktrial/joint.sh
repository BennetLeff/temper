#!/bin/sh
set -eu
trial=$(cd "$(dirname "$0")" && pwd)
export trial
# shellcheck disable=SC2016
sed 's@^study=.*@study="$trial"@' "$trial/../viafan/joint.sh" >joint.sh
sh joint.sh "$1" "$2"
