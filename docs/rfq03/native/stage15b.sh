#!/bin/sh
# Reproduce the stage15b warning investigation. This diagnostic is separate from full DRC.
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "$1" && pwd)
cli=${2:?absolute path to the 10.99.0 test CLI}
kpy=${TEMPER_PCBNEW_PYTHON:-/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3}
seed=${KICAD_CONFIG_HOME:-"$HOME/Library/Preferences/kicad"}
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cd "$tmp"
src="$root/hardware/native21-stage15b"
review="$root/output/engineering-review-native21-stage15b-2026-10-11/analysis"
mkdir stage15b config config/10.99 home docs cache temp
cp "$src/"section.kicad_pcb "$src/"section.kicad_sch "$src/"section.kicad_dru "$src/"section.kicad_pro \
   "$src/fp-lib-table" "$src/sym-lib-table" "$src/native21.kicad_sym" stage15b/
cp -R "$src/candidate-libs" stage15b/
shasum -a256 --quiet -c "$here/stage15b.sha256"
cp "$seed/10.0/fp-lib-table" "$seed/10.0/sym-lib-table" config/10.99/
echo MaximumThreads=1 > config/10.99/kicad_advanced
export KICAD_CONFIG_HOME="$tmp/config" KICAD_DOCUMENTS_HOME="$tmp/docs" KICAD_CACHE_HOME="$tmp/cache"
export HOME="$tmp/home" TMPDIR="$tmp/temp"
test "$("$cli" version)" = 10.99.0
cp -R stage15b original
jq '.board.design_settings.rule_severities |= with_entries(
    if (.key|test("^(track_dangling|via_dangling|lib_footprint_issues|lib_footprint_mismatch|silk_.*)$"))
    then . else .value="ignore" end)' stage15b/section.kicad_pro > original/section.kicad_pro
cp -R original local
(cd local; patch -s -p1 -F0 -i "$here/u26.patch")
cp -R original trimmed
(
    cd stage15b
    mkdir test
    "$kpy" -IB "$here/stubs.py" "$here/reports/stage15b-scoped.json" > stubs.log
    sed '/^swig\/python /d' stubs.log > measured
    cmp measured "$here/stage15b-stubs.txt"
    cp test/section.kicad_pcb ../trimmed/
)
cp -R local candidate
(cd candidate; patch -s -p1 -F0 -i "$here/stage15b-study.patch")
for name in original local trimmed candidate; do
    (
        cd "$name"
        for i in 1 2 3; do
            "$cli" pcb drc --all-track-errors --severity-all --format json -o "$i.json" section.kicad_pcb \
              > "$i.log" 2>&1 || { tail "$i.log"; exit 1; }
        done
    )
done
jq -es '
  def markers: [.violations[]|[.type,(.items|map(.uuid)|sort)]]|sort;
  def repeated: map(markers)|unique|length==1;
  (length==17) and
  (all(.[]; .source=="section.kicad_pcb" and .unconnected_items==[] and all(.violations[]; .severity=="warning"))) and
  (all(.[:3][]; .kicad_version=="10.0.4" and .schematic_parity==[] and (.ignored_checks|length)==5)) and
  (all(.[3:][]; .kicad_version=="10.99.0" and (.ignored_checks|length)==54)) and
  (.[3:]|map(.ignored_checks|map(.key)|sort)|unique|length==1) and
  (.[:10]|repeated) and (.[0].violations|length==15) and
  (.[10:14]|repeated) and (.[10].violations|length==5) and
  ([.[10].violations[]|select(.type=="track_dangling")|.items[0].uuid]==["16cc9162-7e7c-4a36-8d28-bce4b5dd4531"]) and
  (all(.[14:][]; .violations==[]))
' "$review"/drc-run-?.json "$here/reports/stage15b-scoped.json" original/?.json local/?.json \
    "$here/reports/stage15b-trimmed-scoped.json" trimmed/?.json candidate/?.json >/dev/null
shasum -a256 --quiet -c "$here/stage15b.sha256"
echo 'Stage15b matched three earlier full warning sets. Scoped replay of original, library, 11 and 12 segment trials passed.'
