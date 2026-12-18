#!/bin/sh
set -eu
# Alter measurements only in the temporary trial and insist on semantic rejection.
reject(){
    cp "$1" original
    sed "$2" original >"$1"
    if cmp -s original "$1";then echo "No mutation $2" >&2; exit 1;fi
    if ./inspect >mutant.log 2>&1; then echo "Accepted $2" >&2;exit 1;fi
    grep -Fq 'panicked' mutant.log
    mv original "$1"
}
reject pins.tsv 's/passive+no_connect/passive/'
reject before/pins.tsv '/^R159[[:space:]]/d'
reject items.tsv '/^pad.*J16/s/bias_good_j16/permit/'
reject mix/balanced/items.tsv '/^route.*bias_good_j16/s/220600000/220650000/'
reject plots/controller-F_Cu.gtl 's/X29435000Y-78100000D03/X29435000Y-78100000D01/'
reject mix/balanced/plots/controller-In2_Cu.g2 's/unconnected-(J4-Pad1)/bias_good_j16/'
reject mix/balanced/plots/controller-B_Cu.gbl 's/X220300000Y-68000000D01/X220300000Y-68005000D01/'
reject mix/balanced/plots/controller-F_Paste.gtp 's/X221850000Y-74150000D03/X221850000Y-74125000D03/'
reject mix/balanced/plots/controller-F_Mask.gts 's/X223700000Y-70800000D03/X223700000Y-70810000D03/'
./inspect
