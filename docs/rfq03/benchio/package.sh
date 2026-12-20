#!/usr/bin/env bash
set -euo pipefail
export LC_ALL=C TZ=America/Mexico_City
h=$(cd "$(dirname "$0")" && pwd -P)
src=${1:?verified output directory}
out=Temper-Bench1-IO-Study
test ! -e "$out.zip"
mkdir "$out" "$out/build"
(cd "$src"; shasum -a256 --quiet -c "$h/copper.sha256")
cp -R "$src"/{candidate-libs,elec,fp-lib-table,sym-lib-table,native21.kicad_sym,section.kicad_pcb,section.kicad_pro,section.kicad_sch,section.kicad_dru,new.tsv,route.tsv} "$out/"
cp "$src"/build/default.net "$out/build/"
cp "$h"/{START.md,harness.tsv,ports.tsv,parts.tsv,source.patch,moves.tsv,probes.tsv} "$out/"
(cd "$out"; find . -type f | sort |while read -r f; do shasum -a256 "$f"; done >../package.sha256
 mv ../package.sha256 manifest.sha256
 shasum -a256 --quiet -c "$h/copper.sha256"
 find . -type f -exec touch -t 202612200000 {} +)
find "$out" -type f | sort | zip -X -q "$out.zip" -@
