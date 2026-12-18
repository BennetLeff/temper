#!/bin/sh
# Rebuild the plots, compare to U161 front contacts and U168 registration sweeps.
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
src=$(cd "${1:?angular trial scratch}" && pwd)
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
sed 's/^j7/angular/' plots.tsv >angular.tsv
cmp angular.tsv "$here/plots.tsv"
awk 'NR==1 || $4=="F"' "$parent/mask/contacts.tsv" >expected
cmp expected contacts.tsv
sed "s/^j7/angular/" summary.txt
cp j7.nm angular.nm
cp j7.art angular.art
shasum -a256 --quiet -c "$here/inputs.sha256"
KICAD_CONFIG_HOME="$tmp/preparation" kicad-cli pcb export ipcd356 -o angular.ipc j7/controller.kicad_pcb
sed -e 's/\["R8", "trial", "moved", "j7"\]/["angular"]/' -e 's/"j7"/"angular"/g' "$here/../assembly/screen.rs" | awk '{print} /let delta = ipc_check/{print "        twist(&holes, &openings);"}' >screen.rs
cat "$here/twist.rs" >>screen.rs
rustc --edition 2021 -O -Dwarnings --test screen.rs -o tests
./tests
rustc --edition 2021 -O -Dwarnings screen.rs -o screen
./screen
for f in inspection first twist;do
    cmp "$f.tsv" "$here/$f.tsv"
done
for f in radial shifts crosscheck;do
    sed 's/^rear/angular/' "$here/../rear/$f.tsv" | cmp - "$f.tsv"
done
awk -F '\t' '$2=="B" {n++; if ($5!=0) exit 1} END{if(n!=20)exit 1}' radial.tsv
awk -F '\t' '$2==75 && $3>0 {pass++} $2==76 && $4<0 && $6=="C42.2" {fail++}
    END{if(pass!=2 || fail!=2) exit 1}' twist.tsv
awk -F "\t" '$1=="FrontOtherNet" && $2==245 && $3>0 {pass++}
    $1=="RearOtherNet" && $2==381 && $3>0 {pass++}
    $2==246 && $4<0 && $6=="C39.2" {fail++}
    $2==382 && $4<0 && $6=="D3.1" {fail++}
    END{if(pass!=2 || fail!=2) exit 1}' twist.tsv
echo 'Angular artwork passed through 75 millidegrees and reproduced both C42.2 contacts at 76.'
sh "$here/panel.sh" "${3:?original root}" "${4:?stencil replay}" "$parent" "$tmp"
