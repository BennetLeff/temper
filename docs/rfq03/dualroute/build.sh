#!/bin/sh
# Rebuild on a fresh U324 copy, first the three rim vertices, then R86.
set -eu
export LC_ALL=C
trial=$(cd "$(dirname "$0")" && pwd)
export trial
(cd "$1";shasum -a256 --quiet -c "$trial/../rimland/route.sha256" "$trial/../rimland/parent.sha256")
# shellcheck disable=SC2016
sed -e 's@^here=.*@here="$trial/../frontdrill"@' \
    -e 's@here/parent.sha256@trial/../rimland/parent.sha256@' \
    -e 's@^case .*profile.*@cp "$trial/../maskreserve/moves.tsv" moves.tsv@' \
    -e '/^run .*edit.py/i\
run "$trial/../rimheadroom/edit.py"
' "$trial/../frontdrill/build.sh" >stage.sh
sh stage.sh "$1" "$2"
