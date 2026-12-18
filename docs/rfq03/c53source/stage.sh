#!/bin/sh
set -eu
export LC_ALL=C
json=frozen/resolved-components.json
jq -e '.atopile_version=="0.2.69" and .entry=="UNIT/elec/src/controller.ato:SelvController" and .schema=="temper.circuit-export.v1" and (.source_sha256|length)==14' "$json" >/dev/null
jq -r '.source_sha256 | to_entries[] | .value+"  "+.key' "$json" >sources.sha256
shasum -a256 --quiet -c sources.sha256
test "$(jq -r '.build_sha256["build/default.net"]' "$json")" = "$(shasum -a256 frozen/default.net |cut -d' ' -f1)"
jq -r '.components[]|[.address, .attributes.mpn, .attributes.footprint]|@tsv' "$json" >attrs.tsv
python3 -IB layout/build_schematic.py
kicad-cli sch export netlist --format kicadxml -o out.xml pcb/controller.kicad_sch >export.log 2>&1
