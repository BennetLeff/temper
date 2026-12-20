#!/usr/bin/env bash
# Reconstruct the exact pre-route state of the verified placement experiment.
set -euo pipefail
h=$(cd "$(dirname "$0")" && pwd -P)
u=$h/../unified
p=$PWD/Temper-PWM-Placement-Study
for pair in 'recovery Temper-PS2-Fit-Study' 'shutdown Temper-Shutdown-Study'; do
    a="$h/../${pair% *}"
    (cd "$a"; shasum -a256 --quiet -c archive.sha256)
    unzip -q "$a/${pair#* }.zip"
    (cd "${pair#* }"; shasum -a256 --quiet -c manifest.sha256)
done
mkdir base
cd base
touch .review .scratch
cp -R "$p"/{candidate-libs,new.tsv,place.tsv,harness.tsv,fp-lib-table,sym-lib-table} .
cp ../Temper-PS2-Fit-Study/section.kicad_{pcb,pro,dru} .
cp ../Temper-Shutdown-Study/{pins.tsv,section.kicad_sch,native21.kicad_sym} .
cp "$u"/prepare.py .
"$K" -IB prepare.py prepare
python3 -IB "$u/rules.py"
for f in section.kicad_{sch,pro,dru} native21.kicad_sym; do cmp "$f" "$p/$f";done
cp "$L"/Connector_JST.pretty/JST_XH_B8B-XH-A_1x08_P2.50mm_Vertical.kicad_mod candidate-libs/Connector_JST.pretty/
cp "$L"/Connector_Molex.pretty/Molex_Micro-Fit_3.0_43045-1212_2x06_P3.00mm_Vertical.kicad_mod candidate-libs/Connector_Molex.pretty/
rm candidate-libs/temper.pretty/{AC,Field}_Link_ReviewOnly.kicad_mod
