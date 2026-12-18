#!/bin/sh
set -eu
here=$(cd "$(dirname "$0")" && pwd)
parent=$1
export LC_ALL=C KICAD_CONFIG_HOME="$PWD/preparation"
mkdir -p plotted
cp balanced/controller.kicad_pcb balanced/controller.kicad_pro plotted/
cd plotted
kicad-cli pcb export gerbers -l F.Mask,B.Mask,F.Paste,B.Paste -o art/ controller.kicad_pcb >plot.log
kicad-cli pcb export drill --excellon-separate-th --drill-origin absolute --excellon-units mm -o art/ controller.kicad_pcb >>plot.log
for suffix in F_Mask.gts B_Mask.gbs F_Paste.gtp B_Paste.gbp PTH.drl NPTH.drl; do
    sed -e '/^%TF.CreationDate,/d' -e '/^G04 Created by KiCad/d' -e '/^; DRILL file KiCad .* date /d' -e '/^; #@! TF.CreationDate,/d' \
        "art/controller-$suffix" >"$suffix"
    if test "$suffix" != PTH.drl && test "$suffix" != F_Paste.gtp;then cmp "$parent/plots/oblong.$suffix" "$suffix";fi
done
# Every added coordinate occurs once under the 0.3 mm tool only.
grep -Fxq T1C0.300 PTH.drl
awk 'NR==FNR{
  x=$4;y=$5;sub(/0+$/,"",x);sub(/0+$/,"",y);sub(/[.]$/,".0",x);sub(/[.]$/,".0",y)
  want["X"x"Y-"y]=1;next
}
/^T/{tool=$0}
$0 in want{if(tool!="T1"||want[$0]!=1)bad=1;want[$0]++;n++;next}
{print}
END{exit bad || n!=7}' "$here/sites.tsv" PTH.drl >filtered
cmp "$parent/plots/oblong.PTH.drl" filtered
# KiCad renumbers FreePoly apertures when saving the board.
awk -f "$here/paste.awk" "$parent/plots/oblong.F_Paste.gtp" >reference
awk -f "$here/paste.awk" F_Paste.gtp >actual
cmp reference actual
sed 's/^X205100000Y-50810000D03/X205101000Y-50810000D03/' F_Paste.gtp >shifted
awk -f "$here/paste.awk" shifted >bad
if cmp -s reference bad;then exit 1;fi
