#!/bin/sh
# The U538 helper reconstructs the U531 sheet. Never export a fabrication project.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
src="$1/worktrees/ctrl-c51/zapote/controller/evidence/c53-order/standard-vias/board"
export KICAD_CONFIG_HOME="$PWD/config" KICAD_CACHE_HOME="$PWD/cache"
mkdir base all
cp "$src/controller.kicad_sch" "$src/controller.kicad_pcb" base/
(cd base; patch -s -p1 -F0 -i "$here/../j4split/feedback.patch")
rustc --edition 2021 -Dwarnings "$here/../j16bias/bias.rs" -o restore
./restore prepare
cd all
grep '  controller.kicad_sch$' "$here/../j16gap/trial.sha256" | shasum -a256 --quiet -c -
export_net(){
    kicad-cli sch export netlist --format kicadxml -o "$1.xml" controller.kicad_sch >export.log 2>&1 || { tail -10 export.log; exit 1; }
    sed -n '/<nets>/,/<\/nets>/p' "$1.xml" >"$1.nets"
    test "$(grep -c '<node ref=' "$1.nets")" = 1063
    kicad-cli sch export bom --fields 'Reference,Value,MPN,Footprint,SourceInstance' \
        --field-delimiter '|' --string-delimiter '' -o "$1.bom" controller.kicad_sch >export.log 2>&1
}
export_net original
# Match three property lines in the exact pinned sheet. Remove the legacy part number.
sed '870s/CL10C102JB8NNNC/390pF_REVIEW_ONLY/;4253s/CL10C102JB8NNNC/390pF_REVIEW_ONLY/;4256s/CL10C102JB8NNNC/UNSELECTED/' controller.kicad_sch >edit
mv edit controller.kicad_sch
export_net changed
cmp original.nets changed.nets
sed '/^C97|/s/CL10C102JB8NNNC|CL10C102JB8NNNC/390pF_REVIEW_ONLY|UNSELECTED/' original.bom |cmp - changed.bom
grep -Fx 'C97|390pF_REVIEW_ONLY|UNSELECTED|Capacitor_SMD:C_0603_1608Metric|c_bias' changed.bom
echo "094a6722b0f0a5943c573ef45245cd1e9739c9fb54427876a941f8c5550d41d5  controller.kicad_sch" |shasum -a256 --quiet -c -
