#!/bin/sh
set -eu
rot="$1/../rotation"
sed -e '/^    let mut results/,$d' \
    -e '/^    let mut bodies/a\
    let mut widths = Vec::new();
' -e '/^        let radius/a\
        widths.push((x - l).max(r - x) + GUARD);
' "$rot/bound.rs" >run.rs
echo '    cover_all(&mut rd,&bodies,&widths);
    drop(rd);
    assert!(child.wait().unwrap().success());
}' >>run.rs
sed -e '1,/^fn cover_all/{ /^fn cover_all/!d; }' \
    -e 's/for a in .*/for a in [0.500_f64] {/' \
    -e 's/^        let floor = .*/        let floor = 1.20701;/' \
    "$1/../anglefit/study.rs" >>run.rs
rustc --edition 2021 -Dwarnings run.rs -o solve
./solve "$2" -IB "$rot/step.py" "$3" trial.step >budget.tsv
cat budget.tsv
