#!/usr/bin/env bash
# Archive audit or full offline Atopile and copper rebuild. Never write to the checkout.
set -euo pipefail
export LC_ALL=C
unset PYTHONOPTIMIZE
h=$(cd "$(dirname "$0")" && pwd -P)
b=$h/../bayfit
r=$h/../recovery
k=/Applications/KiCad/KiCad.app/Contents
export K=${KICAD_PYTHON:-$k/Frameworks/Python.framework/Versions/Current/bin/python3}
export L=$k/SharedSupport/footprints
test "$(kicad-cli version)" = 10.0.4
case "${1:-}" in
    --archive) mode=archive; shift;;
    --rebuild) mode=rebuild; shift;;
    *) echo "Use --archive or --rebuild TEMPER_ROOT [new output directory]" >&2;exit 2;;
esac
root=
if test "$mode" = rebuild; then
    root=$(cd "${1:?original Temper root}" && pwd -P); shift
fi
if test $# = 1; then
    mkdir "$1"; cd "$1"
else
    test $# = 0
    tmp=$(mktemp -d)
    trap 'rm -rf "$tmp"' EXIT
    cd "$tmp"
fi
guard(){
    if test -n "$root";then
        (cd "$root";make hardware-baseline-check
         sh scripts/check_hardware_baseline.sh --board hardware/native21-stage15b/section.kicad_pcb)
    fi
    (cd "$h/.."; shasum -a256 --quiet -c "$h/parents.sha256")
    for dir in "$h" "$b";do (cd "$dir";shasum -a256 --quiet -c archive.sha256);done
}
guard
mkdir -p settings/10.0
cp "${KICAD_CONFIG_HOME:-$HOME/Library/Preferences/kicad}"/10.0/{fp-lib-table,sym-lib-table} settings/10.0/
echo MaximumThreads=3 > settings/10.0/kicad_advanced
export KICAD_CONFIG_HOME="$PWD/settings"
unzip -q "$b/Temper-PWM-Placement-Study.zip"
p=$PWD/Temper-PWM-Placement-Study
(cd "$p";shasum -a256 --quiet -c manifest.sha256; shasum -a256 --quiet -c "$b/trial.sha256")
mkdir shipped recomp
unzip -q "$h/Temper-Bench1-Study.zip" -d shipped
s=$PWD/shipped/Temper-Bench1-Study
(cd "$s";shasum -a256 --quiet -c manifest.sha256;shasum -a256 --quiet -c "$h/copper.sha256")
mkdir recomp/source
cp -R "$p/elec" recomp/source/
(cd recomp/source; patch -s -p1 -F0 -i "$h/source.patch")
diff -r "$s/elec" recomp/source/elec
bash "$h/tools.sh"
cmp code/bench1/place.tsv "$s/place.tsv"
for f in START.md harness.tsv ports.tsv source.patch; do cmp "$h/$f" "$s/$f";done
if test "$mode" = rebuild;then
    (cd recomp; bash "$h/compile.sh" "$root")
    cmp recomp/source/new.tsv "$s/new.tsv"
    bash "$h/base.sh" >base.log 2>&1 || { tail -10 base.log >&2;exit 1; }
    bash "$h/route.sh" board
    (cd board; bash "$h/finish.sh";cmp trim.log "$h/trim.txt")
    diff -r board/candidate-libs "$s/candidate-libs"
    for f in fp-lib-table sym-lib-table native21.kicad_sym;do cmp "board/$f" "$s/$f";done
else
    cp -R "$s" board
    touch board/.review board/.scratch
    cp "$h/../unified/prepare.py" board/
    cp "$p/place.tsv" board/place.tsv

    (cd board; cp "$p/section.kicad_dru" saved-rules)
    # Reconstruct the parent domain tags using the original rule generator.
    for pair in 'recovery Temper-PS2-Fit-Study' 'shutdown Temper-Shutdown-Study';do
        dir="$h/../${pair% *}"
        (cd "$dir"; shasum -a256 --quiet -c archive.sha256)
        unzip -q "$dir/${pair#* }.zip"
        (cd "${pair#* }";shasum -a256 --quiet -c manifest.sha256)
    done
    cp Temper-Shutdown-Study/pins.tsv Temper-PS2-Fit-Study/section.kicad_dru board/
    (cd board; python3 -IB "$h/../unified/rules.py";cmp section.kicad_dru saved-rules; ../rules)
fi
io(){
    "$K" -IB "$@" 2>>io.log || { tail -8 io.log >&2;exit 1; }
}
mkdir input
cp -R "$p"/{section.kicad_pcb,section.kicad_dru,section.kicad_pro,place.tsv,fp-lib-table,candidate-libs} input/
(cd input;touch .scratch;cp "$h/../unified/prepare.py" .;io prepare.py export >placed;io "$r/copper.py" --all-copper >polys)
(cd board
 shasum -a256 --quiet -c "$h/copper.sha256"
 cp ../code/bench1/place.tsv bench-place.tsv
 io "$h/board.py" check
 io "$r/read.py" >dump
 io prepare.py export >placed
 io "$r/copper.py" --all-copper >polys
 io "$r/copper.py" >local-polys
 ../copper local-polys >local.tsv
 cmp local.tsv "$h/local.tsv"
 diff -u <(grep '^review' "$h/../unified/ps2-gaps.tsv") <(grep '^review' local.tsv)
 ../examine >lands.txt
 ../spacing >geometry.txt
 kicad-cli sch export netlist --format kicadxml -o native.xml section.kicad_sch >xml.log 2>&1
 python3 -IB "$h/../j4g/export.py" native.xml
 kicad-cli sch erc --severity-all --format json -o erc.json section.kicad_sch >erc.log 2>&1
 jq -e '[.sheets[].violations[]]|(all(.severity=="warning") and (group_by(.type)|map([.[0].type,length]))==[["footprint_link_issues",2],["ground_pin_not_ground",12],["isolated_pin_label",60]])' erc.json >/dev/null
 jq -e '[.sheets[].violations[] | select(.type=="footprint_link_issues") | .items[].description] | sort == ["Symbol K1 [Part_K1]","Symbol K2 [Part_K2]"]' erc.json >/dev/null
 { ../verify; ../layout; ../schedule; ../neck dump; } |tee verified.txt
 for f in added.tsv layout.svg verified.txt lands.txt geometry.txt;do cmp "$f" "$h/$f";done
 shasum -a256 --quiet -c "$h/copper.sha256")
for dir in input board;do (cd "$dir"; io "$h/sever.py"); done |cmp - "$h/sever.txt"
./delay |cmp - "$h/delay.txt"
./width input/polys board/polys |cmp - "$h/widths.txt"
./copper_view input/polys board/polys |cmp - "$h/copper.svg"
for name in paths return;do
    "./$name" input board |sed '1!s/^input/U831/; 1!s/^board/Bench1/' |cmp - "$h/$name.tsv"
done
(cd "$s"; shasum -a256 --quiet -c manifest.sha256)
guard
echo "Bench 1 $mode replay passed. ERC has 74 warnings. No native DRC in this command."
