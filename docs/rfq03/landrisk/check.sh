#!/bin/sh
# Replay U171 against the original quote before using its contact coordinates.
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "${1:?original Temper root}" && pwd)
(cd "$here" && shasum -a256 --quiet -c results.sha256)
sh "$here/../shortages/check.sh" "$root"
(cd "$root" && shasum -a256 --quiet -c "$here/../originals.sha256")
t=$(mktemp -d)
trap 'rm -rf "$t"' EXIT
cd "$t"
cp "$here/../shortages/contacts.tsv" .
rustc --edition=2021 -Dwarnings "$here/screen.rs" -o screen
rustc --edition=2021 -Dwarnings --test "$here/screen.rs" -o controls
./controls
./screen >bounds.tsv
cmp bounds.tsv "$here/bounds.tsv"
cat bounds.tsv
reject() {
    sed "$1" "$here/../shortages/contacts.tsv" > contacts.tsv
    if ./screen >bad.tsv 2>failure.log; then
        echo "Unexpected acceptance of $1" >&2
        exit 1
    fi
    grep -Fq "$2" failure.log
}
reject '/^U21/s/49550000/49550001/' 'pin pitch'
reject '/^U21/s/46862500/46862600/' 'land symmetry'
reject '/^U21/s/1325000/1100000/' 'quoted D12'
echo 'U455 verified five U21 pads and a 33 µm modeled stencil limit. No process approval.'
