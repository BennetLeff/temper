#!/bin/sh
# Create an offline review in new private scratch. No in-place builds or plots.
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "$1" && pwd)
board=$(cd "$2" && pwd)
owner="$root/worktrees/ctrl-c51/zapote/controller"
names="$here/../atonames"
test "$#" = 2 || test "$#" = 3
if test "$#" = 3;then
    case "$3" in /*) test ! -e "$3" && test ! -L "$3" || exit 2;; *) exit 2;; esac
fi
identity(){
    (cd "$root";make hardware-baseline-check
        sh scripts/check_hardware_baseline.sh --board hardware/native21-stage15b/section.kicad_pcb
        shasum -a256 --quiet -c "$here/../originals.sha256")
    (cd "$here";shasum -a256 --quiet -c results.sha256)
    (cd "$names";shasum -a256 --quiet -c results.sha256)
    (cd "$owner";shasum -a256 --quiet -c "$names/owner.sha256")
    (cd "$board";shasum -a256 --quiet -c "$here/../biasroute/trial.sha256"
        sed -e '/  original.pro$/d' -e 's/  expanded$/  controller.kicad_pro/' "$here/../j16parts/sidecars.sha256" |shasum -a256 --quiet -c -)
}
identity
w=$(mktemp -d)
trap 'rm -rf "$w"' EXIT
sh "$here/../j16regen/build.sh" "$root" "$w/unit"
cd "$w/unit"
shasum -a256 --quiet -c "$here/../j16regen/outputs.sha256"
export KICAD_CONFIG_HOME="$PWD/config" KICAD_DOCUMENTS_HOME="$PWD/documents" KICAD_CACHE_HOME="$PWD/cache"
rustc --edition 2021 -Dwarnings "$names/compare.rs" -o compare
rustc --edition 2021 -Dwarnings "$here/bind.rs" -o bind
cache=$(uv cache dir)
test -d "$cache"
cp -R "$cache" "$w/uv"
mkdir "$w/tools" "$w/first" "$w/second" "$w/model" "$w/model/tools"
# Do not reuse the synthetic netlist as compiler output.
cp -R elec ato.yaml "$w/model/"
cp "$owner/tools/freeze.py" "$owner/tools/circuit_export.py" "$w/model/tools"
export UV_CACHE_DIR="$w/uv" UV_TOOL_DIR="$w/tools" UV_NO_CONFIG=1 UV_OFFLINE=1 UV_PYTHON_DOWNLOADS=never
cd "$w/model"
touch .scratch
patch -s -F0 -p1 -i "$names/names.patch"
shasum -a256 --quiet -c "$names/candidate.sha256"
patch -s -F0 -p1 -i "$here/parts.patch"
shasum -a256 --quiet -c "$here/source.sha256"
sh "$names/offline/build.sh" "$w/first"
sh "$names/receipt.sh" "$PWD" "$PWD/frozen"
shasum -a256 --quiet -c "$here/compiled.sha256" "$here/source.sha256"
(cd "$w/unit";./compare "$w/model/frozen/default.net")
echo 'U559 compiled 25 part corrections under Atopile 0.2.69. Connectivity matched.'
sh "$here/../netidentity/check.sh" "$root" "$w/model/frozen"
cp -R elec "$w/first/"
mv frozen "$w/first/frozen"
mv build "$w/first/build"
patch -s -F0 -p1 -i "$here/maker.patch"
sh "$names/offline/build.sh" "$w/second"
sh "$names/receipt.sh" "$PWD" "$PWD/frozen"
shasum -a256 --quiet -c "$here/maker.sha256"
cmp "$w/first/frozen/default.net" frozen/default.net
cmp "$w/first/frozen/default.csv" frozen/default.csv
jq -e --slurpfile old "$w/first/frozen/resolved-components.json" '
    ($old[0] | .components[] | select(.attributes.designator=="U22") | .attributes) as $u |
    $u.mpn=="74HC30PW,118" and $u.manufacturer=="Texas Instruments" and
    .components==($old[0].components | map(if .attributes.designator=="U22"
        then .attributes.manufacturer="Nexperia" |
             .attributes.datasheet="https://assets.nexperia.com/documents/data-sheet/74HC_HCT30.pdf"
        else . end))
' frozen/resolved-components.json >/dev/null
echo 'U570 verified the U22 manufacturer and datasheet. Both builds agree on the netlist and CSV.'
cp -R "$w/unit/layout" "$w/unit/bom" .
mkdir pcb
cp -R "$board/." pcb/
export_xml(){
    (cd pcb; kicad-cli sch export netlist --format kicadxml -o "$1.xml" controller.kicad_sch >"$1.log" 2>&1 ||
        { tail -6 "$1.log";exit 1; }
    sed '/^    <date>.*<\/date>$/d;/^        <comment number="1" /d' "$1.xml" >"$1.body")
}
export_xml baseline
python3 -IB layout/build_schematic.py
"$w/unit/bind"
export_xml compiled
sed 's@<tstamps>10eaf334-1992-4679-8dd8-c3a79ecb0003</tstamps>@<tstamps>29dc6ea1-31a4-84bc-0546-50b225bf9487</tstamps>@' pcb/baseline.body |cmp - pcb/compiled.body
cp pcb/compiled.xml guarded.xml
cp -R "$w/unit/before" .
"$w/unit/compare" frozen/default.net
echo 'U560 reproduced the complete KiCad XML after binding the J16 instance and marking J4.1 unconnected.'
(
    cd pcb
    cp "$here/trial.sha256" saved.sha256
    shasum -a256 --quiet -c saved.sha256
    cp controller.kicad_pro expanded
    cp "$owner/evidence/c53-order/standard-vias/board/controller.kicad_pro" original.pro
    shasum -a256 --quiet -c "$here/../j16parts/sidecars.sha256"
    sh "$here/erc.sh"
    sh "$here/../j4split/drc.sh" >combined.log || { tail -12 combined.log;exit 1; }
    sed 's/^U506 /U561 /' combined.log
    cp expanded controller.kicad_pro
    shasum -a256 --quiet -c saved.sha256 "$here/library.sha256"
)
sh "$here/../openanalog/check.sh" "$root" "$w/first/frozen" "$w/model/pcb"
sh "$here/../opendigital/check.sh" "$root" "$w/first/frozen" "$w/model/pcb"
sh "$here/../railsense/check.sh" "$root" "$w/first/frozen"
sh "$here/../railwindow/check.sh" "$root" "$w/first/frozen"
sh "$here/../fixturemap/check.sh" "$root" "$w/model/pcb"
identity
if test "$#" = 3;then
    mkdir "$3"
    (cd pcb
     cp -R controller.kicad_pcb controller.kicad_sch controller.kicad_dru controller.kicad_pro fp-lib-table libs Ctl.kicad_sym sym-lib-table "$3/"
     cd "$3";shasum -a256 --quiet -c "$here/trial.sha256" "$here/library.sha256")
fi
echo 'U561 verified the compiled controller with nine DRC and sheet parity runs. Manufacturing remains held.'
