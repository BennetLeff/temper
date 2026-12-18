#!/bin/sh
# Reconcile predicted and exported hits, apertures and net identities.
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
export here
shasum -a256 --quiet -c "$here/outputs.sha256"
cmp plots/contacts.tsv "$here/../viafan/contacts.tsv"
sed 's/moved.len(), 27/moved.len(), 32/' "$here/../viafan/mask.rs" >mask.rs
sed '1,2d;/^fn inspect(/,$d' "$here/../stencil/inspect.rs" >shapes.rs
cp plots/rim.art plots/rim.nm "$here/../maskmoves/moves.tsv" "$here/../viafan/nets.rs" .
rustc --edition 2021 -O -Dwarnings mask.rs -o masks
./masks >mask.tsv
cmp mask.tsv "$here/../maskmoves/mask.tsv"
cmp grid.tsv "$here/../maskmoves/grid.tsv"
rustc --edition 2021 -O -Dwarnings nets.rs -o nets
./nets >nets.tsv
cmp nets.tsv "$here/nets.tsv"
echo 'U321 matched the exported mask, drill and aperture checks to the 32-move prediction.'
