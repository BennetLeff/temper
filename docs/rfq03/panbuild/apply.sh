#!/bin/sh
# Run only inside U394's temporary R8 overlay.
set -eu
: "${phase:?}" "${scratch:?}"
shasum -a256 --quiet -c "$phase/../blowerretry/fixed.sha256"
grep -v '  main/state_handlers.c$' "$phase/../panpath/inputs.sha256" | shasum -a256 --quiet -c -
# U413 included eleven lines for a host-only Start gate before PAN_DET.
# U394 lacks that gate. Translate only the five downstream hunk addresses.
awk '
    /^@@ -(382|478|598|654|718)(,| )/ {
        split($2,a,","); split($3,b,",")
        $2="-" (-a[1]-11) (a[2]!="" ? "," a[2] : "")
        $3="+" (b[1]-11) (b[2]!="" ? "," b[2] : "")
        n++
    }
    {print}
    END {exit n!=5}
' "$phase/../panfault/unavailable.patch" > "$scratch/detector.patch"
patch -s -F0 -p1 -i "$scratch/detector.patch"
shasum -a256 --quiet -c "$phase/applied.sha256"
