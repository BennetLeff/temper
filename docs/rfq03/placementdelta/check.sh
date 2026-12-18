#!/bin/sh
set -eu
here=$(cd "$(dirname "$0")" && pwd)
(cd "$here";shasum -a256 --quiet -c results.sha256)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cd "$tmp"
sh "$here/read.sh" "$@"
sed -n '/^fn csv(/,/^}/p' "$here/../fieldcheck/audit.rs" >delta.rs
cat "$here/compare.rs" >>delta.rs
rustc --edition 2021 -Dwarnings delta.rs -o delta
./delta >actual.tsv
cmp actual.tsv "$here/changes.tsv"
for change in '/^C42,/s/Bottom/Top/' '/^J3,/s/-23.562mm/-23.426mm/' '/^D3,/s/Bottom,0/Bottom,180/';do
    sed "$change" parent.centres >final.centres
    if ./delta >/dev/null 2>reject;then exit 1;fi
    grep -q 'panicked' reject
done
echo 'U339 verified twelve placement changes, eight face changes and three rejected substitutions.'
