#!/bin/sh
set -eu
sed -n -e '/^%AMFreePoly0/,/^G04 Aperture macros list end/p' -e '/^%ADD.*FreePoly/p' -e '/^D46\*/,/^D55\*/p' "$1"
awk '/^T1$/{active=1;next} /^T/{active=0} active && /^X/{split(substr($0,2),a,"Y-");if((a[1]-206.5)^2+(a[2]-49.41)^2<16) print}' "$2" |LC_ALL=C sort
