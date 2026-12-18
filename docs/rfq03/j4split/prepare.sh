#!/bin/sh
# Operates only in a new empty working directory.
set -eu
: "${parent:?}" "${here:?}" "${kpy:?}" "${work:?}"
test "$PWD" = "$work"
mkdir home cache docs temp config config/10.0 config/10.99 before
touch .scratch
for f in kicad_advanced fp-lib-table sym-lib-table; do
    cp "$parent/preparation/10.0/$f" config/10.0/
    cp "$parent/preparation/10.0/$f" config/10.99/
done
grep -Fxq MaximumThreads=1 config/10.0/kicad_advanced
cp -R "$parent/balanced/libs" "$parent/balanced/fp-lib-table" .
cp "$parent"/balanced/controller.kicad_* .
cp controller.kicad_pcb controller.kicad_sch before/
cp controller.kicad_pro original.pro
fp=JST_GH_BM02B-GHS-TBT_1x02-1MP_P1.25mm_Vertical.kicad_mod
cp "${KICAD10_FOOTPRINT_DIR:-/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints}/Connector_JST.pretty/$fp" libs/Connector_JST.pretty/
patch -s -p1 -F0 -i "$here/board.patch"
patch -s -p1 -F0 -i "$here/feedback.patch"
shasum -a256 --quiet -c "$here/patched.sha256"
jq -e '.board.design_settings.rule_severities |= map_values(if .=="ignore" then "warning" else . end)' original.pro >expanded
cp expanded controller.kicad_pro
LC_ALL=en_US.UTF-8 "$kpy" -IB "$here/refill.py" >refill.log 2>&1 || { tail -12 refill.log;exit 1; }
if grep -q 'assert .*failed' refill.log;then tail -12 refill.log;exit 1;fi
cmp expanded controller.kicad_pro || cp expanded controller.kicad_pro
shasum -a256 controller.kicad_pcb controller.kicad_sch controller.kicad_dru >saved.sha256
for d in before .;do
    (cd "$d";kicad-cli sch export netlist --format kicadxml -o endpoints.xml controller.kicad_sch >net.log 2>&1)
done
kicad-cli pcb export gerbers -l F.Cu,B.Cu,In1.Cu,In2.Cu,In3.Cu,In4.Cu,F.Mask,B.Mask,F.Paste,B.Paste -o plots/ controller.kicad_pcb >plots.log 2>&1
kicad-cli pcb export drill --excellon-separate-th --drill-origin absolute --excellon-units mm -o plots/ controller.kicad_pcb >>plots.log 2>&1
