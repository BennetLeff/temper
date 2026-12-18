#!/bin/sh
# Compare the changed layout to its direct parent. Rebuild the 16 rear openings.
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
src=$(cd "${1:?rear trial scratch}" && pwd)
parent=$(cd "${2:?combined scratch}" && pwd)
test -f "$src/.scratch" && test -f "$parent/.scratch" || exit 1
(cd "$here";shasum -a256 --quiet -c results.sha256)
cmp "$parent/plots.tsv" "$here/../combined/plots.tsv"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cd "$tmp"
mkdir post
touch .scratch
cp "$src/post/trial.nm" "$src/post/trial.native" post/
cp -R "$src/preparation" "$src/balanced" .
# Use the U140 exporter up to its original set comparison, then compare the
# new sets to U161. Its single-layout template calls the scratch variant j7.
# shellcheck disable=SC2016
sed -e 's@^here=.*@here="$review/rtd"@' -e '/^# The only changed/,$d' "$here/../rtd/stencil.sh" >plot.sh
review="$here/.." sh plot.sh
cd mask
sed 's/^j7/rear/' plots.tsv >rear.tsv
cmp rear.tsv "$here/plots.tsv"
awk 'NR==1 || $4=="F"' "$parent/mask/contacts.tsv" >expected
cmp expected contacts.tsv
cat summary.txt
cp j7.nm rear.nm
cp j7.art rear.art
shasum -a256 --quiet -c "$here/inputs.sha256"
KICAD_CONFIG_HOME="$tmp/preparation" kicad-cli pcb export ipcd356 -o rear.ipc j7/controller.kicad_pcb
sed -e 's/\["R8", "trial", "moved", "j7"\]/["rear"]/' -e 's/"j7"/"rear"/g' "$here/../assembly/screen.rs" >screen.rs
rustc --edition 2021 -O -Dwarnings screen.rs -o screen
./screen
for f in radial inspection first shifts crosscheck; do
    cmp "$f.tsv" "$here/$f.tsv"
done
awk -F '\t' '$2=="B" {n++; if ($5!=0) exit 1} END{if(n!=20)exit 1}' radial.tsv
echo 'Reproduced empty rear contact set, unchanged front contacts and fresh IPC matches.'
sh "$here/../webs/check.sh" "${3:?original root}" "${4:?stencil replay}" "$parent" "$tmp"
