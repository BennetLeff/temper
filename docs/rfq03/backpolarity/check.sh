#!/bin/sh
# Arguments are the U337 scratch path and original root, both absolute.
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
(cd "$here";shasum -a256 --quiet -c results.sha256)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cd "$tmp"
sh "$here/read.sh" "$1" "$2"
sh "$here/compile.sh"
./inspect >actual.tsv
cmp actual.tsv "$here/results.tsv"
# Test the validator itself after all input hashes have been checked.
reject(){
    file=$1
    mv "$file" saved
    sed "$2" saved >"$file"
    if cmp -s saved "$file" || ./inspect >mutated 2>log;then
        echo "Expected rejection for $file" >&2
        exit 1
    fi
    grep -Fq "$3" log || { cat log >&2;exit 1; }
    mv saved "$file"
}
reject controller_parts.ato '/^component EsdTvs3v3:/,/^#/s/signal K ~ pin 1/signal K ~ pin 2/' 'TVS definition'
reject trial.net 's/(name "rtd_force_p")/(name "rtd_force_n")/' 'schematic'
reject controller-B_Cu.gbl 's/^X206170000Y-25432000D03/SWAP/;s/^X207570000Y-25432000D03\*$/X206170000Y-25432000D03*/;s/^SWAP/X207570000Y-25432000D03/' 'bottom polarity'
reject controller-B_Paste.gbp 's/^X209650000Y-25513000D03/X209650001Y-25513000D03/' 'paste'
reject controller-B_Silkscreen.gbo 's/^X205610000Y/X208130000Y/' 'silk polarity mark'
reject library.tsv 's/100[.]8891/103.8891/' 'library ordering'
reject mirror.csv '/^"D5",/s/,-216[.]420000,/,216.420000,/' 'mirror export'
reject changes.tsv '/^C42[[:space:]]/s/180$/0/' 'trial rotation'
./inspect |cmp - "$here/results.tsv"
echo 'U354 verified sixteen pads, four cathode bars and eight rejected polarity or placement changes.'
