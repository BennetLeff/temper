#!/bin/sh
# Run after stencil/audit.sh, before its disposable exports disappear.
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
src=$(cd "${1:?supply the verified stencil replay directory}" && pwd)
(cd "$here"; shasum -a 256 --quiet -c results.sha256)
(cd "$here/../stencil"; shasum -a 256 --quiet -c results.sha256)
cmp "$src/plots.tsv" "$here/../stencil/plots.tsv"
cmp "$src/contacts.tsv" "$here/../stencil/contacts.tsv"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cd "$tmp"
mkdir home cache config docs temp
for board in R8 trial moved j7; do
    cp "$src/$board.art" "$src/$board.nm" .
    mkdir "$board"
    cp "$src/$board/controller.kicad_pcb" "$src/$board/controller.kicad_pro" "$board/"
done
shasum -a 256 --quiet -c "$here/inputs.sha256"
(
    export HOME="$PWD/home" TMPDIR="$PWD/temp" KICAD_CONFIG_HOME="$PWD/config" KICAD_DOCUMENTS_HOME="$PWD/docs" KICAD_CACHE_HOME="$PWD/cache"
    test "$(kicad-cli version)" = 10.0.4
    for board in R8 trial moved j7; do
        kicad-cli pcb export ipcd356 -o "$board.ipc" "$board/controller.kicad_pcb"
    done
)
rustc --edition 2021 -O -Dwarnings "$here/screen.rs" -o screen
rustc --edition 2021 --test -Dwarnings "$here/screen.rs" -o tests
./tests
./screen
for out in radial shifts crosscheck first approaches inspection; do
    cmp "$out.tsv" "$here/$out.tsv"
done
sh "$here/negative.sh"
echo 'Replayed registration sweeps and connector masks. Fill selection unchanged. Process qualification remains open.'
