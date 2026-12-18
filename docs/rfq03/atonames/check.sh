#!/bin/sh
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "$1" && pwd)
owner="$root/worktrees/ctrl-c51/zapote/controller"
identity(){
    (cd "$root"; make hardware-baseline-check
     sh scripts/check_hardware_baseline.sh --board hardware/native21-stage15b/section.kicad_pcb
     shasum -a256 --quiet -c "$here/../originals.sha256")
    (cd "$here"; shasum -a256 --quiet -c results.sha256)
    (cd "$owner"; shasum -a256 --quiet -c "$here/owner.sha256")
}
identity
mode=fixture
if [ "$#" -eq 3 ] && [ "$2" = --compare ]; then
    mode=compare
    frozen=$(cd "$3" && pwd)
elif [ "$#" -eq 2 ] && [ "$2" = --compile ]; then
    mode=compile
elif [ "$#" -ne 1 ]; then
    echo "Usage: sh check.sh ROOT [--compile | --compare FROZEN]" >&2
    exit 2
fi
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
sh "$here/../j16regen/build.sh" "$root" "$tmp/unit"
cd "$tmp/unit"
shasum -a256 --quiet -c "$here/../j16regen/outputs.sha256"
candidate="$tmp/candidate"
mkdir -p "$candidate/tools"
cp -R elec ato.yaml "$candidate/"
cp "$owner/tools/freeze.py" "$owner/tools/circuit_export.py" "$candidate/tools/"
(cd "$candidate"
 patch -s -F0 -p1 -i "$here/names.patch"
 shasum -a256 --quiet -c "$here/candidate.sha256")
# Replay the renderer fixture on the amended source. It cannot establish
# that the compiler accepts these declarations or emits these names.
cp "$candidate/elec/src/controller.ato" elec/src/
cp before/default.net before/resolved-components.json frozen/
cp original.json bom/controller-parts.json
./model
shasum -a256 --quiet -c "$here/../j16regen/outputs.sha256"
rustc -Dwarnings --edition 2021 "$here/compare.rs" -o compare
./compare frozen/default.net
# Renumber every code and replace the J16 instance ID. Neither is identity.
sed -E 's/\(code "([0-9]+)"\)/(code "9\1")/g;s/10eaf334-1992-4679-8dd8-c3a79ecb0003/e823c027-af23-4843-84b0-af0cc1e10556/g' frozen/default.net >renumbered
test "$(grep -c '(net (code "9' renumbered)" = 244
test "$(grep -c 'e823c027-af23-4843-84b0-af0cc1e10556' renumbered)" = 2
./compare renumbered >/dev/null
reject(){
    sed "$1" frozen/default.net >bad.net
    if cmp -s frozen/default.net bad.net || ./compare bad.net >rejected 2>&1; then
        echo "Missed $1" >&2; exit 1
    fi
    grep -Fq "$2" rejected || { head -6 rejected; exit 1; }
}
reject 's/(name "p1")/(name "r_runaway_top-p1")/' 'net at R39.1'
reject 's/(name "j4-p1")/(name "p1")/' 'duplicate name'
reject 's/(name "j4-p1")/(name "other")/' 'net at J4.1'
reject 's/(ref "J4") (pin "16")/(ref "J4") (pin "1")/' 'duplicate endpoint'
reject 's/(ref "J16") (pin "1")/(ref "J16") (pin "3")/' 'net at J16.1'
reject 's/::j_feedback"/::other"/' 'instance J16'
# An actual pre-R8 receipt is valid only against its own source. Neither
# that receipt nor the renderer fixture can qualify this candidate.
sh "$here/receipt.sh" "$owner" "$owner/frozen"
for rejected in "$owner/frozen" "$tmp/unit/frozen"; do
    if sh "$here/receipt.sh" "$candidate" "$rejected"; then echo 'Unexpected receipt acceptance' >&2; exit 1; fi
done
echo 'U541 checked the two source overrides against pinned hashes.'
echo 'U542 accepted changed net codes and instance ID. Six network controls and two inapplicable freezes rejected.'
if [ "$mode" = compile ]; then
    cache=$(uv cache dir)
    mkdir "$tmp/tools"
    cp -R "$cache" "$tmp/uv"
    (cd "$candidate"
     export UV_CACHE_DIR="$tmp/uv" UV_TOOL_DIR="$tmp/tools" UV_OFFLINE=1 UV_NO_CONFIG=1 UV_PYTHON_DOWNLOADS=never
     sh "$here/offline/build.sh" "$tmp")
    frozen="$candidate/frozen"
fi
if [ "$mode" != fixture ]; then
    (cd "$candidate"; shasum -a256 --quiet -c "$here/candidate.sha256")
    sh "$here/receipt.sh" "$candidate" "$frozen"
    jq -e --slurpfile expected frozen/resolved-components.json '
      (.components|sort_by(.address)) == ($expected[0].components|sort_by(.address))
    ' "$frozen/resolved-components.json" >/dev/null
    ./compare "$frozen/default.net"
    echo 'Atopile candidate receipt, resolved attributes and electrical comparison passed.'
else
    echo 'Synthetic candidate only in this mode. Use --compile to check the actual Atopile output.'
fi
identity
echo 'U543 verified the isolated naming trial and comparator. Keep J4 disconnected and manufacturing on hold.'
