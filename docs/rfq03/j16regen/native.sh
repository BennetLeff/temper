#!/bin/sh
# Additional isolated DRC trial on the exact U505 board and its project.
set -eu
export LC_ALL=C
study=$(cd "$(dirname "$0")" && pwd)
root=$(cd "${1:?original Temper checkout}" && pwd)
parent=$(cd "${2:?verified U357}" && pwd)
here="$study/../j4split"
kpy=${TEMPER_PCBNEW_PYTHON:-/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3}
(cd "$root"; make hardware-baseline-check
 sh scripts/check_hardware_baseline.sh --board hardware/native21-stage15b/section.kicad_pcb
 shasum -a256 --quiet -c "$study/../originals.sha256")
(cd "$study";shasum -a256 --quiet -c native.sha256)
(cd "$parent";shasum -a256 --quiet -c "$study/../clockstitch/outputs.sha256" "$study/../stencilreserve/inputs.sha256")
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
sh "$study/build.sh" "$root" "$tmp/unit"
(cd "$tmp/unit";shasum -a256 --quiet -c "$study/outputs.sha256")
work="$tmp/split"
mkdir "$work"
export work here kpy parent
cd "$work"
export HOME="$work/home" TMPDIR="$work/temp"
export KICAD_CONFIG_HOME="$work/config" KICAD_CACHE_HOME="$work/cache" KICAD_DOCUMENTS_HOME="$work/docs"
sh "$here/prepare.sh"
shasum -a256 --quiet -c "$here/split.sha256"
# Only the schematic changes here. Preserve the pinned PCB and design rules.
cp "$tmp/unit/pcb/controller.kicad_sch" .
grep -v '  controller.kicad_sch$' "$here/split.sha256" >saved.sha256
sed -n 's|  pcb/controller.kicad_sch$|  controller.kicad_sch|p' "$study/outputs.sha256" >>saved.sha256
test "$(wc -l <saved.sha256)" -eq 3
shasum -a256 --quiet -c saved.sha256
sh "$here/drc.sh" >trial.log || { tail -15 trial.log;exit 1; }
sed 's/^U506 /U522 generated /' trial.log
