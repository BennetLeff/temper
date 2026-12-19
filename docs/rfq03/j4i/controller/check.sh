#!/bin/sh
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "${1:?Temper root required}" && pwd)
owner="$root/worktrees/ctrl-c51/zapote/controller"
cache=${UV_CACHE_DIR:-$(uv cache dir)}
baseline() {
    (cd "$root"
        make hardware-baseline-check
        sh scripts/check_hardware_baseline.sh --board hardware/native21-stage15b/section.kicad_pcb)
    (cd "$owner" && shasum -a256 --quiet -c "$here/inputs.sha256")
}
baseline
mkdir "${2:?New output directory required}"
out=$(cd "$2" && pwd)
w=$(mktemp -d)
trap 'rm -rf "$w"' EXIT
mkdir "$w/tools" "$w/source"
cd "$w/source"
cp -R "$owner/elec" "$owner/ato.yaml" .
mkdir tools
cp "$owner/tools/circuit_export.py" tools/
patch -s -F0 -p0 -i "$here/controller.ato.patch"
echo '93428cf1f92254050f79ddaa867af16e16ff84408cd4498826ad758e95d6dcdb  elec/src/controller.ato' | shasum -a256 --quiet -c -
cp -R "$cache" "$w/cache"
export UV_CACHE_DIR="$w/cache" UV_TOOL_DIR="$w/tools" UV_PYTHON=3.12
# Reuse the pinned offline guard, telemetry test and exporter.
sed -e 's/power_stage_120v/controller/g' -e 's/PowerStage120V/SelvController/g' \
    -e 's|^guard=.*|guard="$2/atonames/offline"|' "$here/../../j4fowner/compile.sh" >"$w/compile.sh"
sh "$w/compile.sh" "$w" "$here/../.."
python3 -IB "$here/render.py" "$owner" "$out"
rustc -Dwarnings --edition 2021 "$here/levels.rs" -o "$w/levels"
"$w/levels"
baseline
(cd "$out" && echo '3ecddcba77285ab7363f765583955e33295d8694105d7501af3bb2b12355fa09  controller.kicad_sch' | shasum -a256 --quiet -c -)
test "$(kicad-cli version)" = 10.0.4
python3 -IB "$here/libraries.py" "$owner" "$out"
(cd "$out" && shasum -a256 --quiet -c "$here/libraries.sha256")
kicad-cli sch erc --severity-all --format json -o "$out/erc.json" "$out/controller.kicad_sch" >"$out/erc.log" 2>&1
jq -r '[.sheets[].violations[]]|group_by(.severity,.type)[]|[.[0].severity,.[0].type,length]|@tsv' "$out/erc.json"
jq -e --slurpfile original "$here/erc.json" '
   def canonical: del(.date) | .sheets |= map(.violations |= sort_by(.type,.items));
   (canonical==($original[0]|canonical)) and
   ([.sheets[].violations[]] | length==28 and all(.severity=="warning" and .type=="isolated_pin_label"))
' "$out/erc.json" >/dev/null
echo 'Controller ERC matches all 28 warnings. No PCB or physical validation.'
