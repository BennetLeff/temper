#!/bin/sh
# All generated files stay in the caller's scratch directory.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
ctrl="$2/worktrees/ctrl-c51/zapote/controller"
src="$ctrl/evidence/c53-order/standard-vias"
(cd "$1";shasum -a256 --quiet -c "$here/../dualroute/outputs.sha256")
(cd "$src/..";shasum -a256 --quiet -c "$here/../fieldcheck/controller.sha256")
(cd "$ctrl";shasum -a256 --quiet -c "$here/source.sha256")
for ext in kicad_pcb kicad_pro;do cp "$1/oblong/balanced/controller.$ext" .;done
cp "$src/board/controller.kicad_sch" "$src/REVIEW-cpl.csv" "$src/REVIEW-bom.csv" .
cp "$ctrl/elec/src/controller_parts.ato" "$ctrl/elec/src/rtd_c1_block.ato" .
cp "$here/../placementdelta/changes.tsv" "$1/plots/rim.art" .
unzip -p "$src/REVIEW-gerbers.zip" controller-F_Cu.gtl >original.gtl
export KICAD_CONFIG_HOME="$PWD/config"
test "$(kicad-cli version)" = 10.0.4
kicad-cli sch export netlist --format kicadsexpr -o trial.net controller.kicad_sch 2>sch.log ||
    { cat sch.log;exit 1; }
kicad-cli pcb export gerbers --layers B.Cu,B.Mask,B.Paste,B.Silkscreen,F.Cu,F.Mask,F.Paste \
    --subtract-soldermask --use-drill-file-origin -o "$PWD/" controller.kicad_pcb >gerbers.log
for ext in B_Cu.gbl F_Cu.gtl B_Mask.gbs F_Mask.gts B_Paste.gbp F_Paste.gtp;do
    sed '/^%TF.CreationDate,/d;/^G04 Created by KiCad /d' "controller-$ext"|cmp - "$1/plots/oblong.$ext"
done
kicad-cli pcb export pos --format csv --units mm -o native.csv controller.kicad_pcb
kicad-cli pcb export pos --format csv --units mm --bottom-negate-x -o mirror.csv controller.kicad_pcb
ruby -rjson -e '
db=JSON.parse(File.read(ARGV[0]))
%w[C61148 C107083].each do |code|
  part=db.fetch(code)
  part.fetch("pads").sort_by{|p|p.fetch("n")}.each do |p|
    puts [code,part.fetch("title"),p.fetch("layer"),p.fetch("n"),p.fetch("x"),p.fetch("y")].join("\t")
  end
end' "$ctrl/evidence/fab-loose-ends/cpl-rotation/easyeda_pads.json" >library.tsv
