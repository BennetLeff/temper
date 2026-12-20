#!/usr/bin/env bash
# Project the three historical 28 A grids and edge charge records. Read-only.
set -euo pipefail
export LC_ALL=C
repo=$1/worktrees/ps-integrate
base=d5b1e9995504f1ee7b6439a57f998d73125b3352:zapote/power-stage-120v
round=validation-results/05-resonant-tank-envelope/round6-full-power/outputs
d33=validation-results/01-switching-parasitics/round17/delegation/out-D33
git -C "$repo" archive "$base" -- native-21/bias_sizing.py "$d33"/edge-current{,-2.4V}/summary.json \
    "$round"/grid6-d228_gap84-L70-C050-I28-pan{180,220,260}-cases.csv | tar xf -
shasum -a256 native-21/bias_sizing.py "$d33"/edge-current{,-2.4V}/summary.json "$round"/*.csv >inputs.sha256
awk -F, 'BEGIN{OFS="\t"} FNR==1 {
    if ($2!="case" || $9!="freq_hz" || $14!="L_eq_uH" || $15!="R_eq_ohm" || $16!="C_bank_uF" ||
        $22!="i_tank_pk_a" || $24!="vc_pk_v") exit 1
    next
} {print $2,$9,$14,$15,$16,$22,$24}' "$round"/*.csv >pans.tsv
jq -r '[.cases,.maximum_positive_negative_charge_C]|@tsv' "$d33"/edge-current{,-2.4V}/summary.json >edges.tsv
