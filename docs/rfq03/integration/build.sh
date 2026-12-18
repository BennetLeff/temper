#!/bin/sh
# Called by check.sh, which owns the temporary tree and the pinned references.
set -eu
: "${ps:?}" "${src:?}" "${kpy:?}" "${py:?}" "${ord:?}" "${here:?}" "${native:?}" "${s57:?}"
: "${TEMPER_STEP_PYTHON:?}"
cd "${tmp:?run check.sh}"
unit=$tmp/source/zapote/power-stage-120v
mkdir -p "$unit/native-21/verification"
git -C "$ps" archive "$src" -- audit.rs native-20/section.kicad_pcb native-20/section.kicad_pro \
    native-20/fp-lib-table native-20/candidate-libs libraries/temper.pretty libraries/lib.pretty \
    native-21/layout native-21/footprint-overrides native-21/frozen native-21/placement.json \
    native-21/stackup.json native-21/reference-labels.json models3d \
    prototype-closure/pcb/build_native21.py prototype-closure/pcb/apply_copper21.py \
    prototype-closure/pcb/pin-functions.json prototype-closure/pcb/pin_functions21.py \
    prototype-closure/pcb/build_schematic21.py tools/apply_reference_labels.py tools/write_rules.py \
    validation-plan/enclosure-fit/board_boxes.py validation-plan/enclosure-fit/native21-envelopes.json > unit.tar
tar xf unit.tar -C "$unit"
git -C "$ps/../.." archive "$src" -- scripts/gen_schematics.py > helper.tar
tar xf helper.tar -C source

run() {
    "$@" > "$tmp/tool.log" 2>&1 || { tail -30 "$tmp/tool.log" >&2; exit 1; }
}
cd "$unit"
patch -s -p1 -F0 -i "$here/producer.patch"
# place.py imports rules21.py, which reads a placed board at import time.
# Bootstrap that dependency from frozen poses. Refuse any differing regenerated pose.
run "$kpy" -B prototype-closure/pcb/build_native21.py
cp native-21/placement.json placement.expected
run "$py" -B native-21/layout/place.py
cmp placement.expected native-21/placement.json
jq -e --slurpfile r5 "$ord/pilot-r5/legend/positions.json" '
    (.references|keys) as $old | ($r5[0].references|keys) as $new |
    ($new|length)==446 and ($old-$new|length)==31 and ($new-$old)==[]
' native-21/reference-labels.json > /dev/null
jq '{schema:"temper.power-stage-120v.labels.v1",references}' \
    "$ord/pilot-r5/legend/positions.json" > native-21/reference-labels.json
shasum -a256 --quiet -c - <<'HASHES'
0b6f3b752cc89be879ffe402cb541881d188d22085048ee60819500829b124d1  native-21/layout/copper.json
e7ddec4802f0a52abc9fe458a41a9695ae367dd41157fc78d07f9ab59634bd4e  native-21/reference-labels.json
HASHES
run "$kpy" -B prototype-closure/pcb/build_native21.py
run "$py" -B native-21/layout/write_rules21.py
run "$py" -B prototype-closure/pcb/pin_functions21.py
run "$py" -B prototype-closure/pcb/build_schematic21.py
out=$tmp/rebuilt
board=$out/section.kicad_pcb
run "$kpy" -B prototype-closure/pcb/apply_copper21.py --out "$out"
run "$kpy" -B native-21/layout/board_only21.py "$board"
run "$kpy" -B native-21/layout/pad_reliefs21.py "$board"
grep '^thermal reliefs on 33 ' "$tmp/tool.log"
run "$kpy" -B tools/apply_reference_labels.py "$board" native-21/reference-labels.json \
    "$tmp/raw.kicad_pcb" "$tmp/labels.json" --components 446 --bounds 0 0 290 190
jq -e '.references_labeled == 446' "$tmp/labels.json" > /dev/null
cp native-21/section.kicad_sch native-21/native21.kicad_sym native-21/sym-lib-table "$out/"
cp -R native-21/candidate-libs "$out/"
# The historical package also retains an unused native-20 TO-247 definition.
cp -R native-20/candidate-libs/Package_TO_SOT_THT.pretty "$out/candidate-libs/"
cp -R models3d "$tmp/"
cd "$out"
patch -s -p1 -F0 -i "$native/u26.patch"
for f in section.kicad_pro section.kicad_sch section.kicad_dru native21.kicad_sym sym-lib-table fp-lib-table; do
    cmp "$f" "$tmp/expected/$f"
