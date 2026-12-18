#!/bin/sh
# Requires a normalized Atopile 0.2.69 freeze, never invokes the compiler.
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "$1" && pwd)
frozen=$(cd "$2" && pwd)
owner="$root/worktrees/ctrl-c51/zapote/controller/evidence/c53-order"
quote="$root/worktrees/ps-unified/zapote/power-stage-120v/validation-results/08-manufacturing-package/native-21/owner-items/order/quote-jlc"
identity(){
    (cd "$root";make hardware-baseline-check
     sh scripts/check_hardware_baseline.sh --board hardware/native21-stage15b/section.kicad_pcb
     shasum -a256 --quiet -c "$here/../originals.sha256")
    (cd "$here";shasum -a256 --quiet -c results.sha256)
    (cd "$quote";echo '8e496ef32ef50aff237feb4780daa034602fcaa299b82836aa8c59498809d09c  Temper-RFQ03-QUOTE-ONLY.zip' |shasum -a256 --quiet -c -)
    (cd "$owner";shasum -a256 --quiet -c "$here/../fieldcheck/controller.sha256")
    (cd "$frozen";shasum -a256 --quiet -c "$here/frozen.sha256")
}
identity
w=$(mktemp -d)
trap 'rm -rf "$w"' EXIT
cd "$w"
unzip -q "$quote/Temper-RFQ03-QUOTE-ONLY.zip" CONTENTS.sha256 requirements.tsv r8/REVIEW-bom.csv r8/REVIEW-cpl.csv
grep -E '  (requirements.tsv|r8/REVIEW-(bom|cpl).csv)$' CONTENTS.sha256 >quote.sha256
test "$(wc -l <quote.sha256)" -eq 3
shasum -a256 --quiet -c quote.sha256
cp "$owner/standard-vias/board/controller.kicad_pcb" .
cp "$frozen/default.csv" "$frozen/default.net" "$frozen/resolved-components.json" "$frozen/build-receipt.json" .
shasum -a256 --quiet -c "$here/frozen.sha256"
# The receipt's export command includes an absolute scratch path.
jq -e --slurpfile data resolved-components.json --rawfile manifest "$here/frozen.sha256" '
    ($manifest|split("\n")|map(select(length>0)|split("  ")|{key:.[1],value:.[0]})|from_entries) as $files |
    .schema=="temper.controller.source-build.v1" and .entry=="elec/src/controller.ato:SelvController" and
    .atopile=="0.2.69" and .returncode==0 and .build_report_failed==false and
    .build_command=="uv tool run --offline --from atopile==0.2.69 ato --non-interactive build elec/src/controller.ato:SelvController" and
    .exporter_sha256=="9068441892e2df3424a383c3682bdf5971527f9d4afa1812ce5171ddf8e36159" and
    .frozen_sha256==$files and .source_sha256==$data[0].source_sha256 and
    ($data[0]|.schema=="temper.circuit-export.v1" and .atopile_version=="0.2.69" and
       .entry=="UNIT/elec/src/controller.ato:SelvController" and (.source_sha256|length)==14 and
       .build_sha256["build/default.csv"]==$files["default.csv"] and
       .build_sha256["build/default.net"]==$files["default.net"])' build-receipt.json >/dev/null
jq -r '.components[]|[.address,.attributes.mpn,.attributes.footprint,(.attributes.manufacturer//"-"),
    (.attributes.designator//"-"),(.attributes.datasheet//"-")]|@tsv' resolved-components.json >attributes.tsv
rustc --edition 2021 -Dwarnings "$here/identity.rs" -o identity
verify(){
    ./identity
    cmp mapping.tsv "$here/mapping.tsv"
    cmp aliases.tsv "$here/aliases.tsv"
}
verify
# Join by exact address even if the compiler's records arrive in another order.
cp attributes.tsv saved
awk '{a[NR]=$0} END {for(i=NR;i>0;i--)print a[i]}' saved >attributes.tsv
verify >/dev/null
mv saved attributes.tsv
reject(){
    cp "$1" saved
    sed "$2" saved >"$1"
    if cmp -s "$1" saved || ./identity >bad 2>&1;then echo "Missed $2" >&2;exit 1;fi
    grep -Fq "$3" bad || { head -7 bad;exit 1; }
    mv saved "$1"
}
reject default.net 's/::interlock.watchdog"/::absent"/' 'missing resolved address'
reject default.net 's/::j_feedback"/::j4"/' 'missing resolved address'
reject attributes.tsv 's/TPS3823A-33DBVR/TLV3201AIDBVR/' 'compiler CSV U21'
reject attributes.tsv 's@cd74hc30.pdf@unexpected.pdf@' 'assertion'
reject default.csv 's/0430451600/430451600/g' 'compiler CSV J4'
reject default.csv 's/TC2050-IDC-NL-LAND,/-LAND,/' 'compiler CSV J11'
reject default.csv 's/BM02B-GHS-TBT/SM02B-GHS-TBT/g' 'compiler CSV J16'
reject r8/REVIEW-bom.csv 's/C702191/C7719/' 'RFQ group U21'
reject r8/REVIEW-bom.csv '/C546857/s/TSSOP-14/SOIC-14/' 'model/maker/package U22'
reject requirements.tsv '/^r8[[:space:]].*C546857/s/Nexperia/Texas Instruments/' 'model/maker/package U22'
reject r8/REVIEW-cpl.csv '/^U21,/d' 'assertion'
reject controller.kicad_pcb 's/board.fiducial1/other.fiducial1/' 'assertion'
verify >/dev/null
identity
echo 'U564 verified the review-only part map and rejected twelve identity changes. U22 metadata and manufacturing remain on hold.'
