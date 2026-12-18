#!/bin/sh
# Apply the U275 equal-area profile only to the hash-checked retained parent.
set -eu
export LC_ALL=C profile=equal
here=$(cd "$(dirname "$0")" && pwd)
export here
parent=$(cd "$1" && pwd)
root=$(cd "$2" && pwd)
test -f "$parent/.scratch"
(cd "$parent";shasum -a256 --quiet -c "$here/parent.sha256")
mkdir oblong
# shellcheck disable=SC2016
sed -e 's/^here=.*/:/' -e 's@^    mv tmp .*@    awk -f "$here/../scallop/outline.awk" tmp >"$file"@' "$here/../windows/build.sh" >build.sh
(cd oblong;sh ../build.sh "$parent" "$root" oblong)
