#!/usr/bin/env bash
# Bundle a retained check.sh output with project-local KiCad libraries.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd -P)
root=$(cd "${1:?original Temper root}" && pwd -P)
study=$(cd "${2:?retained study directory}" && pwd -P)
out=${3:?absolute zip path}
[[ $out = /*.zip && ! -e "$out" ]]
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
export LC_ALL=C KICAD_CONFIG_HOME="$work/settings"
mkdir "$work/settings" "$work/Temper-Discrete-Study"
cd "$work/Temper-Discrete-Study"
(cd "$root" && sh scripts/check_hardware_baseline.sh --board hardware/native21-stage15b/section.kicad_pcb)
for f in section.kicad_pro fp-lib-table candidate-libs;do
    cp -R "$root/hardware/native21-stage15b/$f" .
done
patch -s -p1 -F0 -i "$here/../native/u26.patch"
fp=Package_SO.pretty/SSOP-8_2.95x2.8mm_P0.65mm.kicad_mod
cp "${KICAD10_FOOTPRINT_DIR:-/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints}/$fp" "candidate-libs/$fp"
echo "8b77f3d670a43e2ddda2c7ac3dc5b3cb8b4511e0ba48bd68220a59679cf2344c  candidate-libs/$fp" | shasum -a256 --quiet -c -
cp "$study"/{native21.kicad_sym,sym-lib-table,section.kicad_sch,erc.json,pins.tsv,new.tsv,results.txt} .
mkdir -p elec/src
cp "$study"/elec/src/*.ato elec/src/
shasum -a256 --quiet -c "$here/source.sha256"
cmp results.txt "$here/results.txt"
cp "$here"/{source.patch,source.sha256,parts.tsv,moves.tsv} .
cp "$here/interlock/results.txt" interlock.txt
cp "$here/cut/results.txt" sources.txt
cp "$here/energy/results.txt" discharge.txt
cat > START.md <<'MD'
# Temper discrete study · RFQ 03 U766–U773

**Schematic experiment only. Keep the original boards disconnected. No fabrication or powered testing.**

Open section.kicad_sch in KiCad 10.0.4. The open bridge_feed and bias_feed terminals are intentional. No source switches, independent sensors or J11 sequencer are fitted. WINDOW is only pulled down. The U51–U69 circuit is at the bottom of the sheet. The original power PCB and controller do not match this study.

The Atopile source, KiCad symbol and footprint libraries and original offline reports accompany the sheet. Logic results stop at driver inputs. A reported grant may be false. Late highs and shared faults remain. The source and discharge simulations are separate models. No shutdown time, discharge time, independent control or electrical safety is established.

For assumptions, counterexamples and reproducible tests see docs/rfq03/pivot/README.md in the Temper repository.
MD
kicad-cli sch export netlist --format kicadxml -o ../native.xml section.kicad_sch >../export.log 2>&1
kicad-cli sch erc --severity-all --format json -o ../check.json section.kicad_sch >../erc.log 2>&1
for report in erc.json ../check.json;do
    jq -S 'del(.date)|.sheets |= map(.violations |= sort_by(.type,.items))' "$report" >erc.sorted
    shasum -a256 --quiet -c "$here/erc.sha256"
    rm erc.sorted
done
(cd ..; python3 -IB "$here/../j4g/export.py" native.xml)
sort ../xml-pins.tsv | cmp pins.tsv -
cut -f1-3 new.tsv | sort >../expected
sort ../xml-parts.tsv | cmp ../expected -
rm -f section.kicad_prl
find . -type f -print | sort | while IFS= read -r f; do shasum -a256 "$f"; done >../hashes
mv ../hashes manifest.sha256
cd ..
COPYFILE_DISABLE=1 zip -q -X -r "$out" Temper-Discrete-Study
unzip -q "$out" -d verified
(cd verified/Temper-Discrete-Study && shasum -a256 --quiet -c manifest.sha256)
wc -l Temper-Discrete-Study/manifest.sha256
