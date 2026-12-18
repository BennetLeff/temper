#!/bin/sh
# Retain the existing expected hits. A new concern must remain visible.
set -eu
: "${m:?}" "${here:?}" "${step:?}" "${py:?}"
test -f .scratch
"$py" -IB "$here/sweep.py" "$step"
"$py" -IB "$here/access.py"
jq --slurpfile cat catalog.json '
  .items |= map(. as $row | ($cat[0][]|select(.name==$row.name)) as $new |
    .bbox=$new.bbox | .sha256=$new.sha256)
  | .revision="R43 isolated connector trial"
' "$m/r43-catalog-bboxes.json" > trial.json
jq -e '.items|length==228' trial.json > /dev/null
rc=0
"$py" -IB "$m/board_in_r43.py" "$step" "$m/native21-courtyards.json" "$m/native21-envelopes.json" \
    trial.json . fit.json --expect "$m/r43-expected-hits.json" || rc=$?
test "$rc" = 1
jq -e '
    .bodies==427 and .outside_interior==[] and
    (.hits|map([.ref,.part,.distance_mm])|sort)==([
        ["BOARD","electronics_controller_J4_right_angle",0],
        ["T1","electronics_coil_lug_J2",0.5],
        ["F1","electronics_native21_J3_mate",0],
        ["PS2","electronics_native21_J3_mate",0],
        ["F2","electronics_native21_J11_mate",0]
    ]|sort) and
    (.new_hits|map(.ref)|sort)==["F1","PS2"] and
    (.worse_hits|map(.ref))==["F2"] and
    .stale_expected==[["J11","electronics_PS3_J11_anchor"]]
' fit.json >/dev/null
echo 'HOLD. Five fit findings reproduced. The connector checks use outer bounds.'