done
shasum -a256 --quiet -c "$ord/libs-s57.sha256"
diff -qr candidate-libs "$tmp/expected/candidate-libs"
echo 'Placement, regenerated schematic, rules, project, symbol and footprint files match.'
cd "$tmp"
run "$kpy" -IB "$here/board.py" clear expected/section.kicad_pcb empty.kicad_pcb
echo '0ac669411515ab04d2e484839e8002132ff0d2325f2c511088f767464a58ab14  empty.kicad_pcb' | shasum -a256 --quiet -c -
rustc --edition 2021 -Dwarnings -O "$here/identity.rs" -o identity
./identity empty.kicad_pcb raw.kicad_pcb "$board"
cmp empty.kicad_pcb "$board"
reject() {
    sed "$1" raw.kicad_pcb > altered
    if cmp -s altered raw.kicad_pcb || ./identity empty.kicad_pcb altered invalid > why 2>&1; then
        echo "Missed mutation $1" >&2; exit 1
    fi
    grep -q 'unmatched source object' why
}
reject 's/287.98 117.3)/287.98 117.4)/'
reject 's/(net "bias_good_j4")/(net "v15_selv")/'
reject 's/(xyz 1 1 1)/(xyz 0 0 0)/'
reject 's/(layer "B.SilkS")/(layer "F.SilkS")/'
if ./identity empty.kicad_pcb expected/section.kicad_pcb invalid > why 2>&1; then exit 1; fi
grep -q 'filled_polygon' why
awk '/^[[:space:]]*\(uuid "/ { if (!seen++) first=$0; else if (seen==2) $0=first } {print}' raw.kicad_pcb > duplicated
if ./identity empty.kicad_pcb duplicated invalid > why 2>&1; then exit 1; fi
grep -q 'duplicate UUID' why
echo 'Rejected route, net, model scale, silk side, duplicate ID and prefilled board changes.'
run "$kpy" -IB "$here/board.py" fill "$board" "$board"
cmp expected/section.kicad_pcb "$board"
echo 'Rebuilt 48 copper zones from empty. Zero opens. Exact U61 PCB, including fills.'
run "$kpy" -IB "$unit/native-21/layout/gates/silk_fields.py" "$board"
grep 'SILK FIELDS PASS' tool.log
# Use the source tree from the archive for STEP model resolution.
kicad-cli pcb export step --force --subst-models --define-var KIPRJMOD="$unit/native-21" \
    --output "$out/board.step" "$board" > step.log 2>&1 || { tail -20 step.log; exit 1; }
diff -qr "$unit/models3d" "$ps/models3d"
python3 -I "$unit/native-21/layout/gates/model_gate.py" "$board" step.log \
    "$unit/validation-plan/enclosure-fit/native21-envelopes.json" --kiprjmod "$ps/native-21" --json model.json
jq -e '.models == 362 and .dropped_in_step == ["J11","J3"] and .failures == []' model.json > /dev/null

# The STEP writer can reorder the styling section. Compare the entity stream
# preceding it, and reject any new geometric entity among the styles.
for item in archived generated; do
    if test "$item" = archived; then file="$s57/board.step"; else file="$out/board.step"; fi
    awk '
        /^DATA;$/ { data=1 }
        /^#64522 = MECHANICAL_DESIGN_GEOMETRIC_PRESENTATION_REPRESENTATION/ { style=1 }
        data && !style { print }
        style && /^#/ && $3 !~ /^(COLOUR_RGB|CURVE_STYLE|DRAUGHTING_PRE_DEFINED_CURVE_FONT|FILL_AREA_STYLE|FILL_AREA_STYLE_COLOUR|MECHANICAL_DESIGN_GEOMETRIC_PRESENTATION_REPRESENTATION|OVER_RIDING_STYLED_ITEM|PRESENTATION_STYLE_ASSIGNMENT|STYLED_ITEM|SURFACE_SIDE_STYLE|SURFACE_STYLE_FILL_AREA|SURFACE_STYLE_USAGE)\(/ { exit 1 }
        END { if (!data || !style) exit 1 }
    ' "$file" > "$item.geometry"
    run "$TEMPER_STEP_PYTHON" -IB "$unit/validation-plan/enclosure-fit/board_boxes.py" "$file" "$item.json"
    jq -ec '.boxes | select(length == 413) | sort' "$item.json" > "$item.boxes"
done
cmp archived.geometry generated.geometry
echo 'STEP entities 1 through 64521 match the archived geometry and placement.'
cmp archived.boxes generated.boxes
echo 'OpenCascade matched 413 solid bounding boxes at 0.001 mm resolution.'
