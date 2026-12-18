#!/bin/sh
# Reconstruct both registration studies from their own drill, via and IPC data.
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
both=$(cd "${1:?combined replay directory}" && pwd)
orig="$here/../assembly"
(cd "$orig";shasum -a256 --quiet -c results.sha256)
(cd "$here";shasum -a256 --quiet -c results.sha256)
cmp "$both/plots.tsv" "$here/../combined/plots.tsv"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cd "$tmp"
mkdir home cache config docs temp
cp "$both/mask/j7.art" combined.art
cp "$both/mask/j7.nm" combined.nm
cp "$both/balanced/controller.kicad_pcb" "$both/balanced/controller.kicad_pro" .
shasum -a256 --quiet -c "$here/inputs.sha256"
(
    export HOME="$PWD/home" TMPDIR="$PWD/temp" KICAD_CONFIG_HOME="$PWD/config" KICAD_DOCUMENTS_HOME="$PWD/docs" KICAD_CACHE_HOME="$PWD/cache"
    test "$(kicad-cli version)" = 10.0.4
    kicad-cli pcb export ipcd356 -o combined.ipc controller.kicad_pcb
)
sed -e 's/\["R8", "trial", "moved", "j7"\]/["combined"]/' -e 's/"j7"/"combined"/g' "$orig/screen.rs" >screen.rs
rustc --edition 2021 -O -Dwarnings screen.rs -o screen
./screen
for out in radial shifts crosscheck first approaches inspection; do
    awk -F '\t' 'NR==1 || $1=="j7"' "$orig/$out.tsv" | sed 's/^j7/combined/' >control
    if diff control "$out.tsv" >"$out.diff"; then :;else test "$?" = 1;fi
    if test "$out" = crosscheck; then test ! -s "$out.diff"; else cmp "$out.diff" "$here/$out.diff"; fi
done
for out in crosscheck radial inspection; do cmp "$out.tsv" "$here/$out.tsv"; done
echo 'Reproduced all six comparisons against the earlier J7 trial.'
