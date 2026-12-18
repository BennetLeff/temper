#!/bin/sh
set -eu
here=$(cd "$(dirname "$0")" && pwd)
parent=$(cd "$1" && pwd)
root=$(cd "$2" && pwd)
(cd "$here";shasum -a256 --quiet -c results.sha256)
sh "$here/build.sh" "$parent" "$root"
sh "$here/export.sh" "$parent"
shasum -a256 --quiet -c "$here/outputs.sha256"
cmp plots/contacts.tsv "$here/contacts.tsv"
echo 'U295 verified 180 land contacts, 168 at paste, on the combined board.'
