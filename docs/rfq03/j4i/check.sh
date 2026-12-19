#!/bin/sh
# Run against the pinned Mac checkout and a fresh F build, in a new directory.
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
base="$here/../j4fowner"
root=$(cd "${1:?Temper root required}" && pwd)
previous=$(cd "${2:?F build required}" && pwd)
owner="$root/worktrees/ps-integrate"
revision=d5b1e9995504f1ee7b6439a57f998d73125b3352
cache=${UV_CACHE_DIR:-$(uv cache dir)}
baseline() {
    (cd "$root"
        make hardware-baseline-check
        sh scripts/check_hardware_baseline.sh --board hardware/native21-stage15b/section.kicad_pcb
        shasum -a256 --quiet -c "$here/../originals.sha256"
        shasum -a256 --quiet -c "$here/../interface/inputs.sha256")
}
baseline
mkdir "${3:?new I build path required}"
w=$(cd "$3" && pwd)
mkdir "$w/source" "$w/tools"
sh "$here/sheet.sh" "$previous" "$w/sheet"
git -C "$owner" archive "$revision:zapote/power-stage-120v" -- elec/src ato.yaml tools/circuit_export.py \
    native-21/frozen/default.net native-21/frozen/resolved-components.json > "$w/owner.tar"
cd "$w/source"
tar xf ../owner.tar
shasum -a256 --quiet -c "$base/inputs.sha256"
for f in elec/src/*.ato; do
    cmp "$f" "$root/hardware/native21-stage15b/source/$f"
done
g="$here/../j4g"
for stage in "$base" "$g" "$here/../j4h" "$here"; do
    patch -s -F0 -p1 -i "$stage/source.patch"
    shasum -a256 --quiet -c "$stage/patched.sha256"
done
cp -R "$cache" "$w/cache"
export UV_CACHE_DIR="$w/cache" UV_TOOL_DIR="$w/tools" UV_PYTHON=3.12
sh "$base/compile.sh" "$w"
shasum -a256 --quiet -c "$here/patched.sha256"
sh "$here/attributes.sh"
python3 -IB "$g/export.py" "$w/sheet/i.xml"
rustc -Dwarnings --edition 2021 --cfg j4h --cfg j4i "$g/verify.rs" -o verify
./verify
sh "$here/negative.sh"
rustc -Dwarnings --edition 2021 -O --cfg j4h --cfg j4i "$g/guard.rs" -o guard
./guard --xml >guard.txt
cmp "$here/guard.txt" guard.txt
# Prove the schematic evaluator itself detects loss of the CLEAN veto.
cp xml-pins.tsv pins.orig
awk -F '	' 'BEGIN {OFS=FS} $1=="U96.3" || $1=="U97.3" {$2="j4_por"} {print}' pins.orig >xml-pins.tsv
if ./guard --xml >failure 2>&1; then echo "Missed CLEAN bypass" >&2; exit 1; fi
grep -q 'XML mismatch' failure
mv pins.orig xml-pins.tsv
echo 'XML evaluator rejected a two-branch CLEAN bypass.'
sh "$here/simulate.sh"
bash "$here/firmware/replay.sh" "$root/worktrees/fw-unified/firmware" "$w/source" >host-linked.txt
sed '$d' host-linked.txt >host.txt
tail -1 host-linked.txt >linked.txt
cmp "$here/firmware/linked.txt" linked.txt
cat linked.txt
cmp "$here/firmware/results.txt" host.txt
baseline
echo 'I source, schematic, logic and host checks complete. No I board or release.'
