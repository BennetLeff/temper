#!/bin/sh
# Compare the In2 portion only against the same trace/via capsule groups.
# The full unchanged U225 sweep runs first and supplies clearance.rs.
set -eu
sed -e 's@../joined/balanced@../rimrear/balanced@g' \
    -e 's/t.name == net \&\& !t.via()/t.name == net \&\& !t.via() \&\& t.layer == "In2.Cu"/' \
    -e '/let fan =/a\
    let line = ["line"];\
    let power = ["v3v3"];
' -e '/("fan", fan.as_slice()),/a\
                ("line", line.as_slice()),\
                ("v3v3", power.as_slice()),
' -e '/if group == "rail" \&\& case == /,/^                }$/c\
                assert!(best.0.is_finite() \&\& best.0 > 0.25 \&\& a == 0., "{net} {group} at {best:?}");
' clearance.rs >in2.rs
rustc --edition 2021 -Dwarnings -O in2.rs -o in2
./in2
