#!/usr/bin/env bash
# Run from the J4-F tree. All KiCad edits are in fresh working copies.
set -euo pipefail
export LC_ALL=C
unset PYTHONOPTIMIZE RETURN_SECTIONS SHEET_MAP_DIR
s=$(cd "$(dirname "$0")" && pwd -P)
h=$s/../bench1
d=$s/..
root=$(cd "${TEMPER_ROOT:-$s/../../../../..}" && pwd -P)
case "${1:-}" in
    --refill|--archive) mode=$1;shift;;
    *) echo 'Specify --refill or --archive and optionally a new output directory' >&2;exit 2;;
esac
if test $# = 1;then
    mkdir "$1";cd "$1"
else
    test $# = 0
    tmp=$(mktemp -d)
    trap 'rm -rf "$tmp"' EXIT
    cd "$tmp"
fi
guard(){
    (cd "$root";make hardware-baseline-check
     sh scripts/check_hardware_baseline.sh --board hardware/native21-stage15b/section.kicad_pcb)
    (cd "$d";shasum -a256 --quiet -c "$s/parents.sha256")
    (cd "$s";shasum -a256 --quiet -c archive.sha256)
}
guard
K=${KICAD_PYTHON:-/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3}
io(){ "$K" -IB "$@" 2>>io.log || { tail -8 io.log >&2;exit 1; }; }
bash "$h/check.sh" --archive parent
export KICAD_CONFIG_HOME="$PWD/parent/settings"
old=$PWD/parent/board
src=$PWD/parent/shipped/Temper-Bench1-Study
unzip -q "$s/Temper-Bench1-Copper-Study.zip"
new=$PWD/Temper-Bench1-Copper-Study
(cd "$new";shasum -a256 --quiet -c manifest.sha256;shasum -a256 --quiet -c "$s/copper.sha256")
diff -r -x START.md -x manifest.sha256 -x section.kicad_pcb "$src" "$new"
cmp "$s/START.md" "$new/START.md"
ln -s parent/Temper-Shutdown-Study Temper-Shutdown-Study
cp -R "$old" trial
if test "$mode" = --refill;then
    (cd trial; io "$s/adjust.py" "$s/pours.tsv";io "$d/recovery/refill.py" >fill.log;grep -Fxq 'unconnected 0' fill.log)
    cmp trial/section.kicad_pcb "$new/section.kicad_pcb"
    mkdir package
    (cd package;bash "$s/package.sh" "$src" ../trial;shasum -a256 --quiet -c "$s/archive.sha256")
else
    cp "$new/section.kicad_pcb" trial/
fi
(cd "$old"; io "$s/drills.py" >drills)
(cd trial
 shasum -a256 --quiet -c "$s/copper.sha256"
 io "$h/board.py" check
 io "$s/drills.py" >drills
 io "$d/recovery/read.py" >dump
 io prepare.py export >placed
 io "$d/recovery/copper.py" --all-copper >polys
 io "$d/recovery/copper.py" >local-polys
 for item in drills placed;do
    diff -u "$old/$item" "$item" >"delta-$item" || test "$?" = 1
    grep -E '^[+-][a-zA-Z]' "delta-$item" |cmp - "$s/changes-$item.tsv"
 done
 io "$h/sever.py" |cmp - <(tail -2 "$h/sever.txt")
 ../parent/width polys |cmp - "$s/widths.txt"
 ../parent/spacing |cmp - "$s/geometry.txt"
 ../parent/examine |cmp - "$s/lands.txt"
 ../parent/copper local-polys >local.tsv
 cmp local.tsv "$s/local.tsv"
 diff -u <(grep '^review' "$old/local.tsv") <(grep '^review' local.tsv)
 { ../parent/verify; ../parent/layout; ../parent/schedule; ../parent/neck dump; } |cmp - "$h/verified.txt"
 shasum -a256 --quiet -c "$s/copper.sha256")
for tool in paths return;do
    "parent/$tool" parent/board trial >both.tsv
    diff -u <(awk 'NR>1&&$1=="parent/board"{$1="";print}' both.tsv) <(awk 'NR>1&&$1=="trial"{$1="";print}' both.tsv)
    grep -q '^trial' both.tsv
done
for tool in trials receiver access;do
    rustc --edition 2021 -Dwarnings -O "$s/$tool.rs" -o "$tool"
    ext=txt
    if test "$tool" = access;then ext=tsv;fi
    (cd trial; "../$tool" |cmp - "$s/$tool.$ext")
done
cmp trial/sequence.tsv "$s/sequence.tsv"
rustc -O --edition 2021 -Dwarnings "$s/span.rs" -o span
./span "$old/polys" trial/polys |cmp - "$s/span.txt"
bash "$s/build.sh"
for name in old new;do
    board=trial
    if test "$name" = old;then board=$old;fi
    mkdir "map-$name"
    RETURN_SECTIONS="$name-0.1.tsv" SHEET_MAP_DIR="map-$name" ./sheet "$board" 0.1 20 >"${name}100.tsv"
    RETURN_SECTIONS="$name-0.075.tsv" ./sheet "$board" 0.075 20 l_filt n_filt bridge_feed sw_a sw_b bus_p hv_ret >"${name}75.tsv"
    for step in 0.1 0.075;do cmp "$name-$step.tsv" "$s/$name-$step.tsv";done
    for size in 100 75;do cmp "${name}$size.tsv" "$s/${name}$size.tsv";done
done
rustc --edition 2021 -Dwarnings -O "$s/map.rs" -o map
./map map-old map-new >peaks.tsv
cmp peaks.tsv "$s/peaks.tsv"
cmp loss.svg "$s/loss.svg"
./sheet trial 0.1 15 |cmp - "$s/new15.tsv"
guard
echo "Copper and supervisor $mode replay passed. Native DRC is separate."
