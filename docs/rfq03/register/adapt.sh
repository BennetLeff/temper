#!/bin/sh
# U184 readers, updating the reference and C45.1 coordinate for J3.4.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
# shellcheck disable=SC2016
sed -e 's@../backvias/@../angular/@g' \
    -e 's@^here=.*@here=$1@' \
    -e 's@"$1/worktrees@"$2/worktrees@g' \
    -e '/^    sed .*213750000/c\
    sed -e "s/215925000,21610000/215860000,21650000/" -e "s/others\\[1\\].1-=60000/others[1].0+=65000; others[1].1-=100000/" "../angular/$name.rs" >"$name.rs"
' -e 's/Angular trial verified against U168/Registration trial verified against U184/' "$here/../angular/inspect.sh" > inspect.sh
