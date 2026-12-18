#!/bin/sh
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "$1" && pwd)
board=$(cd "$2" && pwd)
owner="$root/worktrees/ctrl-c51/zapote/controller"
test "$#" -eq 2 || { test "$#" -eq 3 && test "$3" = --native; } || exit 2
identity(){
    (cd "$root"; make hardware-baseline-check
     sh scripts/check_hardware_baseline.sh --board hardware/native21-stage15b/section.kicad_pcb
     shasum -a256 --quiet -c "$here/../originals.sha256")
    (cd "$here";shasum -a256 --quiet -c results.sha256)
    (cd "$owner";shasum -a256 --quiet -c "$here/owner.sha256")
    (cd "$board";shasum -a256 --quiet -c "$here/../j16gap/trial.sha256"
     sed -n 's|  expanded$|  controller.kicad_pro|p' "$here/../j16parts/sidecars.sha256" |shasum -a256 --quiet -c -)
}
identity
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cd "$work"
export KICAD_CONFIG_HOME="$work/config" KICAD_CACHE_HOME="$work/cache" KICAD_DOCUMENTS_HOME="$work/docs"
test "$(kicad-cli version)" = 10.0.4
kpy=${TEMPER_PCBNEW_PYTHON:-/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3}
export kpy
mkdir -p layout tools balanced evidence
while read -r _ name; do cp "$owner/$name" "$name"; done <"$here/owner.sha256"
shasum -a256 --quiet -c "$here/owner.sha256"
patch -s -F0 -p1 -i "$here/../placement/back.patch"
cp "$board"/controller.kicad_* balanced/
# Single fitted-status change. All placements, pad geometry and copper remain.
sed '/property "Reference" "C50"/,/(attr smd)/s/(attr smd)/(attr smd dnp)/' "$board/controller.kicad_pcb" >balanced/controller.kicad_pcb
extract(){
    LC_ALL=en_US.UTF-8 "$kpy" -IB "$here/pads.py" >current.tsv 2>read.log
}
if extract; then exit 1;fi
grep -q 'ValueError: U21 only: unmodelled parts on v3v3: .*TPS3823A-33DBVR' read.log
if test "$#" -eq 3;then
    sh "$here/native.sh" 95532136c0b79dfa43aa46b433dad60097d75db145b3b67144f0b98f0e5d924f "$here/historical.tsv"
    echo 'C50 DNP control reproduced the historical layout and DFM reports byte for byte.'
fi
patch -s -F0 -p1 -i "$here/roles.patch"
shasum -a256 --quiet -c "$here/patched.sha256"
extract || { tail -5 read.log;exit 1; }
awk -F '\t' '$11==1 {if($1!="C50")exit 1;n++} END {if(n!=2)exit 1}' pads.tsv
rustc --edition 2021 -Dwarnings "$here/verify.rs" -o verify
if ./verify >rejected 2>&1;then exit 1;fi
grep -q 'DNP C50' rejected
mv pads.tsv dnp.tsv
cp "$board/controller.kicad_pcb" balanced/
(cd balanced;shasum -a256 --quiet -c "$here/../j16gap/trial.sha256")
extract || { tail -5 read.log;exit 1; }
sed '/^C50[[:space:]]/s/1$/0/' dnp.tsv | cmp - pads.tsv
awk -F '\t' 'NR!=1||$1!=1||$2!=0.025||$3!~/^TPS3823A-33DBVR:/{exit 1} END{if(NR!=1)exit 1}' current.tsv
./verify >stubs.tsv
cmp stubs.tsv "$here/stubs.tsv"
test "$(wc -l <"$here/historical.tsv")" -eq 48
grep -v '^U21\.3[[:space:]]' "$here/historical.tsv" >same
grep -Ev '^U(1\.3|2\.3|16\.2|50\.3|51\.3)[[:space:]]' "$here/supplies.tsv" |cmp - same
if test "$#" -eq 3;then
    sh "$here/native.sh" 00b3a81d2ec96579460b9c5f801697cbc8afafc185c170c6e6462168a70d72b3 "$here/supplies.tsv"
    echo 'Patched native layout and DFM checks passed with 52 supply rows.'
fi
echo 'U553 confirmed U21.3 is MR and U21.5 is VDD. The isolated load model counts one device.'
echo 'U554 matched 52 supply rows, three buck bulk capacitors, one LDO output and all 25 corrected positions.'
reject(){
    cp "$1" original
    sed "$2" original >"$1"
    if cmp -s "$1" original || ./verify >rejected 2>&1;then echo "Missed $2";exit 1;fi
    grep -q "$3" rejected || { tail -7 rejected;exit 1; }
    mv original "$1"
}
reject pads.tsv '/^U21[[:space:]]3[[:space:]]/s/	in	/	vcc	/' 'U21 role'
reject pads.tsv '/^U21[[:space:]]/s/TPS3823A-/TPS3823-/g' 'review MPN U21'
reject pads.tsv '/^R23[[:space:]]/s/TNPW0603140KBEEA/RT0603BRD07140KL/g' 'review MPN R23'
reject pads.tsv '/^C50[[:space:]]/s/C0603C104K5RAC7867/C0603C104K5RACTU/g' 'review MPN C50'
reject pads.tsv '/^C50[[:space:]]/s/48883762/58883762/' 'wrong bypass U21.5'
reject pads.tsv '/^C95[[:space:]]/s/v5_drop/v3v3/' 'missing bypass U16.2'
reject pads.tsv '/^C96[[:space:]]/s/selv_gnd/v3v3/' 'companion C96'
reject pads.tsv '/^C13[[:space:]]/s/V15_BLW/v3v3/' 'companion C13'
reject tracks.tsv '/PCB_VIA/s/49406728/49406729/' 'U21.5 via'
./verify |cmp - "$here/stubs.tsv"
identity
echo 'U555 verified the fitted bypasses and rejected ten controls. J4 and manufacturing remain on hold.'
