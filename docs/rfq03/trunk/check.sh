#!/bin/sh
# Rebuild the copper and DC cases every time. --full adds a clean 3D rebuild.
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
trial=$(cd "$here/.." && pwd)
root=$(cd "${1:?original Temper root}" && pwd)
case "${2:-}" in ""|--full) ;; *) exit 2 ;; esac
ps="$root/worktrees/ps-unified/zapote/power-stage-120v"
pkg="$ps/validation-results/08-manufacturing-package/native-21"
order="$pkg/owner-items/order"
r8="$root/worktrees/ctrl-c51/zapote/controller/evidence/c53-order/standard-vias/board"
kpy=${TEMPER_PCBNEW_PYTHON:-/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3}
py=${OCP_PY:-"$root/output/temper-airflow-r1/.venv/bin/python"}
identity(){
    (cd "$here"; shasum -a 256 --quiet -c results.sha256)
    (cd "$root"; shasum -a 256 --quiet -c "$here/inputs.sha256")
}
identity
if test "${2:-}" = --full; then
    sh "$trial/harness/check.sh" "$root" --trunk
else
    sh "$trial/harness/check.sh" "$root"
fi
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cd "$tmp"
touch .scratch
mkdir config
export KICAD_CONFIG_HOME="$tmp/config"
for ext in pcb pro dru; do
    cp "$pkg/board-of-record-s57/section.kicad_$ext" .
    cp "$r8/controller.kicad_$ext" .
done
patch -s -p1 -F0 -i "$trial/routing/wider.patch"
patch -s -p1 -F0 -i "$order/pilot-r5/legend/reference-only.patch"
echo '4817438a8767e86a701c48b038752613d9c94e11099f55f5dbb2beb714d8608b  section.kicad_pcb' | shasum -a 256 --quiet -c -
for board in R8 U61; do
    "$kpy" -IB "$here/copper.py" "$board" > "$board.in" 2>"$board.log" || { tail "$board.log";exit 1; }
    grep 'filled zone layers regenerated' "$board.log"
done
cat R8.in U61.in >copper.in
for program in verify projection leads; do
    rustc --edition 2021 -Dwarnings -O "$here/$program.rs" -o "$program"
    if test "$program" != leads; then
        rustc --edition 2021 -Dwarnings -O --test "$here/$program.rs" -o tests
        ./tests
    fi
done
./verify
rustc --edition 2021 -Dwarnings -O "$here/plugs.rs" -o plugs
./plugs "$order/body-rfq03/bodies.tsv" > plugs.tsv
cmp plugs.tsv "$here/plugs.tsv"
for program in projection leads; do
    "./$program" > "$program.tsv"
    cmp "$program.tsv" "$here/$program.tsv"
done
"$py" -IB "$here/drawing.py" > route.svg
cmp route.svg "$here/route.svg"
identity
echo 'HOLD. Nominal layout and lead sensitivity study only.'
