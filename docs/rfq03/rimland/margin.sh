#!/bin/sh
# Sweep past the 130 um screen with the same two plot readers.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
export study="$here"
# shellcheck disable=SC2016
sed -e 's/^here=.*/here=$study/' -e '/^shasum /d' \
    -e 's/130001/151001/g;s/range(131)/range(152)/;s/==264/==306/' "$here/../finegrid/range.sh" >margin.sh
sh margin.sh >extended.tsv
awk '$1=="first"{print} $1=="sample" && $3<=130000{print >"prior.tsv"}' extended.tsv >first.tsv
cmp prior.tsv samples.tsv
cat first.tsv
