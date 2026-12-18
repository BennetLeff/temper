#!/bin/sh
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "${1:?original Temper root}" && pwd)
candidate=${2:?absolute combined board file}
case "$candidate" in /*) ;;*) exit 2;;esac
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT
export here candidate scratch
identity(){
    printf '%s  %s\n' 65e59d6a47a3585796a1d51fa295788ca694fba6ca4e819a52cc143448cc1621 "$candidate" | shasum -a256 --quiet -c -
    models=${KICAD10_3DMODEL_DIR:-/Applications/KiCad/KiCad.app/Contents/SharedSupport/3dmodels}
    printf '%s  %s\n' ee7ec2a0c1138af960f93f73afae97ada5c28c61d6fbee99e7017c197f5e4996 "$models/Connector_JST.3dshapes/JST_GH_BM02B-GHS-TBT_1x02-1MP_P1.25mm_Vertical.step" | shasum -a256 --quiet -c -
    (cd "$root";shasum -a256 --quiet -c "$here/../originals.sha256")
    (cd "$here";shasum -a256 --quiet -c results.sha256)
}
identity
cd "$scratch"
rustc --edition 2021 -Dwarnings "$here/cases.rs" -o cases
./cases "$candidate" >cases.tsv
sh "$here/scene.sh" "$root"
sh "$here/measure.sh" "$root"
awk -F "\t" 'NR==1 {next} $1=="outboard" && ($3=="assembly" || $3=="shell") {if ($4>=0 || $5!="enclosure_P4_U_wrapper") exit 1; n++; next} $4 < 1 || ($3=="power" && $4 < 8) {exit 1} END {if (n!=4 || NR!=71) exit 1}' clearance.tsv
cmp clearance.tsv "$here/clearance.tsv"
cat clearance.tsv
identity
echo 'U513 verified the J16 mounting pattern, withdrawal and two wire exits on both historical poses. Hold remains.'
