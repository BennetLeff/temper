#!/bin/sh
# Collect every independent result, keeping the integrity checks in each suite.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "${1:?original Temper root}" && pwd)
out=${2:?new log directory}
case $# in
    2) images=0;;
    3) test "$3" = --images || exit 2;images=1;;
    *) exit 2;;
esac
: "${KICAD_DEV_CLI:?pinned KiCad 10.99 CLI required}"
mkdir "$out"
out=$(cd "$out" && pwd)
cd "$here"
identity(){
    (cd "$root";make hardware-baseline-check
    sh scripts/check_hardware_baseline.sh --board hardware/native21-stage15b/section.kicad_pcb)
}
identity
result=0
printf 'suite\tstatus\n' >"$out/status.tsv"
run(){
    name=$1
    shift
    echo "Running $name"
    if sh "$@" >"$out/$name.log" 2>&1;then
        state=pass
    else
        state=fail
        tail -12 "$out/$name.log" >&2
        result=1
    fi
    printf '%s\t%s\n' "$name" "$state" | tee -a "$out/status.tsv"
}
run coverage coverage/check.sh "$root" --full
run power native/power.sh "$root" --fresh
run integration integration/check.sh "$root"
run routing routing/check.sh "$root"
run harness trunk/check.sh "$root" --full
run front placement/check.sh "$root" --full
run margins margins/check.sh "$root" --full
run controller offset/chassis/check.sh "$root"
export RFQ03_SANITIZE=1
run offline check.sh "$root"
if test "$images" = 1;then
    unset RFQ03_SANITIZE
    run images verify-ui.sh "$root" --images
fi
identity
(cd "$out";LC_ALL=C shasum -a 256 status.tsv ./*.log >checks.sha256)
echo "Local checks only. The route to hardware release remains blocked."
exit "$result"
