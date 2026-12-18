#!/bin/sh
# Start from the review PCB directory. Never edit the owner ERC settings.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
test -f ../.scratch
erc(){
    kicad-cli sch erc --severity-all --format json --output "$1.json" controller.kicad_sch >"$1.log" 2>&1 ||
        { tail -6 "$1.log";exit 1; }
    jq -e '.kicad_version=="10.0.4" and ([.sheets[].violations[]] | all(.severity=="warning"))' "$1.json" >/dev/null
}
labels(){
    jq -r --arg kind "$2" '.sheets[].violations[]|select(.type==$kind)|
        [.items[0].description,.items[0].uuid]|@tsv' "$1.json" |LC_ALL=C sort |cmp - "$here/singletons.tsv"
}
erc embedded
jq -e '(.ignored_checks|length)==4 and ([.sheets[].violations[]]|
    length==373 and ([.[]|select(.type=="lib_symbol_issues")]|length)==345)' embedded.json >/dev/null
labels embedded isolated_pin_label
python3 -IB "$here/library.py"
shasum -a256 --quiet -c "$here/library.sha256"
erc local
jq -e '(.ignored_checks|length)==4 and ([.sheets[].violations[]]|length)==28' local.json >/dev/null
labels local isolated_pin_label
jq '.erc.rule_severities += {"single_global_label":"warning","four_way_junction":"warning",
    "simulation_model_issue":"warning","footprint_filter":"warning"}' expanded >controller.kicad_pro
erc all
jq -e '.ignored_checks==[] and ([.sheets[].violations[]]|length)==56' all.json >/dev/null
labels all isolated_pin_label
labels all single_global_label
cp expanded controller.kicad_pro
echo 'U573 verified 345 local symbols. All-rule ERC still flags each of 28 singletons twice.'
