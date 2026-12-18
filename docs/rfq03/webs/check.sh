#!/bin/sh
# Input two is the disposable stencil replay. Read only.
set -eu
export LC_ALL=C
webs=$(cd "$(dirname "$0")" && pwd)
root=$(cd "${1:?Temper root}" && pwd)
src=$(cd "${2:?verified stencil directory}" && pwd)
both=$(cd "${3:?verified combined directory}" && pwd)
rear=$(cd "${4:?rear stencil replay}" && pwd)
here="$webs/../panel"
ord="$root/worktrees/ps-unified/zapote/power-stage-120v/validation-results/08-manufacturing-package/native-21/owner-items/order"
export here ord
(cd "$root"; make hardware-baseline-check
 sh scripts/check_hardware_baseline.sh --board hardware/native21-stage15b/section.kicad_pcb)
(cd "$webs"; shasum -a256 --quiet -c results.sha256)
(cd "$here"; shasum -a256 --quiet -c sourcing.sha256)
(cd "$ord"; shasum -a256 --quiet -c "$here/inputs.sha256")
(cd "$webs/../stencil"; shasum -a256 --quiet -c results.sha256)
cmp "$src/plots.tsv" "$webs/../stencil/plots.tsv"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cd "$tmp"
mkdir home cache config docs temp
(export HOME="$PWD/home" TMPDIR="$PWD/temp" KICAD_CONFIG_HOME="$PWD/config" KICAD_DOCUMENTS_HOME="$PWD/docs" KICAD_CACHE_HOME="$PWD/cache"
cmp "$both/plots.tsv" "$webs/../combined/plots.tsv"
cp -R "$src/j7/art" j7
cp -R "$both/mask/j7/art" combined
cmp "$rear/mask/rear.tsv" "$webs/../rear/plots.tsv"
cp -R "$rear/mask/j7/art" rear
kpy=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3
LC_ALL=en_US.UTF-8 "$kpy" -IB "$webs/poses.py" "$src" "$both" "$rear" >raw.tsv)
sort raw.tsv >poses.tsv
shasum -a256 --quiet -c "$webs/poses.sha256"
# Reuse the archive extraction verbatim, including its internal manifest.
sed -n '/^unzip -q/,/^sed .*reader.rs/p' "$here/check.sh" >extract.sh
sh -e extract.sh
sh "$webs/build.sh"
(cd "$ord"; shasum -a256 --quiet -c "$here/inputs.sha256")
echo 'Reproduced 736 web combinations and 32 cut sites. Supplier review required.'
