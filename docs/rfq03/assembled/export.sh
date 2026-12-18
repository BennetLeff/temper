#!/bin/sh
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
export base="$here/../scallop"
# The 13 via moves must change only the plated file of the U280 control.
# The second comparison requires all masks, drill outputs and copper to
# remain byte-identical to that drilled control when shaping front paste.
# shellcheck disable=SC2016
sed -e 's/^here=.*/here=$base/' -e '/^sed .*joinart\/inputs/d' \
 -e '/^head -7 /d' "$base/export.sh" >export.sh
sh export.sh "$1"
cd plots
awk '$1=="rim" && $2!="PTH.drl"' "$base/../finegrid/plots.tsv" >prior
awk '$1=="rim" && $2!="PTH.drl"' plots.tsv | cmp - prior
head -1 "$base/equal.sha256" | shasum -a256 --quiet -c -
sh "$base/inspect.sh" equal
# Decode unchanged rectangular control outside the thermal land.
# Exact equality of all unrelated paste commands is checked by inspect.sh.
sed -e 's/\["R8", "trial", "moved", "j7"\]/["rim"]/' \
    -e 's/"moved" | "j7"/"rim"/' "$base/../stencil/inspect.rs" >contacts.rs
rustc --edition 2021 -Dwarnings -O contacts.rs -o contacts
./contacts >contacts.tsv
