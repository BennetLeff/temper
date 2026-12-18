#!/bin/sh
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "${1:?original Temper checkout}" && pwd)
c="$root/worktrees/ctrl-c51/zapote/controller"
o="$c/evidence/c53-order"
p="$o/temperature-r8"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
(cd "$root";make hardware-baseline-check
 sh scripts/check_hardware_baseline.sh --board hardware/native21-stage15b/section.kicad_pcb
 shasum -a256 --quiet -c "$here/../originals.sha256")
(cd "$here"; shasum -a256 --quiet -c results.sha256 prepare.sha256)
pins(){
    (cd "$c"; shasum -a256 --quiet -c "$here/inputs.sha256" "$here/archive.sha256" "$p/src.sha256")
}
pins
test "$(kicad-cli version)" = 10.0.4
cd "$tmp"
export KICAD_CONFIG_HOME="$tmp/config" KICAD_CACHE_HOME="$tmp/cache"
mkdir config cache
sh "$here/prepare.sh" "$root" r8
for d in base cold;do
    cp -R r8 "$d"
    cp "$c/elec/src/controller.ato" "$d/elec/src/"
done
cp "$c/frozen/default.net" "$c/frozen/resolved-components.json" base/frozen/
cp "$o/cold-start-review/evidence/default.net" "$o/cold-start-review/evidence/resolved-components.json" cold/frozen/
(cd cold; patch -s -F0 -p1 -i "$o/cold-start-review/circuit.patch")
cmp cold/frozen/default.net r8/frozen/default.net
for d in base cold r8;do
    (cd "$d"; rm pcb/controller.kicad_sch; sh "$here/stage.sh")
done
cmp base/pcb/controller.kicad_sch "$c/pcb/controller.kicad_sch"
for d in cold-start-review sensor-guard-review; do cmp cold/pcb/controller.kicad_sch "$o/$d/board/controller.kicad_sch";done
for d in temperature-r8 service-clearance standard-vias; do cmp r8/pcb/controller.kicad_sch "$o/$d/board/controller.kicad_sch";done
cp "$p/evidence/changed.tsv" .
rustc --edition 2021 -Dwarnings "$here/verify.rs" -o verify
./verify >actual
cmp actual "$here/results.tsv"
cat actual
reject(){
    cp "$1" original
    sed "$2" original >"$1"
    if ./verify >attempt 2>failure;then echo "Accepted $2";exit 1;fi
    grep -Fq "$3" failure || { head -5 failure; exit 1; }
    mv original "$1"
}
reject r8/out.xml 's/<net code="\([0-9]*\)" name="COIL_ADC"/<net code="\1" name="WRONG"/' 'assertion'
reject r8/out.xml 's/<node ref="R159" pin="1"/<node ref="R159" pin="2"/' 'duplicate KiCad pin'
reject r8/attrs.tsv '/::r_coil_adc_bot[[:space:]]/s/ERA-3AEB5901V/RC0603FR-074K7L/' 'part R159'
reject changed.tsv '/^R159/d' 'assertion'
# A stale netlist, source or PCB context must also be caught.
cp base/frozen/default.net r8/frozen/
if (cd r8;sh "$here/stage.sh") >stale 2>&1; then exit 1; fi
cp cold/frozen/default.net r8/frozen/
cp cold/elec/src/controller.ato r8/elec/src/
if (cd r8;sh "$here/stage.sh") >stale 2>&1; then exit 1; fi
grep -Fq 'controller.ato: FAILED' stale
(cd r8; mv pcb/controller.kicad_pcb scratch.pcb; python3 -IB layout/build_schematic.py)
if diff -U0 r8/pcb/controller.kicad_sch "$o/standard-vias/board/controller.kicad_sch" >"delta"; then exit 1; else test "$?" = 1;fi
test "$(grep -c '^+ ' delta)" = 1
test "$(grep -c '^- ' delta)" = 1
grep -Fq '+ (property "Datasheet" "https://www.ti.com/lit/ds/symlink/tps3890.pdf"' delta
pins
echo 'U516 verified three schematic generations, every connected pin and seven negative controls. Archived Atopile outputs.'
