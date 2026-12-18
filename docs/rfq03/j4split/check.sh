#!/bin/sh
# Regenerate on U357, check the split on its own, then add U496 and U502.
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "${1:?original root}" && pwd)
parent=$(cd "${2:?verified U357 replay}" && pwd)
kpy=${TEMPER_PCBNEW_PYTHON:-/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3}
export here root parent kpy
identity(){
    (cd "$root";make hardware-baseline-check;sh scripts/check_hardware_baseline.sh --board hardware/native21-stage15b/section.kicad_pcb
     shasum -a256 --quiet -c "$here/../originals.sha256" "$here/../interface/inputs.sha256")
    for dir in "$here" "$here/../j3gap" "$here/../u4print" "$here/../stencilreserve";do
        (cd "$dir";shasum -a256 --quiet -c results.sha256)
    done
    (cd "$parent";shasum -a256 --quiet -c "$here/../clockstitch/outputs.sha256" "$here/../j3gap/source.sha256" "$here/../stencilreserve/inputs.sha256")
}
identity
work=$(mktemp -d)
export work
trap 'rm -rf "$work"' EXIT
cd "$work"
export RUSTUP_HOME="${RUSTUP_HOME:-$HOME/.rustup}"
export HOME="$work/home" TMPDIR="$work/temp"
export KICAD_CONFIG_HOME="$work/config" KICAD_CACHE_HOME="$work/cache" KICAD_DOCUMENTS_HOME="$work/docs"
sh "$here/prepare.sh"
shasum -a256 --quiet -c "$here/split.sha256"
echo 'U505 isolated J4.1 and moved the signal to a dedicated pair on the disposable controller.'
sh "$here/drc.sh"
sh "$here/combine.sh"
LC_ALL=en_US.UTF-8 "$kpy" -IB "$here/inventory.py" before . mix/balanced 2>inventory.log || { tail -8 inventory.log;exit 1; }
rustc --edition 2021 -Dwarnings "$here/inspect.rs" -o inspect
sh "$here/negative.sh"
echo 'U507 verified six copper layers and rejected nine endpoint, artwork and route changes.'
(cd mix/balanced;sh "$here/drc.sh" >combo.log || { tail -8 combo.log;exit 1; }
 sed 's/^U506 /U509 /' combo.log
 shasum -a256 --quiet -c "$here/merged.sha256")
identity
echo 'U510 verified the combined J3, U4 and split feedback trial. No powered or manufacturing release.'
sh "$here/../j16fit/check.sh" "$root" "$PWD/mix/balanced/controller.kicad_pcb"
sh "$here/../j16parts/check.sh" "$root" "$PWD/mix/balanced"
