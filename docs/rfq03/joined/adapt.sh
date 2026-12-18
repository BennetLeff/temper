#!/bin/sh
set -eu
# Verify the rescue J3.4 reader is the same U193 reader with the new center.
for name in all fourth; do
    sed 's/213750000,23548875/213750000,23561875/' "../register/$name.rs" | cmp - "../rescue/$name.rs"
done
# Compare pours to the matching J3 trial and retain maskfit's exact supply gain.
sed 's@../register/balanced/@../rescue/balanced/@' project.py >combined.py
sed -e 's@../register/@../rescue/@g' -e 's@run project.py@run combined.py@' \
    -e 's@cmp supply.tsv .*@cmp supply.tsv ../maskfit/supply.tsv@' inspect.sh >joined.sh
