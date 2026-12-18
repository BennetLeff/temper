#!/bin/sh
# Create a private, review-only synthetic unit. Do not reuse for production.
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "${1:?original Temper checkout}" && pwd)
test "$(kicad-cli version)" = 10.0.4
(cd "$here";shasum -a256 --quiet -c build.sha256)
sh "$here/../c53source/prepare.sh" "$root" "${2:?new scratch directory}"
cd "$2"
export KICAD_CONFIG_HOME="$PWD/config" KICAD_CACHE_HOME="$PWD/cache" KICAD_DOCUMENTS_HOME="$PWD/documents"
patch -s -p1 -F0 -i "$here/../j4source/controller.patch"
shasum -a256 --quiet -c "$here/../j4source/applied.sha256"
cp "$here/header.tsv" .
# Independently confirm that the requested MPN, maker and ordering code
# identify the header, not a mating housing or loose contact.
awk -F '\t' '$1=="J16" && $2=="JLC" {print $1,$4,$5,$3}' "$here/../j4source/sourcing.tsv" >supplied
awk -F '\t' 'NR==2 {print $1,$2,$3,$4}' header.tsv | cmp - supplied
(cd pcb;patch -s -p1 -F0 -i "$here/../j4split/feedback.patch"
 grep '  controller.kicad_sch$' "$here/../j4split/split.sha256" | shasum -a256 --quiet -c -)
export_xml(){
    kicad-cli sch export netlist --format kicadxml -o "$1.xml" pcb/controller.kicad_sch >"$1.log" 2>&1 || { tail -8 "$1.log";exit 1; }
    sed '/^    <date>.*<\/date>$/d;/^        <comment number="1" /d' "$1.xml" >"$1.body"
}
export_xml reference
mv pcb/controller.kicad_sch reference.kicad_sch
rustc -Dwarnings --edition 2021 "$here/model.rs" -o model
rustc -Dwarnings --edition 2021 "$here/guard.rs" -o guard
cp -R frozen before
cp bom/controller-parts.json original.json
./model
jq -e '.schema=="review.synthetic.j16" and (keys==["components","schema"]) and
  (.components|length==345) and ([.components[] | select(.attributes.designator=="J16")] | length==1)' frozen/resolved-components.json >/dev/null
jq -e --slurpfile old original.json --arg p 'BM02B-GHS-TBT(LF)(SN)' '
  del(.parts[$p])==$old[0] and .parts[$p].manufacturer=="JST" and
  .parts[$p].lcsc=="C161690" and .parts[$p].disposition=="HOLD" and
  ([.parts[]|select(.lcsc=="C161690")]|length)==1' bom/controller-parts.json >/dev/null
python3 -IB layout/build_schematic.py
cp pcb/controller.kicad_sch unguarded
mv pcb/controller.kicad_pcb before/controller.kicad_pcb
export_xml raw
if cmp -s raw.body reference.body; then exit 1;fi
grep -Fq 'name="j4-p1"' raw.body
./guard
export_xml guarded
grep -Fq 'name="unconnected-(J4-Pad1)"' guarded.body
grep -Fq '<node ref="J4" pin="1" pinfunction="1_1" pintype="passive+no_connect"/>' guarded.body
test "$(grep -c '<comp ref=' guarded.body)" = 345
test "$(grep -c '<net code=' guarded.body)" = 241
test "$(grep -c '<node ref=' guarded.body)" = 1063
test "$(grep -c 'name="exclude_from_bom"' guarded.body)" = 1
cmp guarded.body reference.body
echo 'U521 matched 345 components, 241 nets and 1063 endpoint assignments in KiCad XML.'
