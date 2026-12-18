#!/bin/sh
# Exercise orchestration with disposable stand-ins. The hardware replays run separately.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cd "$work"
export KICAD_DEV_CLI=fixture
mkdir -p scripts suites
printf 'hardware-baseline-check:\n\t@test ! -f stop\n' > Makefile
# shellcheck disable=SC2016
echo 'test "$1" = --board && test "$2" = hardware/native21-stage15b/section.kicad_pcb' > scripts/check_hardware_baseline.sh
cp "$here/local.sh" suites
for task in coverage/check.sh native/power.sh integration/check.sh routing/check.sh trunk/check.sh placement/check.sh margins/check.sh offset/chassis/check.sh check.sh verify-ui.sh;do
    mkdir -p "suites/$(dirname "$task")"
    cat >"suites/$task" <<'FIXTURE'
set -eu
case "$0" in
    check.sh) test "$RFQ03_SANITIZE" = 1;;
    native/power.sh) test "$2" = --fresh;;
    verify-ui.sh) test "$2" = --images;;
    coverage/*|placement/*|margins/*|trunk/*) test "$2" = --full;;
esac
echo "$0"
test ! -f "$0.fail"
FIXTURE
done
run(){
    sh suites/local.sh "$work" "$@" >run.log 2>&1
}
run standard
test "$(grep -c 'pass$' standard/status.tsv)" = 9
test ! -f standard/images.log
if run standard;then exit 1;fi
run targets --images
test "$(grep -c 'pass$' targets/status.tsv)" = 10
touch suites/routing/check.sh.fail
if run negative --images;then exit 1;fi
awk '$1=="routing" && $2=="fail"{fail++} $1=="images" && $2=="pass"{after++} END{exit !(fail==1 && after==1 && NR==11)}' negative/status.tsv
(cd negative; shasum -a 256 --quiet -c checks.sha256)
echo changed >>negative/images.log
if (cd negative; shasum -a 256 --quiet -c checks.sha256) >/dev/null 2>&1;then exit 1;fi
touch stop
if run halted;then exit 1;fi
test ! -e halted/status.tsv
echo 'Collector fixtures passed, including failure propagation, input gate, log changes and reuse refusal.'
