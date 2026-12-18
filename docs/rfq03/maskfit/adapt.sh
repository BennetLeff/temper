#!/bin/sh
# The J7 via joins the nominal In2 polygon. Compare fresh sets to the U193
# sets rather than treating its old coordinates as an invariant.
set -eu
sed -e 's/def compare(b):/def compare(b, trial=False):/' \
    -e 's/== {(93600000, 48600000)}/== (set() if trial else {(93600000, 48600000)})/' \
    -e 's/assert len(pairs) in (7069,7070)/assert len(pairs) == (7187 if trial else 7070)/' \
    ../register/adapters/supply.py >adapters/supply.py
sed -e '/^    for radius, _, _, sites, pairs/,$d' ../combined/project.py >project.py
cat >>project.py <<'PY'
    if case == "complete":
        continue
    prior = k.LoadBoard(str(Path("../register/balanced/controller.kicad_pcb").resolve()))
    reference = {row[0]: row[1:] for row in supply["compare"](prior)}
    for radius, regions, groups, sites, pairs in supply["compare"](b, trial=True):
        nr, ng, before, links = reference.pop(radius)
        assert nr == regions and ng == groups
        assert before <= sites and links <= pairs
        added = {(93700000, 48600000)} if radius == 0 else set()
        assert sites - before == added
        assert len(pairs - links) == (117 if radius == 0 else 0)
        assert all(added.intersection(pair) for pair in pairs - links)
        print(radius, len(sites), len(pairs), len(added), len(pairs-links), sep="\t")
    assert not reference
Path("post/planes.tsv").write_text("\n".join(rows) + "\n")
PY
# Preserve U193 plotting, opening, clock, via and plane checks.
# shellcheck disable=SC2016
sed -e 's@../angular/@../register/@g' \
    -e '/^    sed .*215925000/c\
    cp "../register/$name.rs" "$name.rs"
' -e 's@run ../combined/project.py@run project.py@' \
    -e 's@cmp supply.tsv ../register/supply.tsv@cmp supply.tsv "$here/supply.tsv"@' \
    -e '/^shasum -a 256/,$d' ../register/inspect.sh >inspect.sh
sed -i '' 's|^../combined/locate$|./locate|' inspect.sh
# The same locked via at (185,24) is newly in both large ground polygons.
# run.sh independently checks the entire sorted membership delta.
sed 's/^        412$/        413/' ../combined/locate.rs >locate.rs
rustc --edition 2021 -Dwarnings locate.rs -o locate
# Additional RIM_SENSE diagnostic only. Preserve the separate 22-net gate.
# The comparator below must still reproduce the existing sub-0.25 mm case.
sed -e 's/let data = fs::read_to_string("analog.txt").unwrap();/let data = "RIM_SENSE";/' \
    -e 's/analog.len(), 22/analog.len(), 1/' \
    -e 's@for (case, n) in .*@for case in ["../register/balanced", "balanced"] {@' \
    -e '/let vias: Vec/,/assert_eq!(violations, n);/d' \
    -e '/let mut rows =/,+2d' -e '/fs::write("holes.tsv"/d' \
    -e 's/if case != "revised" {/if group == "rail" { assert!(best.0 < 0.25 \&\& a > 0.); } else {/' \
    ../after_sweep.rs >rim.rs
rustc --edition 2021 -Dwarnings -O rim.rs -o rim
