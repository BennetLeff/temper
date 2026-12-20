#!/usr/bin/env bash
# Offline harness study. No PCB or manufacturing outputs.
set -euo pipefail
export LC_ALL=C
unset PYTHONOPTIMIZE
ulimit -c 0
here=$(cd "$(dirname "$0")" && pwd -P)
prev=$here/../field
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
tmp=$(cd "$tmp" && pwd -P)
test "$(kicad-cli version)" = 10.0.4
mkdir "$tmp"/{settings,source,tools,sheet}
export KICAD_CONFIG_HOME="$tmp/settings"
(cd "$prev"; shasum -a256 --quiet -c archive.sha256)
unzip -q "$prev/Temper-Field-Study.zip" -d "$tmp"
old=$tmp/Temper-Field-Study
(cd "$old"; shasum -a256 --quiet -c manifest.sha256)
copy_sheet(){
    for f in section.kicad_sch section.kicad_pro native21.kicad_sym sym-lib-table fp-lib-table candidate-libs;do
        cp -R "$1/$f" "$2/"
    done
}
guard(){
    (cd "$root"; make hardware-baseline-check
        sh scripts/check_hardware_baseline.sh --board hardware/native21-stage15b/section.kicad_pcb
        shasum -a256 --quiet -c "$here/../originals.sha256"
        shasum -a256 --quiet -c "$here/../interface/inputs.sha256")
}
case "${1:?supply --archive or original Temper root}" in
--archive)
    test $# = 1
    echo 'Frozen compiler output. Live KiCad export and ERC.'
    (cd "$here"; shasum -a256 --quiet -c archive.sha256)
    unzip -q "$here/Temper-Shutdown-Study.zip" -d "$tmp"
    archive=$tmp/Temper-Shutdown-Study
    (cd "$archive"; shasum -a256 --quiet -c manifest.sha256)
    copy_sheet "$archive" "$tmp/sheet"
    ;;
