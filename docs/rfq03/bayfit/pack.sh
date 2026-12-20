#!/usr/bin/env bash
# Package only a reproduced study in a fresh directory. No production exports.
set -euo pipefail
export LC_ALL=C
export TZ=America/Mexico_City
h=$(cd "$(dirname "$0")" && pwd -P)
test -f .bayfit
name=Temper-PWM-Placement-Study
test ! -e "$name.zip"
mkdir "$name"
(cd trial; shasum -a256 --quiet -c "$h/trial.sha256")
cp -R trial/{section.kicad_pcb,place.tsv,route.tsv} "$h/START.md" "$name/"
(cd Temper-Unified-Study; shasum -a256 --quiet -c manifest.sha256)
cp -R Temper-Unified-Study/{candidate-libs,section.kicad_pro,section.kicad_dru,section.kicad_sch,native21.kicad_sym,sym-lib-table,fp-lib-table,elec,build,new.tsv,harness.tsv,source.patch} "$name/"
cp "$h/placement.patch" "$name/"
(cd "$name"; find . -type f | sort |while read -r f; do shasum -a256 "$f"; done >../file-list.sha256
 mv ../file-list.sha256 manifest.sha256
 shasum -a256 --quiet -c "$h/trial.sha256"
 find . -type f -exec touch -t 202612200000 {} +)
find "$name" -type f | sort | zip -X -q "$name.zip" -@
