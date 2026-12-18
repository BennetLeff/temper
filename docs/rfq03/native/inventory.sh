#!/bin/sh
# Diagnostic inventory only. Each pair of labels is visible together in at least one pass.
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "$1" && pwd)
cli=${2:?absolute path to the 10.99.0 test CLI}
out=$(mktemp -d)
trap 'rm -rf "$out"' EXIT
ps="$root/worktrees/ps-unified/zapote/power-stage-120v"
source="$ps/validation-results/08-manufacturing-package/native-21/board-of-record-s57"
pilot="$ps/validation-results/08-manufacturing-package/native-21/owner-items/order/pilot-r5"
(cd "$pilot" && shasum -a256 --quiet -c SHA256SUMS)
seed=${KICAD_CONFIG_HOME:-"$HOME/Library/Preferences/kicad"}
cd "$out"
out=$PWD
mkdir section
cp "$source"/section.kicad_* "$source"/fp-lib-table "$source"/sym-lib-table "$source"/native21.kicad_sym section/
cp -R "$ps/native-21/candidate-libs" section/
grep '  ./section/' "$here/inputs.sha256" > manifest
shasum -a256 --quiet -c manifest
export KICAD_CONFIG_HOME="$out/config" KICAD_DOCUMENTS_HOME="$out/docs" KICAD_CACHE_HOME="$out/cache"
mkdir -p config/10.99 docs cache temp home
cp "$seed/10.0/fp-lib-table" "$seed/10.0/sym-lib-table" config/10.99/
echo MaximumThreads=1 > config/10.99/kicad_advanced
export TMPDIR="$out/temp" HOME="$out/home"
test "$("$cli" version)" = 10.99.0
cp -R section subset
cd subset
# Constrain this separate diagnostic to the three silkscreen checks. Never use it for sign-off.
jq '.board.design_settings.rule_severities |= with_entries(
     if (.key|startswith("silk_")) then . else .value="ignore" end)' \
    ../section/section.kicad_pro > section.kicad_pro
cat "$pilot"/reports/section-?.json > ../earlier.json
for round in 0 1 2; do
  for pair in 01 02 03 04 12 13 14 23 24 34; do
    awk -v round="$round" -v pair="$pair" '
      /\(property "Reference" / { i=(n+round*int(n/5))%5; n++; row=NR+2 }
      NR==row {
        if ($0 !~ /\(layer "[FB].SilkS"\)/) exit 1
        if (!index(pair,i)) sub(/\.SilkS/, ".Fab")
      }
      {print}
      END {if(n!=446) exit 1}
    ' ../section/section.kicad_pcb > section.kicad_pcb
    "$cli" pcb drc --all-track-errors --severity-all --format json -o "../$pair.json" section.kicad_pcb \
       > "../$pair.log" 2>&1 || { tail "../$pair.log"; exit 1; }
    jq -ce --arg pair "$pair" '
      select(.kicad_version=="10.99.0" and .source=="section.kicad_pcb" and
        (all(.ignored_checks[]; .key|startswith("silk_")|not)) and
        (all(.violations[]; (.type|startswith("silk_")) and .severity=="warning")) and
        (all(.violations|group_by(.type)[]; length<199)))
      | [$pair, (.violations|group_by(.type)|map([.[0].type,length]))]' "../$pair.json"
  done
  jq -nr --rawfile desktop "$here/s57-refilled-all.rpt" --slurpfile places "$pilot/legend/positions.json" \
     --slurpfile historic ../earlier.json -f "$here/warnings.jq" ../??.json > "../warnings-$round.tsv"
  cmp "$here/s57-warnings.tsv" "../warnings-$round.tsv"
  echo "Group assignment $round matches the 539 recorded object pairs."
done
cd ..
for name in legend combined; do
  cp -R section "$name"
  (
    cd "$name"
    cp ../subset/section.kicad_pro .
    if test "$name" = combined; then
      patch -s -F0 -p1 -i "$here/../routing/wider.patch"
      patch -s -F0 -p1 -i "$here/u26.patch"
    fi
    patch -s -F0 -p1 -i "$pilot/legend/reference-only.patch"
    for pass in 1 2 3; do
      "$cli" pcb drc --all-track-errors --severity-all --format json -o "$pass.json" section.kicad_pcb \
        > "$pass.log" 2>&1 || { tail "$pass.log"; exit 1; }
      jq -e '.violations==[] and .source=="section.kicad_pcb" and .kicad_version=="10.99.0" and
          (all(.ignored_checks[]; .key|startswith("silk_")|not))' "$pass.json" >/dev/null
      echo "$name silkscreen pass $pass clean"
    done
  )
done
shasum -a256 --quiet -c manifest
