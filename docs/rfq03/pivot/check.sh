#!/usr/bin/env bash
# Work only in new directories. The optional second argument retains a schematic
# and evidence, never a layout or production outputs.
set -euo pipefail
export LC_ALL=C
unset PYTHONOPTIMIZE
ulimit -c 0
here=$(cd "$(dirname "$0")" && pwd -P)
base=$here/../j4fowner
root=$(cd "${1:?supply the original Temper root}" && pwd -P)
owner="$root/worktrees/ps-integrate"
revision=d5b1e9995504f1ee7b6439a57f998d73125b3352
unit=zapote/power-stage-120v
guard() {
    (cd "$root"
        make hardware-baseline-check
        sh scripts/check_hardware_baseline.sh --board hardware/native21-stage15b/section.kicad_pcb
        shasum -a256 --quiet -c "$here/../originals.sha256"
        shasum -a256 --quiet -c "$here/../interface/inputs.sha256")
}
guard
test "$(kicad-cli version)" = 10.0.4
if [[ $# == 2 ]]; then
    mkdir "$2"
    dest=$(cd "$2" && pwd -P)
else
    test $# = 1
fi
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
work=$(cd "$work" && pwd -P)
mkdir "$work"/{source,tools,sheet,settings}
export KICAD_CONFIG_HOME="$work/settings"
cache=${UV_CACHE_DIR:-$(uv cache dir)}
git -C "$owner" archive "$revision:$unit" -- elec/src ato.yaml tools/circuit_export.py \
    native-21/frozen/default.net native-21/frozen/resolved-components.json >"$work/input.tar"
cd "$work/source"
tar xf ../input.tar
shasum -a256 --quiet -c "$base/inputs.sha256"
for src in elec/src/*.ato;do cmp "$src" "$root/hardware/native21-stage15b/source/$src";done
patch -s -p1 -F0 -i "$here/source.patch"
shasum -a256 --quiet -c "$here/source.sha256"
cp -R "$cache" "$work/cache"
export UV_CACHE_DIR="$work/cache" UV_TOOL_DIR="$work/tools" UV_PYTHON=3.12
sh "$base/compile.sh" "$work"
shasum -a256 --quiet -c "$here/source.sha256"
original=native-21/frozen/resolved-components.json
jq -e --slurpfile old "$original" '
    def parts: .components|map({key:.attributes.designator,value:.attributes})|from_entries;
    .atopile_version=="0.2.69" and (.components|length)==397 and (parts|length)==397
    and (parts as $new|$old[0]|parts|to_entries|all(.value==$new[.key]))' resolved.json >/dev/null
attributes(){
    jq -r '.components|map(.attributes)|sort_by(.designator)[]|
        [.designator,.mpn,.footprint,.value // "-"]|@tsv' "$1"
}
attributes "$original" >old.tsv
attributes resolved.json >new.tsv
(
    cd "$work/sheet"
    for f in section.kicad_sch section.kicad_pro native21.kicad_sym sym-lib-table fp-lib-table candidate-libs;do
        cp -R "$root/hardware/native21-stage15b/$f" .
    done
    patch -s -p1 -F0 -i "$here/../native/u26.patch"
    fp=Package_SO.pretty/SSOP-8_2.95x2.8mm_P0.65mm.kicad_mod
    cp "${KICAD10_FOOTPRINT_DIR:-/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints}/$fp" "candidate-libs/$fp"
    echo "8b77f3d670a43e2ddda2c7ac3dc5b3cb8b4511e0ba48bd68220a59679cf2344c  candidate-libs/$fp" | shasum -a256 --quiet -c -
    touch .pivot-scratch
    python3 -IB "$here/schematic.py"
    kicad-cli sch export netlist --format kicadxml -o native.xml section.kicad_sch >export.log 2>&1 || { cat export.log; exit 1; }
    kicad-cli sch erc --severity-all --format json -o erc.json section.kicad_sch >erc.log 2>&1 || { cat erc.log; exit 1; }
    jq -e '[.sheets[].violations[]]|(length==69 and all(.severity=="warning"))' erc.json >/dev/null
    jq -S 'del(.date)|.sheets |= map(.violations |= sort_by(.type,.items))' erc.json >erc.sorted
    shasum -a256 --quiet -c "$here/erc.sha256"
    echo 'KiCad 10.0.4 matched 60 isolated labels and 9 ground warnings. Zero ERC errors.'
)
python3 -IB "$here/../j4g/export.py" ../sheet/native.xml
rustc -Dwarnings --edition 2021 -O "$here/verify.rs" -o verify
./verify | tee results.txt
diff -u "$here/results.txt" results.txt
cp xml-pins.tsv good.tsv
for pin in BR1.2 J3.1 J4.1 U1.5 U2.5 U54.2 U55.6 U56.1 U58.6 U61.6 U66.2 U69.4;do
    awk -F '\t' -v p="$pin" 'BEGIN{OFS=FS} $1==p{$2="wrong"}{print}' good.tsv >xml-pins.tsv
    if ./verify >bad.log 2>&1;then exit 1;fi
    grep -Fq "KiCad pin $pin" bad.log
done
mv good.tsv xml-pins.tsv
echo 'Rejected 12 changed KiCad pins.'
bash "$here/interlock/check.sh" |tee interlock.txt
diff -u "$here/interlock/results.txt" interlock.txt
bash "$here/cut/check.sh" "$work/source/pins.tsv"
bash "$here/energy/check.sh" "$root"
guard
if [[ -n ${dest:-} ]]; then
    cp -R elec "$dest/"
    cp ../sheet/{section.kicad_sch,native21.kicad_sym,sym-lib-table,erc.json} "$dest/"
    cp pins.tsv new.tsv results.txt "$dest/"
fi
