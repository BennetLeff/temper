#!/bin/sh
set -eu
here=$(cd "$(dirname "$0")" && pwd)
# No closer approach ending below 0.500 mm on this trial, including rails.
awk 'NR==FNR {if(FNR>1 && $7<$6 && $7<0.500) veto[$1]=1; next}
    !($1 in veto){print;n++} END{if(n!=13)exit 1}' "$here/../viaexposure/pairs.tsv" "$here/moves.tsv"
