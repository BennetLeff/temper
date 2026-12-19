#!/bin/sh
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "${1:?Temper root required}" && pwd)
owner="$root/worktrees/ps-integrate"
revision=d5b1e9995504f1ee7b6439a57f998d73125b3352
unit=zapote/power-stage-120v
cache=${UV_CACHE_DIR:-$(uv cache dir)}
baseline() {
    (cd "$root"
        make hardware-baseline-check
        sh scripts/check_hardware_baseline.sh --board hardware/native21-stage15b/section.kicad_pcb
        shasum -a256 --quiet -c "$here/../originals.sha256")
}
baseline
w=$(mktemp -d)
trap 'rm -rf "$w"' EXIT
mkdir "$w/source" "$w/tools"
git -C "$owner" archive "$revision:$unit" -- elec/src ato.yaml tools/circuit_export.py \
    native-21/frozen/default.net native-21/frozen/resolved-components.json > "$w/owner.tar"
cd "$w/source"
tar xf ../owner.tar
shasum -a256 --quiet -c "$here/inputs.sha256"
for f in elec/src/*.ato; do
    cmp "$f" "$root/hardware/native21-stage15b/source/$f"
done
patch -s -F0 -p1 -i "$here/source.patch"
shasum -a256 --quiet -c "$here/patched.sha256"
patch -s -F0 -p1 -i "$here/edges.patch"
shasum -a256 --quiet -c "$here/edges.sha256"
cp -R "$cache" "$w/cache"
export UV_CACHE_DIR="$w/cache" UV_TOOL_DIR="$w/tools" UV_PYTHON=3.12
sh "$here/compile.sh" "$w"
shasum -a256 --quiet -c "$here/edges.sha256"
sh "$here/attributes.sh"
rustc -Dwarnings --edition 2021 "$here/verify.rs" -o verify
./verify build/default.net
reject() {
    sed "$1" build/default.net > bad.net
    if cmp -s bad.net build/default.net || ./verify bad.net > failure 2>&1; then
        echo "Missed netlist mutation $1" >&2
        exit 1
    fi
    grep -Fq "$2" failure || { head failure >&2; exit 1; }
}
reject 's/(name "bias_good")/(name "v15_selv")/' 'names.insert'
reject 's/(name "permit_safe")/(name "bypassed")/' 'endpoint'
reject 's/(ref "U54") (pin "6")/(ref "U54") (pin "5")/' 'duplicate endpoint'
reject 's/(ref "J4") (pin "1")/(ref "J4") (pin "17")/' 'endpoint J4.1'
reject 's/(name "j4_cmd")/(name "permit")/' 'names.insert'
reject 's/(name "j4_clk")/(name "no_clock")/' 'endpoint'
reject 's/(name "j4_first")/(name "false_first")/' 'endpoint'
reject 's/(name "j4_ready")/(name "early_clear")/' 'endpoint'
mv resolved.json good.json
jq '(.components[] | select(.attributes.designator=="U54").attributes.mpn)="SN74LVC1G123DCTR"' good.json >resolved.json
if sh "$here/attributes.sh" >failure 2>&1; then
    echo 'Missed substitution of the shared library part on U54' >&2
    exit 1
fi
grep -Fq 'differ' failure
echo 'Eight netlist mutations and one resolved MPN substitution rejected.'
baseline
