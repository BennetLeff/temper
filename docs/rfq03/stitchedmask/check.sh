#!/bin/sh
# Both retained parent directories are read only.
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
a=$(cd "$1" && pwd)
b=$(cd "$2" && pwd)
(cd "$here";shasum -a256 --quiet -c results.sha256)
(cd "$here/../maskerror";shasum -a256 --quiet -c results.sha256)
(cd "$a";shasum -a256 --quiet -c "$here/../dualroute/outputs.sha256" "$here/../maskangle/native.sha256")
(cd "$b";shasum -a256 --quiet -c "$here/../clockstitch/outputs.sha256")
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cd "$tmp"
sh "$here/run.sh" "$a" "$b"
cmp plots.tsv "$here/plots.tsv"
cmp limits.tsv "$here/limits.tsv"
# Mutate private files downstream of the hash checks. The parents stay intact.
reject() {
    if ./study >output 2>diagnostic;then exit 1;fi
    grep -Fq "$1" diagnostic
}
sed -i.bak '/^ViaDrill[[:space:]]Plated[[:space:]]218200000[[:space:]]50700000/s/218200000/218201000/' after.art
reject 'wrong Excellon additions'
mv after.art.bak after.art
sed -i.bak '/^Mask[[:space:]]F[[:space:]]U4[[:space:]]216750000[[:space:]]50580000/s/50580000/50581000/' after.art
reject 'mask or component change'
mv after.art.bak after.art
sed -i.bak '/(at 61\.15 78\.8)$/,/(uuid /{s/(net "selv_gnd")/(net "wrong")/;}' after/controller.kicad_pcb
reject 'wrong stitch identity'
mv after/controller.kicad_pcb.bak after/controller.kicad_pcb
echo 'U403 verified 1335 plated via drills, 1129 mask openings and all three local-error tables.'
