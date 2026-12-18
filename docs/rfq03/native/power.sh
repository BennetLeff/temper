#!/bin/sh
# Verify the evidence and reconstruct both power studies away from their source trees.
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "$1" && pwd)
case ${2:-} in ""|--fresh) ;; *) exit 2 ;; esac
ps="$root/worktrees/ps-unified/zapote/power-stage-120v"
mfg="$ps/validation-results/08-manufacturing-package/native-21"
pilot="$mfg/owner-items/order/pilot-r5"
kpy=${TEMPER_PCBNEW_PYTHON:-/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3}
seed=${KICAD_CONFIG_HOME:-"$HOME/Library/Preferences/kicad"}
test "$(kicad-cli version)" = 10.0.4
(cd "$root"; make hardware-baseline-check
 sh scripts/check_hardware_baseline.sh --board hardware/native21-stage15b/section.kicad_pcb)
(cd "$here" && shasum -a256 --quiet -c power.sha256)
(cd "$pilot" && shasum -a256 --quiet -c SHA256SUMS)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cd "$tmp"
sh "$pilot/legend/check.sh" > plots
cmp "$here/s57-plots.txt" plots
jq -es '
  all(.[]; .source=="section.kicad_pcb" and .kicad_version=="10.99.0" and
      .unconnected_items==[] and .schematic_parity==[] and (.violations|length)==404 and
      all(.violations[]; .severity=="warning") and (.ignored_checks|length)==5) and
  (length==4) and (map([.violations[]|[.type,(.items|map(.uuid)|sort)]]|sort)|unique|length==1)
' "$here/reports/s57-original-dev.json" "$pilot"/reports/section-?.json >/dev/null
cat "$pilot"/reports/section-?.json > earlier.json
jq -nr --slurpfile places "$pilot/legend/positions.json" --rawfile desktop "$here/s57-refilled-all.rpt" \
  --slurpfile historic earlier.json -f "$here/warnings.jq" "$here/reports/s57-original-dev.json" \
  >/dev/null 2>err && { echo 'Capped singleton should fail the inventory check' >&2; exit 1; }
grep -q 'different collision set' err
echo 'All archived baseline sets match the new development report. The capped report cannot replace the inventory.'
for item in section stage15b; do
    mkdir "$item"
    if test "$item" = section; then
        src="$mfg/board-of-record-s57"
        cp -R "$ps/native-21/candidate-libs" "$item/"
    else
        src="$root/hardware/native21-stage15b"
        cp -R "$src/candidate-libs" "$item/"
    fi
    cp "$src/"section.kicad_pcb "$src/"section.kicad_pro "$src/"section.kicad_sch "$src/"section.kicad_dru \
       "$src/native21.kicad_sym" "$src/sym-lib-table" "$src/fp-lib-table" "$item/"
done
grep '  ./section/' "$here/inputs.sha256" > manifest
cat "$here/stage15b.sha256" >> manifest
shasum -a256 --quiet -c manifest
sh "$here/report.sh" section "$here/reports/s57-legend.json" > clean
for i in 1 2 3; do
    sh "$here/report.sh" section "$pilot/legend/reports/stable-full-$i.json" > actual
    cmp clean actual
done
seed_config() {
    mkdir -p "$tmp/$1-config/10.0"
    cp "$seed/10.0/fp-lib-table" "$seed/10.0/sym-lib-table" "$tmp/$1-config/10.0/"
    echo MaximumThreads=3 > "$tmp/$1-config/10.0/kicad_advanced"
    export KICAD_CONFIG_HOME="$tmp/$1-config"
}
for name in s57-legend s57-combined stage15b-study; do
    (
        case "$name" in
            s57-legend) base=section; expected=ab03213d1cde2a02e702e24706eb9a478e9955b88c094d3fa0b7b44fd11ab16f ;;
            s57-combined) base=section; expected=4817438a8767e86a701c48b038752613d9c94e11099f55f5dbb2beb714d8608b ;;
            stage15b-study) base=stage15b; expected=736ebc49e1ecaf15918fd1531eec3325682eeed7b086842d1c2e4759478d6ee4 ;;
        esac
        cp -R "$base" "$name"
        cd "$name"
        if test "$name" = stage15b-study; then
            patch -s -p1 -F0 -i "$here/stage15b-study.patch"
            echo 'b2ec30dad24bd33f3d78158c41e00d747ca9376fdcaaef1fa72b439af454f287  candidate-libs/Converter_ACDC.pretty/Converter_ACDC_MeanWell_IRM-20-xx_THT.kicad_mod' | shasum -a256 --quiet -c -
        elif test "$name" = s57-combined; then
            patch -s -p1 -F0 -i "$here/../routing/wider.patch"
        fi
        if test "$base" = section; then patch -s -p1 -F0 -i "$pilot/legend/reference-only.patch"; fi
        if test "$name" != s57-legend; then
            patch -s -p1 -F0 -i "$here/u26.patch"
            echo 'e8467a1a9543be6c71454252d056a19c08bb70709654fcad3d651ee73bd27552  fp-lib-table' | shasum -a256 --quiet -c -
        fi
        echo "$expected  section.kicad_pcb" | shasum -a256 --quiet -c -
        find . -type f -exec shasum -a256 {} + > "$tmp/$name.sha256"
        mkdir out
        seed_config "$name"
        "$kpy" -IB "$here/extract.py" section refill > refilled
        cmp section.kicad_pcb out/section.kicad_pcb
        grep -E '^zone layers (48|52) opens before and after 0 0$' refilled
        shasum -a256 --quiet -c "$tmp/$name.sha256"
        for i in 1 2 3; do
            tag="$name-$i"
            if test "$name" = s57-legend; then tag="$name"; fi
            sh "$here/report.sh" section "$here/reports/$tag.json" > receipt
            cmp "$tmp/clean" receipt
            if test "${2:-}" = --fresh; then
                (
                    seed_config "$name-$i-drc"
                    mkdir "$tmp/run-$name-$i"
                    cp -R candidate-libs section.kicad_* fp-lib-table sym-lib-table native21.kicad_sym "$tmp/run-$name-$i/"
                    cd "$tmp/run-$name-$i"
                    shasum -a256 --quiet -c "$tmp/$name.sha256"
                    kicad-cli pcb drc --all-track-errors --schematic-parity --severity-all --format json \
                        --output drc.json section.kicad_pcb > drc.log 2>&1 || { tail -8 drc.log; exit 1; }
                    grep -q 'Found 0 schematic parity issues' drc.log
                    shasum -a256 --quiet -c "$tmp/$name.sha256"
                    sh "$here/report.sh" section drc.json > actual
                    cmp "$tmp/clean" actual
                    echo "$name fresh run $i passed"
                )
            fi
            if test "$name" = s57-legend; then break; fi
        done
        echo "$name verified"
    )
done
shasum -a256 --quiet -c manifest
