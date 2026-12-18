#!/bin/sh
# Run the pinned four-case web comparison with the fourth case replaced.
set -eu
art=$(cd "$(dirname "$0")" && pwd)
review=$(cd "$art/.." && pwd)
export review
src="$review/webs"
(cd "$src"; shasum -a256 --quiet -c results.sha256)
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cp "$src/build.sh" "$art/poses.sha256" "$work/"
sed -e 's/"rear"/"angular"/g' \
    -e 's/let dy = if name !=/let dy = if name == "angular" { 0.123 } else if name !=/' \
    "$src/intervals.rs" >"$work/intervals.rs"
sed 's/"rear"/"angular"/' "$src/poses.py" >"$work/poses.py"
for table in counts sites;do
    sed 's/^rear/angular/' "$src/$table.tsv" >"$work/$table.tsv"
done
# Verify original source bytes above. Keep the archive and input checks here.
# shellcheck disable=SC2016
sed -e '/^(cd "$webs";/d' -e 's@\$webs/\.\./@$review/@g' \
    -e 's/rear/angular/g' -e 's@review/angular/plots@review/angleart/plots@' \
    -e 's/Reproduced 736/Rechecked angular trial across 736/' "$src/check.sh" >"$work/check.sh"
sh "$work/check.sh" "$@"
