#!/bin/sh
set -eu
study=$(cd "$(dirname "$0")" && pwd)
export study
# Reuse the U325 verification of every non-front-paste plot and the nine U4 apertures.
# shellcheck disable=SC2016
sed 's@^trial=.*@trial="$study"@' "$study/../rimland/joint.sh" >joint.sh
sh joint.sh "$1" "$2"
