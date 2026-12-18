#!/bin/sh
# Offline comparison of three time-stamped DigiKey observations.
set -eu
export LC_ALL=C
root=$(cd "$1" && pwd)
cd "$(dirname "$0")"
here=$PWD
(cd "$root"; make hardware-baseline-check
 sh scripts/check_hardware_baseline.sh --board hardware/native21-stage15b/section.kicad_pcb
 shasum -a256 --quiet -c "$here/../originals.sha256")
shasum -a256 --quiet -c results.sha256
verify(){
    jq -e --rawfile cut ../lotcheck/distributors.tsv --rawfile reel ../u21lot/observations.tsv \
          --rawfile balance ../lotcheck/balances.tsv '
      def one($column;$sku):
        [split("\n")[]|split("\t")|select(.[$column]==$sku)] |
        if length==1 then .[0] else error("missing or duplicate record") end;
      ($cut|one(1;"296-37124-1-ND")) as $c |
      ($reel|one(1;"296-37124-6-ND")) as $d |
      ($balance|one(0;"C702191")) as $b |
      .results[0] as $p |
      .total==1 and (.results|length)==1 and
      .observed_at=="2026-12-18T15:56:32+00:00" and .observed_at>$d[7] and $d[7]>$c[7] and
      $p.source=="digikey" and $p.requested=="296-37124-2-ND" and
      $p.matched_by=="digikey_pn" and $p.part_number==$p.requested and
      $p.manufacturer=="Texas Instruments" and $p.mfr_part_number=="TPS3823A-33DBVR" and
      $p.parameters["Supplier Device Package"]=="SOT-23-5" and
      $p.packaging=="Tape & Reel (TR)" and $p.min_qty==3000 and $p.stock==0 and
      $b[1:7]==["r8 U21",$p.mfr_part_number,"3","1","0","-3"] and
      $c[2:7]==[$p.manufacturer,$p.mfr_part_number,"Cut Tape (CT)","0","1"] and
      $d[2:7]==[$p.mfr_part_number,$p.manufacturer,"Digi-Reel","0","1"] and
      ($p.other_packaging | sort_by(.part_number) | map([.part_number,.packaging,.min_qty])) ==
        [[$c[1],$c[4],1],[$d[1],($d[4]+"®"),1]]' >/dev/null
}
verify <observation.json
for edit in '.results[0].mfr_part_number+="G4"' '.results[0].min_qty=1' \
            '.results[0].part_number="296-37124-6-ND"' '.results[0].stock=3000' \
            '.results[0].other_packaging[0].min_qty=3000' '.observed_at="2026-12-17T15:56:32+00:00"'; do
    changed=$(jq "$edit" observation.json)
    if printf '%s\n' "$changed" | verify; then echo "Missed $edit" >&2; exit 1; fi
done
echo 'U613 checked 296-37124-2-ND, 3000 minimum and zero available at the recorded lookup.'
echo 'U614 verified three separate DigiKey presentations and rejected six controls. U21 remains short by three before losses.'
