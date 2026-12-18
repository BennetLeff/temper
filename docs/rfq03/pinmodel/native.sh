#!/bin/sh
# Run the complete existing checks in a disposable working directory.
set -eu
cd balanced
for check in check_layout jlc_dfm_check; do
    LC_ALL=en_US.UTF-8 "${kpy:?}" -IB "../layout/$check.py" "$PWD/controller.kicad_pcb" >"$check.out" 2>"$check.log" ||
        { tail -6 "$check.log"; exit 1; }
done
echo '60cb457cdf3aae7e99abb1e0b1c36907b49eac85c4450021a31be245783afa11  jlc_dfm_check.out' | shasum -a256 --quiet -c -
echo "$1  ../evidence/layout-check.json" | shasum -a256 --quiet -c -
jq -e '.status=="PASS" and (.summary | length)==22 and (.summary | all)' ../evidence/layout-check.json >/dev/null
jq -r '.checks.decoupling.pins[] | [.pin,.net,.cap,.distance_mm] | @tsv' ../evidence/layout-check.json >measured.tsv
cmp measured.tsv "$2"
