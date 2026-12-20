#!/usr/bin/env bash
# Full build from the pinned owner, or standalone KiCad replay of frozen Atopile output.
set -euo pipefail
export LC_ALL=C
unset PYTHONOPTIMIZE
ulimit -c 0
here=$(cd "$(dirname "$0")" && pwd -P)
base=$here/../j4fowner
pivot=$here/../pivot
origin_dir=$PWD
cd "$here"
test "$(kicad-cli version)" = 10.0.4
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
work=$(cd "$work" && pwd -P)
mkdir "$work"/{tools,settings,source,sheet}
export KICAD_CONFIG_HOME="$work/settings"
echo "2a7decb4ac7a32b510e0ddf992ae00e35ccc7e7cc08e68c185e14768852e5403  $pivot/Temper-Discrete-Study.zip" | shasum -a256 --quiet -c -
unzip -q "$pivot/Temper-Discrete-Study.zip" -d "$work"
prior="$work/Temper-Discrete-Study"
(cd "$prior"; shasum -a256 --quiet -c manifest.sha256)
guard(){
    (cd "$root"
        make hardware-baseline-check
        sh scripts/check_hardware_baseline.sh --board hardware/native21-stage15b/section.kicad_pcb
        shasum -a256 --quiet -c "$here/../originals.sha256"
        shasum -a256 --quiet -c "$here/../interface/inputs.sha256")
}
sheets=(section.kicad_sch section.kicad_pro native21.kicad_sym sym-lib-table fp-lib-table candidate-libs)
copy_sheet(){
    for f in "${sheets[@]}";do cp -R "$1/$f" "$2/";done
}
case "${1:?supply original Temper root or --archive}" in
--archive)
    test $# = 1
    echo 'Using frozen Atopile outputs. Running live KiCad.'
    shasum -a256 --quiet -c archive.sha256
    unzip -q Temper-Observer-Study.zip -d "$work"
    archive="$work/Temper-Observer-Study"
    (cd "$archive"; shasum -a256 --quiet -c manifest.sha256)
    copy_sheet "$archive" "$work/sheet"
    cd "$work/source"
    cp -R "$prior/elec" .
    patch -s -p1 -F0 -i "$here/source.patch"
    diff -r elec "$archive/elec"
    cp -R "$archive/build" "$archive/new.tsv" .
    ;;
