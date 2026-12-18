#!/bin/sh
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
export here
parent=$(cd "$1" && pwd)
root=$(cd "$2" && pwd)
test -f "$parent/.scratch"
case "$parent" in
    */rimfront) manifest=parent.sha256;;
    */rimreserve) manifest=reserve.sha256;;
    *) exit 1;;
esac
(cd "$parent";shasum -a256 --quiet -c "$here/$manifest")
profile=${3:-uniform}
case "$profile" in uniform|equal) export profile;; *) exit 1;; esac
mkdir oblong
# Use the pinned U243 editor to center the grid before replacing each rectangle.
# shellcheck disable=SC2016
sed -e "s/parent[.]sha256/$manifest/g" -e 's/^here=.*/:/' -e 's@^    mv tmp .*@    awk -f "$here/outline.awk" tmp >"$file"@' "$here/../windows/build.sh" >build.sh
(cd oblong;sh ../build.sh "$parent" "$root" oblong)
