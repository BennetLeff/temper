#!/bin/sh
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "${1:?original Temper root}" && pwd)
identity(){
    (cd "$here"; shasum -a256 --quiet -c results.sha256)
    (cd "$root"; shasum -a256 --quiet -c "$here/../originals.sha256" "$here/../interface/inputs.sha256" "$here/inputs.sha256")
}
identity
sh "$here/../interface/check.sh" "$root" --expect-conflict
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cd "$tmp"
cp "$root/worktrees/ctrl-c51/zapote/controller/evidence/c53-order/standard-vias/board/controller.kicad_sch" .
patch -s -p1 -F0 -i "$here/../j4split/feedback.patch"
grep '  controller.kicad_sch$' "$here/../j4split/merged.sha256" | shasum -a256 --quiet -c -
"${KICAD_CLI:-kicad-cli}" sch export netlist --format kicadxml -o split.xml controller.kicad_sch >export.log 2>&1 || { tail -10 export.log;exit 1; }
awk -F'\t' 'NR>1 {print $1 "\t" $2 "\t" $4 "\t" $6}' "$here/../interface/endpoints.tsv" >nets.tsv
awk -F'"' '/<net code=/ {net=$4} /<node ref=/ {print "split\t" $2 "." $4 "\t" net "\t" $(NF-1)}' split.xml >>nets.tsv
rustc --edition 2021 -Dwarnings "$here/returns.rs" -o replay
./replay nets.tsv
for file in cables.tsv opens.tsv orders.tsv; do
    cmp "$file" "$here/$file"
    cat "$file"
done
for mutation in '/^section.J4\.1[[:space:]]/s/v15_selv/bad/' \
    '/^controller.J4\.1[[:space:]]/s/bias_good_j4/v15_selv/' \
    '/^split.J4\.15[[:space:]]/s/selv_gnd/open/' \
    '/^split.J16\.2[[:space:]]/s/selv_gnd/open/' \
    '/^split.J4\.1[[:space:]]/s/passive+no_connect/passive/' \
    '/^split.R124\.1[[:space:]]/s/bias_good_j16/bias_good_j4/'; do
    sed "$mutation" nets.tsv >bad.tsv
    if ./replay bad.tsv >failure 2>&1; then echo "Accepted $mutation";exit 1;fi
    grep -q 'panicked' failure
done
identity
echo 'U525 verified cable faults, return opens and mate orders for two hypothetical sinks. Keep disconnected.'
