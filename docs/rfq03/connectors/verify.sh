#!/bin/sh
# Regression result and mechanical disposition are deliberately separate.
set -eu
: "${here:?}" "${py:?}" "${m:?}"
test -f .scratch
evaluate() {
    jq -es -f "$here/assess.jq" "$1" evidence/ps3/ps3-clearances.json evidence/ps3/ps3-mains-span.json
}
r=evidence/ps3/ps3-retention.json
evaluate "$r" > summary.json
cat summary.json
for value in -0.01 2.99; do
    jq --argjson d "$value" '.spacing.harness_mains_J11_to_PS3_AC.span_surface_clearance_mm=$d' "$r" > bad.json
    if evaluate bad.json > rejected 2>&1; then exit 1; fi
    grep -q 'insufficient span clearance' rejected
done
echo 'Rejected the original contact and a 2.99 mm near miss despite the upstream PASS.'
jq '.mains_lead_to_wifi_coax_mm=12.98' "$r" > bad.json
if evaluate bad.json > rejected 2>&1; then exit 1; fi
grep -q 'insufficient whole-lead clearance' rejected
echo 'Rejected a 7.99 mm whole-lead margin despite a passing span survey.'
# Leave every top-level PASS in place. Check each measurement in turn.
jq '.mains_lead_to_wifi_coax_mm=12.99' "$r" > boundary.json
evaluate boundary.json | jq -e '.whole_lead_after_droop_mm==8' > /dev/null
jq -cs -f "$here/mutations.jq" "$r" evidence/ps3/ps3-clearances.json evidence/ps3/ps3-mains-span.json > cases.jsonl
n=0
while IFS= read -r row; do
    n=$((n+1))
    if printf '%s\n' "$row" | jq -e -f "$here/assess.jq" > rejected 2>&1; then
        echo "Accepted altered report $n" >&2
        exit 1
    fi
    grep -Eq 'invalid (span|clearance|retention) evidence|insufficient whole-lead clearance' rejected || { cat rejected; exit 1; }
done < cases.jsonl
test "$n" = 212
echo "Accepted the 8 mm boundary. Rejected $n altered reports including each of 159 raw readings."
"$py" -IB "$here/harness.py" "$m"
sh "$here/probe.sh"
