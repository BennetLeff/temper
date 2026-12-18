#!/bin/sh
# Work only under a fresh temporary parent, keeping the original checks and all negative decks.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
prior="$here/../j16bias"
test -f .scratch
mkdir new
for d in edgeframe edgewire fieldcheck interface j16gap j16return j4split margin wireloss originals.sha256; do
    ln -s "$here/../$d" "$d"
done
cd new
cp "$prior/check.sh" "$prior/receiver.tsv" "$prior/drive.cir" "$prior/decay.cir" "$prior/bias.rs" .
patch -s -F0 -p1 -i "$here/filter.patch"
cp "$here/replay.tsv" results.tsv
cp "$here/replay.sha256" results.sha256
shasum -a256 --quiet -c results.sha256
