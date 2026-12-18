#!/bin/sh
# Extra compiler and geometry checks beyond the host/image collector.
set -eu
export LC_ALL=C UV_OFFLINE=1 UV_NO_CONFIG=1 UV_PYTHON_DOWNLOADS=never
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "${1:?original Temper root}" && pwd)
board=$(cd "${2:?verified U546 directory}" && pwd)
case $# in
    2) ;;
    3) case "$3" in /*) test ! -e "$3" && test ! -L "$3" || exit 2;; *) exit 2;; esac;;
    *) exit 2;;
esac
: "${UV_CACHE_DIR:?dedicated Atopile cache}" "${UV_PYTHON:?Python 3.12 executable}"
identity(){
    (cd "$here";shasum -a256 --quiet -c results.sha256)
    (cd "$root";make hardware-baseline-check
     sh scripts/check_hardware_baseline.sh --board hardware/native21-stage15b/section.kicad_pcb
     shasum -a256 --quiet -c "$here/../originals.sha256")
    (cd "$board";shasum -a256 --quiet -c "$here/../biasroute/trial.sha256")
}
identity
temp=$(mktemp -d)
trap 'rm -rf "$temp"' EXIT
sh "$here/../sourceboard/check.sh" "$root" "$board" "$temp/compiled"
sh "$here/../j3posts/check.sh" "$root" "$temp/compiled"
sh "$here/../tailmove/check.sh" "$root" "$temp/compiled" "$temp/shifted"
sh "$here/../j3posts/check.sh" "$root" "$temp/shifted" shifted
python3 -IB "$here/verify.py" "$temp/compiled" "$temp/shifted"
identity
if test "$#" = 3;then
    mkdir "$3"
    cp "$here/REVIEW.md" "$3/"
    cp -R "$temp/compiled" "$temp/shifted" "$3/"
    python3 -IB "$here/verify.py" "$3/compiled" "$3/shifted"
    cmp "$here/REVIEW.md" "$3/REVIEW.md"
fi
echo 'U605 reproduced the two isolated KiCad projects. Keep J4 disconnected and manufacturing held.'
