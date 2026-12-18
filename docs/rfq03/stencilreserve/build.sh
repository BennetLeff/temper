#!/bin/sh
# Work in a disposable, empty directory with copied board-specific rules.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
parent=$1
work=$PWD
cp -R "$parent"/balanced/controller.kicad_* "$parent/balanced/libs" "$parent/balanced/fp-lib-table" .
cp controller.kicad_pro original.pro
rustc -Dwarnings --edition 2021 "$here/edit.rs" -o edit
./edit
export KICAD_CONFIG_HOME="$work/config"
mkdir -p config/10.0 config/10.99
for file in kicad_advanced fp-lib-table sym-lib-table; do
    cp "$parent/preparation/10.0/$file" config/10.0/
    cp "$parent/preparation/10.0/$file" config/10.99/
done
kicad-cli pcb export gerbers -l F.Mask,B.Mask,F.Paste,B.Paste -o art/ controller.kicad_pcb >plot.log
kicad-cli pcb export gerbers -l F.Cu,In1.Cu,In2.Cu,In3.Cu,In4.Cu,B.Cu -o copper/ controller.kicad_pcb >>plot.log
kicad-cli pcb export drill --excellon-separate-th --drill-origin absolute --excellon-units mm -o art/ controller.kicad_pcb >>plot.log
normalize() {
    sed '/^%TF.CreationDate,/d;/^G04 Created by KiCad/d;/^; DRILL file KiCad .* date /d;/^; #@! TF.CreationDate,/d' "$1"
}
for name in art/controller-* copper/controller-*; do
    case "$name" in
        *.gbrjob) continue;;
        copper/*) source="$parent/balanced/artwork/${name##*/}";;
        *) source="$parent/plotted/art/${name##*/}";;
    esac
    normalize "$source" >prior
    normalize "$name" >trial
    case "$name" in
        *-F_Paste.gtp) cp prior old.gtp; cp trial new.gtp;;
        *) cmp prior trial;;
    esac
done
# One front-paste exception, eleven byte comparisons.
test "$(find art copper -name 'controller-*' ! -name '*.gbrjob' -type f |wc -l |tr -d ' ')" = 12
normalize art/controller-PTH.drl >drills
