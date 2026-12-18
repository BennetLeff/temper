#!/bin/sh
# New U298 parent. Retain every U280 tool, sidecar and layout gate.
set -eu
export LC_ALL=C
parent=$(cd "$1" && pwd)
root=$(cd "$2" && pwd)
study=$(cd "$(dirname "$0")" && pwd)
base="$study/../frontdrill"
export base study
test -f "$parent/.scratch"
(cd "$parent";shasum -a256 --quiet -c "$study/in2.sha256")
# shellcheck disable=SC2016
sed -e 's@^here=.*@here="$base"@' -e 's@^case .*profile.*@cp "$study/../viascan/moves.tsv" moves.tsv@' \
    -e 's@here/parent.sha256@study/in2.sha256@' "$base/build.sh" >build.sh
sh build.sh "$parent" "$root"
cmp moves.tsv "$study/../viascan/moves.tsv"
