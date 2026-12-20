#!/usr/bin/env bash
# Run in a fresh workspace, with the verified shutdown study alongside source/.
set -euo pipefail
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd -P)
root=${1:?original root}
tmp=$PWD
mkdir tools
cd source
git -C "$root/worktrees/ps-integrate" archive d5b1e9995504f1ee7b6439a57f998d73125b3352:zapote/power-stage-120v -- ato.yaml tools/circuit_export.py native-21/frozen/default.net native-21/frozen/resolved-components.json |tar xf -
grep -v '  elec/src/' "$here/../j4fowner/inputs.sha256" |shasum -a256 --quiet -c -
cache=${UV_CACHE_DIR:-$(uv cache dir)}
if test "$(uname)" = Darwin;then cp -cR "$cache" "$tmp/cache";else cp -R "$cache" "$tmp/cache";fi
export UV_CACHE_DIR="$tmp/cache" UV_TOOL_DIR="$tmp/tools" UV_PYTHON=3.12
sh "$here/../j4fowner/compile.sh" "$tmp"
jq -e '.atopile_version=="0.2.69" and (.components|length)==483' resolved.json >/dev/null
jq -r '.components|map(.attributes)|sort_by(.designator)[]|[.designator,.mpn,.footprint,.value // "-"]|@tsv' resolved.json >new.tsv
sed -i.bak -E 's@\(sheetpath \(names "[^"]*/elec/src/@(sheetpath (names "elec/src/@' build/default.net
