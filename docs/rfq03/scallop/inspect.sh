#!/bin/sh
# In the export directory. Test mutations on separate copies of raw Gerber.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
profile=$1
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
rustc --edition 2021 -O -Dwarnings "$here/verify.rs" -o "$tmp/verify"
"$tmp/verify" "$profile" >"$tmp/margins"
cmp "$tmp/margins" "$here/$profile.tsv"
tail -1 "$tmp/margins"
cp rim.art rim.nm rim.F_Paste.gtp "$tmp/"
cp oblong.F_Paste.gtp "$tmp/control"
cd "$tmp"
reject(){
    sed "$1" control >oblong.F_Paste.gtp
    if ./verify "$profile" >out 2>err;then exit 1;fi
    grep -Fq "$2" err || { head -2 err;exit 1; }
}
reject 's/^X205100000Y-50810000D03/X205101000Y-50810000D03/' 'assertion'
reject 's/0[.]495000/0.494000/g' 'wrong contour'
reject 's/^X199250000Y-41690000D03/X199251000Y-41690000D03/' 'unrelated front paste change'
reject 's/^%ADD46FreePoly0,0[.]000000/%ADD46FreePoly0,1.000000/' 'assertion'
echo "U275 rejected four altered $profile Gerbers."
