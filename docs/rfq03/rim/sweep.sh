#!/bin/sh
# Keep U208's capsule reader. Compare old to new for RIM_SENSE, extending
# the targets to include the two adjacent FAN_TACH vias and their tracks.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
shasum -a256 --quiet -c "$here/../maskfit/adapters.sha256"
sed -e 's@../register/balanced@../joined/balanced@g' \
    -e 's/if group == "rail" {/if group == "rail" \&\& case == "..\/joined\/balanced" {/' \
    -e '/let rail =/a\
    let fan = ["FAN_TACH"];
' -e '/("rail", rail.as_slice()),/a\
                ("fan", fan.as_slice()),
' -e '/let wires = parse(\&input);/a\
        assert!(wires.iter().any(|o| o.name == "FAN_TACH"));
' rim.rs >clearance.rs
rustc --edition 2021 -Dwarnings -O clearance.rs -o clearance
./clearance >clearance.tsv
rustc --edition 2021 -Dwarnings --test clearance.rs -o test-clearance
./test-clearance
