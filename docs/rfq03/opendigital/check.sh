#!/bin/sh
# Read only the exact 25-part build and its associated KiCad review copy.
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "${1:?original Temper root}" && pwd)
frozen=$(cd "${2:?exact frozen directory}" && pwd)
pcb=$(cd "${3:-$frozen/../pcb}" && pwd)
test "$#" = 2 || test "$#" = 3
fw="$root/worktrees/fw-unified/firmware"
source="$here/../sourceboard"
identity(){
    (cd "$root"
     awk -F '\t' '$1=="board"||$1=="input"{print $3"  "$2;n++} END{if(n!=69)exit 1}' hardware/CURRENT.tsv >"$work/inputs"
     shasum -a256 --quiet -c "$work/inputs" "$here/../originals.sha256"
     echo '9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94  hardware/native21-stage15b/section.kicad_pcb'|shasum -a256 --quiet -c -)
    (cd "$here";shasum -a256 --quiet -c results.sha256)
    (cd "$frozen";sed 's@  frozen/@  @' "$source/compiled.sha256" |shasum -a256 --quiet -c -
     cd ..;grep '  elec/' "$source/source.sha256"|shasum -a256 --quiet -c -)
    (cd "$pcb";shasum -a256 --quiet -c "$source/trial.sha256" "$source/library.sha256")
    (cd "$fw";shasum -a256 --quiet -c "$here/firmware.sha256")
}
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
identity
cd "$work"
export KICAD_CONFIG_HOME="$work/config" KICAD_DOCUMENTS_HOME="$work/docs" KICAD_CACHE_HOME="$work/cache"
kpy=${TEMPER_PCBNEW_PYTHON:-/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3}
LC_ALL=en_US.UTF-8 "$kpy" -IB "$here/review.py" "$frozen" "$pcb" "$fw"
identity
echo 'U579 verified 16 digital singleton dispositions. U8 INT remains unused and isolated.'