*)
    root=$(cd "$1" && pwd -P)
    if [[ $# == 2 ]];then mkdir "$2"; dest=$(cd "$2" && pwd -P);else test $# = 1;fi
    guard
    mkdir "$tmp/input"
    (cd "$tmp/input"; bash "$here/extract.sh" "$root"; for f in pans.tsv edges.tsv inputs.sha256; do cmp "$here/$f" "$f";done)
    (cd "$root/hardware/native21-stage15b/source";grep "  elec/src/" "$here/../j4fowner/inputs.sha256" |shasum -a256 --quiet -c -)
    python=${KICAD_PYTHON:-/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3}
    "$python" -B "$here/../series/extract.py" "$root/hardware/native21-stage15b/section.kicad_pcb" >"$tmp/boxes.tsv" 2>"$tmp/boxes.log" || { cat "$tmp/boxes.log";exit 1; }
    cmp "$tmp/boxes.tsv" "$here/../series/boxes.tsv"
    cache=${UV_CACHE_DIR:-$(uv cache dir)}
    if [[ $(uname) == Darwin ]];then cp -cR "$cache" "$tmp/cache"; else cp -R "$cache" "$tmp/cache"; fi
    export UV_CACHE_DIR="$tmp/cache" UV_TOOL_DIR="$tmp/tools" UV_PYTHON=3.12
    copy_sheet "$old" "$tmp/sheet"
    (cd "$tmp/sheet"; touch .shutdown-scratch; python3 -IB "$here/schematic.py")
    ;;
esac
cd "$tmp/source"
cp -R "$old/elec" .
shasum -a256 --quiet -c "$prev/source.sha256"
patch -s -p1 -F0 -i "$here/source.patch"
shasum -a256 --quiet -c "$here/source.sha256"
if [[ -n ${archive:-} ]];then
    diff -r elec "$archive/elec"
    cp -R "$archive/build" "$archive/new.tsv" .
else
    rev=d5b1e9995504f1ee7b6439a57f998d73125b3352
    git -C "$root/worktrees/ps-integrate" archive "$rev:zapote/power-stage-120v" -- ato.yaml tools/circuit_export.py \
        native-21/frozen/default.net native-21/frozen/resolved-components.json | tar xf -
    grep -v '  elec/src/' "$here/../j4fowner/inputs.sha256" | shasum -a256 --quiet -c -
    sh "$here/../j4fowner/compile.sh" "$tmp"
    shasum -a256 --quiet -c "$here/source.sha256"
    jq -e '.atopile_version=="0.2.69" and (.components|length)==483' resolved.json >/dev/null
    jq -r '.components|map(.attributes)|sort_by(.designator)[]|
        [.designator,.mpn,.footprint,.value // "-"]|@tsv' resolved.json >new.tsv
fi
(
    cd ../sheet
    (cd candidate-libs; shasum -a256 --quiet -c "$prev/footprints.sha256")
    kicad-cli sch export netlist --format kicadxml -o native.xml section.kicad_sch >export.log 2>&1 || { cat export.log; exit 1; }
    kicad-cli sch erc --severity-all --format json -o erc.json section.kicad_sch >erc.log 2>&1 || { cat erc.log; exit 1; }
    jq -e '[.sheets[].violations[]]|(length==74 and all(.severity=="warning"))' erc.json >/dev/null
    jq -S 'del(.date)|.sheets |= map(.violations |= sort_by(.type,.items))' erc.json >erc.sorted
    shasum -a256 --quiet -c "$prev/erc.sha256"
    echo 'KiCad 10.0.4 matched 60 isolated labels, 12 ground warnings, 2 off-board footprint warnings and no errors.'
)
python3 -IB "$here/../j4g/export.py" ../sheet/native.xml
cp "$here/parts.tsv" .
rustc -Dwarnings --edition 2021 -O "$here/verify.rs" -o verify
./verify |tee results.txt
diff -u "$here/results.txt" results.txt
cp xml-pins.tsv good.tsv
count=0
while read -r pin;do
    awk -F '\t' -v p="$pin" 'BEGIN{OFS=FS} $1==p{$2="wrong"}{print}' good.tsv >xml-pins.tsv
    if ./verify >bad.log 2>&1;then exit 1;fi
    grep -Fq "KiCad pin $pin" bad.log
    count=$((count+1))
done < <(awk 'NR==FNR {refs[$1]=1; next} {split($1,a,"."); if (a[1] in refs) print $1}' "$here/parts.tsv" good.tsv
          printf '%s\n' U58.3 U73.3 U74.3 U57.2 U54.6 U61.6 U75.6 U76.6 U75.1 U76.1 U22.4 U23.4 J4.14 R47.1 R47.2 R39.1 R39.2 T1.3 T1.4 K1.2 K2.2 BR1.2 J3.1 U79.4 U80.4 R62.2 R128.2 U41.4 U42.4 J4.1)
test "$count" = 40
mv good.tsv xml-pins.tsv
echo "Rejected $count changed KiCad pins."
for name in bias ring delay space;do
    rustc -Dwarnings --edition 2021 -O "$here/$name.rs" -o "$name"
    "./$name" |tee "$name.txt"
    diff -u "$here/$name.txt" "$name.txt"
    if [[ "$name" = bias ]]; then cmp loads.tsv "$here/loads.tsv";fi
    if [[ "$name" = ring ]]; then cmp waveforms.tsv "$here/waveforms.tsv";fi
done
if [[ -n ${archive:-} ]];then
    cmp pins.tsv "$archive/pins.tsv"
    for f in source.patch source.sha256 results.txt parts.tsv bias.txt ring.txt delay.txt space.txt START.md bridge.cir loads.tsv waveforms.tsv edges.tsv pans.tsv inputs.sha256; do cmp "$here/$f" "$archive/$f";done
else
    guard
fi
if [[ -n ${dest:-} ]];then
    copy_sheet ../sheet "$dest"
    cp -R elec new.tsv pins.tsv ../sheet/erc.json "$dest/"
    mkdir "$dest/build"
    sed -E 's@\(sheetpath \(names "[^"]*/elec/src/@(sheetpath (names "elec/src/@' build/default.net >"$dest/build/default.net"
    if grep -Eq '/(private|Users|tmp|home)/' "$dest/build/default.net";then exit 1;fi
    for f in source.patch source.sha256 results.txt parts.tsv bias.txt ring.txt delay.txt space.txt START.md bridge.cir loads.tsv waveforms.tsv edges.tsv pans.tsv inputs.sha256;do cp "$here/$f" "$dest/";done
    (cd "$dest"; find . -type f ! -name manifest.sha256 | sort | while IFS= read -r f; do shasum -a256 "$f";done >manifest.sha256)
fi