*)
    root=$(cd "$origin_dir" && cd "$1" && pwd -P)
    if [[ $# == 2 ]]; then
        dest=$(cd "$origin_dir" && mkdir "$2" && cd "$2" && pwd -P)
    else
        test $# = 1
    fi
    guard
    revision=d5b1e9995504f1ee7b6439a57f998d73125b3352
    cache=${UV_CACHE_DIR:-$(uv cache dir)}
    cache=$(cd "$origin_dir" && cd "$cache" && pwd -P)
    git -C "$root/worktrees/ps-integrate" archive "$revision:zapote/power-stage-120v" -- elec/src ato.yaml tools/circuit_export.py \
        native-21/frozen/default.net native-21/frozen/resolved-components.json >"$work/input.tar"
    cd "$work/source"
    tar xf ../input.tar
    shasum -a256 --quiet -c "$base/inputs.sha256"
    for src in elec/src/*.ato;do cmp "$src" "$root/hardware/native21-stage15b/source/$src";done
    patch -s -p1 -F0 -i "$pivot/source.patch"
    diff -r elec "$prior/elec"
    patch -s -p1 -F0 -i "$here/source.patch"
    shasum -a256 --quiet -c "$here/source.sha256"
    if [[ $(uname) == Darwin ]]; then cp -cR "$cache" "$work/cache"; else cp -R "$cache" "$work/cache"; fi
    export UV_CACHE_DIR="$work/cache" UV_TOOL_DIR="$work/tools" UV_PYTHON=3.12
    sh "$base/compile.sh" "$work"
    jq -e --slurpfile old native-21/frozen/resolved-components.json '
        def parts: .components|map({key:.attributes.designator,value:.attributes})|from_entries;
        .atopile_version=="0.2.69" and (.components|length)==423 and (parts|length)==423
        and (parts as $new|$old[0]|parts|to_entries|all(.value==$new[.key]))' resolved.json >/dev/null
    jq -r '.components|map(.attributes)|sort_by(.designator)[]|
        [.designator,.mpn,.footprint,.value // "-"]|@tsv' resolved.json >new.tsv
    copy_sheet "$prior" "$work/sheet"
    (cd ../sheet; touch .channel-scratch
        python3 -IB "$here/schematic.py"
        bash "$here/footprints.sh")
    ;;
esac
shasum -a256 --quiet -c "$here/source.sha256"
(
    cd ../sheet
    if [[ -n ${archive:-} ]]; then
        (cd candidate-libs && shasum -a256 --quiet -c "$here/footprints.sha256")
        cmp "$here/DWE0016A_Isolation_ReviewOnly.kicad_mod" candidate-libs/temper.pretty/DWE0016A_Isolation_ReviewOnly.kicad_mod
    fi
    bash "$here/render.sh"
    rustc --edition 2021 -Dwarnings "$here/pads.rs" -o pads
    ./pads
    kicad-cli sch export netlist --format kicadxml -o native.xml section.kicad_sch >export.log 2>&1 || { cat export.log; exit 1; }
    kicad-cli sch erc --severity-all --format json -o erc.json section.kicad_sch >erc.log 2>&1 || { cat erc.log; exit 1; }
    jq -e '[.sheets[].violations[]]|(length==72 and all(.severity=="warning"))' erc.json >/dev/null
    jq -S 'del(.date)|.sheets |= map(.violations |= sort_by(.type,.items))' erc.json >erc.sorted
    shasum -a256 --quiet -c "$here/erc.sha256"
    echo 'KiCad 10.0.4 matched 60 isolated labels and 12 ground warnings. Zero ERC errors.'
)
python3 -IB "$here/../j4g/export.py" ../sheet/native.xml
rustc -Dwarnings --edition 2021 -O "$here/verify.rs" -o verify
./verify |tee results.txt
diff -u "$here/results.txt" results.txt
cp xml-pins.tsv good.tsv
for pin in F2.1 U70.2 U70.3 U71.{1..16} U72.{1..5} R159.1 R163.2 R169.2 BR1.2 J3.1 J4.1 U55.6 U58.6;do
    awk -F '\t' -v p="$pin" 'BEGIN{OFS=FS} $1==p{$2="wrong"}{print}' good.tsv >xml-pins.tsv
    if ./verify >bad.log 2>&1;then exit 1;fi
    grep -Fq "KiCad pin $pin" bad.log
done
mv good.tsv xml-pins.tsv
echo 'Rejected 32 changed KiCad pins.'
bash "$here/policy/check.sh"
bash "$here/timing/check.sh"
bash "$here/sense/check.sh"
if [[ -n ${archive:-} ]]; then
    cmp pins.tsv "$archive/pins.tsv"
    for f in parts.tsv source.patch source.sha256 results.txt policy/results.txt timing/results.txt sense/results.txt;do
        cmp "$here/$f" "$archive/$f"
    done
else
    guard
fi
if [[ -n ${dest:-} ]]; then
    copy_sheet ../sheet "$dest"
    cp -R elec new.tsv pins.tsv ../sheet/erc.json "$dest/"
    mkdir "$dest"/{build,policy,timing,sense}
    # Remove only private, path-dependent sheet prefixes from the frozen export.
    sed -E 's@\(sheetpath \(names "[^"]*/elec/src/@(sheetpath (names "elec/src/@' build/default.net >"$dest/build/default.net"
    if grep -Eq '/(private|Users|tmp|home)/' "$dest/build/default.net"; then exit 1; fi
    for f in parts.tsv source.patch source.sha256 results.txt policy/results.txt timing/results.txt sense/results.txt START.md;do
        cp "$here/$f" "$dest/$f"
    done
    (cd "$dest"; find . -type f ! -name manifest.sha256 | sort | while IFS= read -r f; do shasum -a256 "$f";done >manifest.sha256)
fi
