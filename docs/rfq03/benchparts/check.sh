#!/usr/bin/env bash
set -euo pipefail
export LC_ALL=C TZ=UTC COPYFILE_DISABLE=1
here=$(cd "$(dirname "$0")" && pwd -P)
cd "$here"
root=$(cd "${TEMPER_ROOT:-../../../../..}" && pwd -P)
d=$(cd .. && pwd -P)
parent="$d/benchfull"
mode=${1:---tables}
case "$mode" in
 --tables|--archive|--rebuild|--spice) ;;
 *) echo 'Use --tables, --archive, --rebuild or --spice' >&2;exit 2;;
esac
test "$#" -le 1
out=$(mktemp -d)
trap 'rm -rf "$out"' EXIT
shasum -a 256 --quiet -c inputs.sha256
if [[ $mode == --archive || $mode == --rebuild ]];then
    bash "$d/ratings/check.sh" --archive
fi
cd "$out"
unzip -q "$parent/Temper-Bench1-Full-HOLD.zip" -d base
(cd base;shasum -a 256 --quiet -c CONTENTS.sha256)
cp -R base/assembly prior
cp "$parent/evidence/resolved.tsv" previous.tsv
cp "$here"/evidence/{JLC,Mouser,Pads,resolved,periodic,refine}.tsv .
if [[ $mode == --rebuild ]];then
    unzip -q "$d/benchio/Temper-Bench1-IO-Study.zip"
    study="$out/Temper-Bench1-IO-Study"
    (cd "$study";shasum -a 256 --quiet -c manifest.sha256)
    mkdir -p trial/source
    cp -R "$study/elec" trial/source/
    (cd trial/source;patch -s -F0 -p1 -i "$parent/ldo.patch";patch -s -F0 -p1 -i "$here/parts.patch")
    (cd trial;bash "$d/benchio/compile.sh" "$root")
    cmp trial/source/new.tsv resolved.tsv
    jq -r '.components[].attributes|select(.designator|test("^(C(12|13|19|20|126|127|128|129|42|43)|R(175|182|187)|U(3|37|38|39))$"))|[.designator,.mpn,.manufacturer,.value//"-"]|@tsv' trial/source/resolved.json | sort | cmp - "$here/evidence/Makers.tsv"
    # Atopile shares libsource labels among parts with the same footprint.
    # Permit exactly these part labels. Net and endpoint text must match raw.
    sed -e 's/(part "CC1206JKNPOCBN102")/(part "GRM31A5C3A102JW01D")/g' \
        -e 's/(part "AC2010FK-073K3L")/(part "RC2010FR-073K3L")/g' \
        -e 's/(part "16SVPK220M")/(part "6SVPC220M")/g' trial/source/build/default.net |cmp - "$study/build/default.net"
    sed -n '/^  (nets/,$p' trial/source/build/default.net > nets
    grep -q '(node ' nets
    sed -n '/^  (nets/,$p' "$study/build/default.net" |cmp nets -
    echo 'Atopile source, component identities and full connectivity verified.'
fi
rustc -O --edition 2021 -Dwarnings "$here/overlay.rs" -o overlay
rustc --edition 2021 -Dwarnings "$here/rail.rs" -o rail
./overlay
for f in Full-BOM.csv Full-inventory.csv Placement-review.tsv Manual.tsv Fit.tsv Review.svg Supply.tsv Sourcing-8.csv Screen.tsv Loop.tsv J1.tsv;do
    cmp "$f" "$here/assembly/$f"
done
cmp prior/Full-CPL.csv "$here/assembly/Full-CPL.csv"
./rail saved
if [[ $mode == --spice ]];then
    ref="$root/worktrees/ps-integrate/zapote/power-stage-120v/validation-results/01-switching-parasitics/round17/delegation/out-D33"
    (cd "$ref";shasum -a 256 --quiet -c "$here/evidence/models.sha256")
    ln -s "$ref/.models" models
    echo 'set ngbehavior=psa' > .spiceinit
    ./rail live
    cmp periodic.tsv "$here/evidence/periodic.tsv"
    cmp refine.tsv "$here/evidence/refine.tsv"
fi
packet=Temper-Bench1-Parts-HOLD.zip
bash "$here/pack.sh" "$out/$packet"
cmp "$packet" "$here/$packet"
unzip -q "$packet" -d job
(cd job;shasum -a 256 --quiet -c CONTENTS.sha256)
for f in Bench1-Bare-HOLD.zip Drills.csv Inspection.csv assembly/{Full-CPL.csv,Pad-map.csv,Top-review.gtp,Other-processes.csv,Harness.tsv,Extras.csv};do
    cmp "base/$f" "job/$f"
done
test ! -e job/assembly/Sourcing-11.csv
reject() {
    local label=$1 file=$2 change=$3 want=$4 app=${5:-overlay}
    cp "$file" clean
    sed "$change" clean > "$file"
    if cmp -s clean "$file";then echo "absent mutation $label";exit 1;fi
    if "./$app" saved >log 2>&1;then echo "accepted $label";exit 1;fi
    grep -Fq "$want" log || { cat log;exit 1; }
    mv clean "$file"
    echo "Rejected $label"
}
reject capacitance resolved.tsv '/^C126[[:space:]]/s/220uF/100uF/' 'source C126'
reject CT-alias resolved.tsv '/^C42[[:space:]]/s/100nF/1nF/' 'source C42'
reject reel JLC.tsv '/^C230632[[:space:]]/s/AC2010FK/RC2010FK/' 'catalog C230632'
reject maker JLC.tsv '/^C113872[[:space:]]/s/YAGEO/Murata/' 'maker C113872'
reject shortage JLC.tsv '/^C542293[[:space:]]/s/2649/0/' 'external evidence'
reject capacitor-sign Pads.tsv '/^C542293[[:space:]]/s/-2.67/2.67/' 'library orientation C126'
reject kelvin prior/Pad-map.csv '/^R5,2,/s/ocp_kelvin_p/hv_ret/' 'R5 mapping'
reject inlet prior/Pad-map.csv '/^J1,1,/s/ac_l_in/ac_n_in/' 'line pad'
reject angle prior/Full-CPL.csv '/^C129,/s/Top,0/Top,180/' 'CPL angle C129'
reject corner periodic.tsv '2s/140.8/64.0/' 'rail case drift' rail
echo "Bench 1 $mode reproduced. No order, connection or power release."
