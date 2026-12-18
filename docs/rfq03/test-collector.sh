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
cp -R "$here/receipts" suites/
for task in coverage/check.sh native/power.sh integration/check.sh routing/check.sh trunk/check.sh placement/check.sh margins/check.sh mounts/check.sh extended.sh fasteners/check.sh matching/check.sh tapfit/check.sh seat/check.sh input/check.sh phasefit/check.sh expiry/check.sh polling/check.sh turntime/check.sh turntime/build.sh readphase/check.sh drift/check.sh phasebuild/check.sh earlyread/check.sh turnguard/check.sh cancelbuild/check.sh guardbuild/check.sh jitterguard/check.sh liftguard/check.sh framebuild/check.sh freshstart/check.sh startwindow/check.sh startconfirm/check.sh lastread/check.sh handoff/check.sh stopage/check.sh blowerretry/check.sh entryage/check.sh panpath/check.sh requestguard/check.sh stopread/check.sh panfault/check.sh panreturn/check.sh stopcapture/check.sh panfresh/check.sh panloop/check.sh panready/check.sh biaspath/check.sh stopproof/check.sh panlock/check.sh stockroute/check.sh landrisk/check.sh u61path/check.sh readback/check.sh u34fit/check.sh stopchannel/check.sh pansense/check.sh resetproof/check.sh edgewire/check.sh edgeframe/check.sh edgebind/check.sh runproof/check.sh resetwait/check.sh stopfast/check.sh wireloss/check.sh mountfit/check.sh c53source/check.sh j4source/check.sh j16regen/check.sh j16return/check.sh j16bias/check.sh atonames/check.sh tabbore/check.sh lotcheck/check.sh j16filter/check.sh j16limit/check.sh u21lot/check.sh fixturemap/check.sh framespan/check.sh releasebuild/check.sh demandbuild/check.sh agebuild/check.sh wakebuild/check.sh confirmbuild/check.sh lastbuild/check.sh retrybuild/check.sh panbuild/check.sh lockbuild/check.sh samplebuild/check.sh queuebuild/check.sh stack/check.sh availability/check.sh shortages/check.sh fieldcheck/check.sh j4hold/phase.sh check.sh verify-ui.sh;do
    mkdir -p "suites/$(dirname "$task")"
    cat >"suites/$task" <<'FIXTURE'
set -eu
case "$0" in
    check.sh) test "$RFQ03_SANITIZE" = 1;;
    native/power.sh) test "$2" = --fresh;;
    verify-ui.sh)
        case "$2" in
            --images) test -z "${RFQ03_SANITIZE:-}";;
            --trial-images) test "$RFQ03_SANITIZE" = 1;;
            *) exit 2;;
        esac;;
    coverage/*|placement/*|margins/*|trunk/*) test "$2" = --full;;
esac
# The fixture emits known output. Changing an invocation or dropping a
# line must still fail even when the substituted script exits zero.
case "$0" in
    verify-ui.sh) if test "$2" = --images;then key=images;else key=trial;fi;;
    turntime/build.sh) key=timetarget;;
    native/*) key=power;;
    trunk/*) key=harness;;
    placement/*) key=front;;
    extended.sh) key=controller;;
    j4hold/*) key=phase;;
    check.sh) key=offline;;
    *) key=${0%/*};;

esac
awk -F '\t' -v key="$key" '$1==key{for (i=0;i<$2;i++)print substr($0,length($1)+length($2)+3)}' receipts/markers.tsv
test ! -f "$0.fail"
FIXTURE
done
run(){
    sh suites/local.sh "$work" "$@" >run.log 2>&1
}
run standard
test "$(grep -c 'pass$' standard/status.tsv)" = 80
test ! -f standard/images.log
test ! -f standard/samplebuild.log
test ! -f standard/queuebuild.log
test ! -f standard/timetarget.log
test ! -f standard/phasebuild.log
test ! -f standard/cancelbuild.log
test ! -f standard/guardbuild.log
test ! -f standard/releasebuild.log
test ! -f standard/demandbuild.log
test ! -f standard/agebuild.log
test ! -f standard/wakebuild.log
test ! -f standard/confirmbuild.log
test ! -f standard/lastbuild.log
test ! -f standard/retrybuild.log
test ! -f standard/panbuild.log
test ! -f standard/lockbuild.log
if run standard;then exit 1;fi
run targets --images
# Both reports pass individually even if the overlapping logs have
# different non-marker content. Check that the joint index rejects this.
python3 -IB suites/receipts/index.py standard targets >combined.tsv
test "$(grep -c '^host[[:space:]]' combined.tsv)" = 80
test "$(grep -c '^image[[:space:]]' combined.tsv)" = 17
cp -R targets split
echo 'extra diagnostic' >>split/controller.log
(cd split;shasum -a 256 ./*.tsv ./*.log >checks.sha256)
if python3 -IB suites/receipts/index.py standard split >omitted.tsv 2>mismatch.log; then exit 1; fi
test ! -s omitted.tsv
grep -q 'host evidence changed between reports: controller' mismatch.log
cp targets/controller.log split/controller.log
{ head -1 targets/status.tsv;sed -n '3p' targets/status.tsv;sed -n '2p' targets/status.tsv;tail -n +4 targets/status.tsv; } >split/status.tsv
rm split/power.tsv split/controller.tsv split/independent.tsv
(cd split;shasum -a 256 ./*.tsv ./*.log >checks.sha256)
if python3 -IB suites/receipts/index.py standard split >omitted.tsv 2>mismatch.log; then exit 1; fi
test ! -s omitted.tsv
grep -q 'host and combined status tables disagree' mismatch.log
echo 'Matched 80 common logs and 17 image logs. Rejected a changed host log and a reordered host table.'
test "$(grep -c 'pass$' targets/status.tsv)" = 97
export RFQ03_PARALLEL=1
run parallel --images
cmp targets/status.tsv parallel/status.tsv
# Exercise file coverage independently from the marker and digest values.
reject_file(){
    if sh suites/receipts/check.sh cut --images >bad.log 2>&1;then exit 1;fi
    grep -Fq "$1" bad.log || { cat bad.log; exit 1; }
}
cp -R targets cut
sed '/  \.\/trial\.log$/d' targets/checks.sha256 >cut/checks.sha256
# A list-only checksum checker still succeeds after this omission.
(cd cut; shasum -a 256 --quiet -c checks.sha256)
reject_file 'missing digest entries'
sed '/  \.\/status\.tsv$/d' targets/checks.sha256 >cut/checks.sha256
reject_file 'missing digest entries'
cat targets/checks.sha256 targets/checks.sha256 >cut/checks.sha256
reject_file 'duplicate digest'
sed '1s|  \./|  ../targets/|' targets/checks.sha256 >cut/checks.sha256
reject_file 'unexpected digest'
cp targets/checks.sha256 cut/
mv cut/independent.tsv cut/independent.bak
reject_file 'independent.tsv'
mv cut/independent.bak cut/independent.tsv
cp cut/phasebuild.log cut/stray.log
reject_file 'unexpected or missing reports'
rm cut/stray.log
mv cut/trial.log cut/trial.bak
ln -s ../targets/trial.log cut/trial.log
reject_file 'expected a regular file'
rm cut/trial.log
mv cut/trial.bak cut/trial.log
echo truncated >>cut/trial.log
reject_file 'digest mismatch'
cp targets/trial.log cut/
sed -i.bak '1d' cut/independent.tsv
(cd cut;shasum -a 256 ./*.tsv ./*.log >checks.sha256)
reject_file 'group tables disagree'
# A manually combined batch can legitimately have just status and logs.
rm cut/independent.tsv cut/power.tsv cut/controller.tsv
(cd cut;shasum -a 256 ./*.tsv ./*.log >checks.sha256)
sh suites/receipts/check.sh cut --images >batched.log
grep -Fq 'Verified 97 suite logs' batched.log
echo 'Verified combined and grouped reports. Rejected nine incomplete or altered records.'
# Re-hash altered logs to exercise content checks independently of hashes.
audit_changed(){
    (cd parallel; shasum -a 256 ./*.tsv ./*.log >checks.sha256)
    if sh suites/receipts/check.sh parallel --images >reject.log 2>&1; then exit 1; fi
    grep -Fq "$1" reject.log
}
cp parallel/phasebuild.log parallel/cancelbuild.log
audit_changed 'cancelbuild:'
cp targets/cancelbuild.log parallel/
cp parallel/cancelbuild.log parallel/guardbuild.log
audit_changed "guardbuild:"
cp targets/guardbuild.log parallel/
cp parallel/guardbuild.log parallel/releasebuild.log
audit_changed "releasebuild:"
cp targets/releasebuild.log parallel/
sed -i.bak "/^U324 found/d" parallel/controller.log
audit_changed "controller:"
cp targets/controller.log parallel/
sed -i.bak "/^U318 verified/d" parallel/jitterguard.log
audit_changed "jitterguard:"
cp targets/jitterguard.log parallel/
sed -i.bak "/^U332 /d" parallel/liftguard.log
audit_changed "liftguard:"
cp targets/liftguard.log parallel/
sed -i.bak "/^U340 /d" parallel/framebuild.log
audit_changed "framebuild:"
cp targets/framebuild.log parallel/
sed -i.bak "/^U343 /d" parallel/freshstart.log
audit_changed "freshstart:"
cp targets/freshstart.log parallel/
sed -i.bak "/^U344 /d" parallel/demandbuild.log
audit_changed "demandbuild:"
cp targets/demandbuild.log parallel/
sed -i.bak "/^U345 /d" parallel/agebuild.log
audit_changed "agebuild:"
cp targets/agebuild.log parallel/
for entry in startwindow:348 startconfirm:362 wakebuild:359 confirmbuild:363 lastread:366 lastbuild:373 handoff:381 stopage:390 blowerretry:393 retrybuild:394 retrybuild:407 entryage:397 panpath:400 requestguard:406 stopread:410 panfault:413 panreturn:419 stopcapture:422 panfresh:425 panloop:434 panready:437 biaspath:440 stopproof:443 panlock:446 stockroute:452 stockroute:465 landrisk:455 u61path:458 readback:461 u34fit:464 stopchannel:468 pansense:471 resetproof:474 edgewire:477 edgeframe:480 edgebind:483 runproof:486 resetwait:489 stopfast:492 wireloss:495 mountfit:501 c53source:516 j4source:519 j16regen:522 j16return:525 controller:498 controller:504 controller:507 controller:510 controller:513 controller:522 controller:528 controller:531 j16bias:540 atonames:543 tabbore:549 lotcheck:552 j16filter:558 j16limit:567 u21lot:585 fixturemap:588 framespan:594 controller:536 controller:537 controller:546 controller:555 lockbuild:448 lockbuild:449 panbuild:430 panbuild:431 controller:428 controller:416 controller:384 controller:387 controller:403 controller:369 controller:372 controller:351 controller:354 controller:355 controller:358;do
    name=${entry%:*}
    sed -i.bak "/^U${entry#*:} /d" "parallel/$name.log"
    audit_changed "$name:"
    cp "targets/$name.log" parallel/
done
sed -i.bak "/^U339 /d" parallel/controller.log
audit_changed "controller:"
cp targets/controller.log parallel/
sed -i.bak "/^U308 verified/d" parallel/controller.log
audit_changed "controller:"
cp targets/controller.log parallel/
sed -i.bak "/^U300 verified/d" parallel/turnguard.log
audit_changed "turnguard:"
cp targets/turnguard.log parallel/
sed -i.bak '/^U288 rejected/d' parallel/controller.log
audit_changed 'controller:'
cp targets/controller.log parallel/
cp parallel/timetarget.log parallel/phasebuild.log
audit_changed 'phasebuild:'
cp targets/phasebuild.log parallel/
sed -i.bak '/^U275 verified/d' parallel/controller.log
audit_changed 'controller:'
cp targets/controller.log parallel/
cp parallel/queuebuild.log parallel/timetarget.log
audit_changed 'timetarget:'
cp targets/timetarget.log parallel/
sed -i.bak '/^U262 matched/d' parallel/controller.log
audit_changed 'controller:'
cp targets/controller.log parallel/
cp parallel/images.log parallel/trial.log
audit_changed 'trial:'
cp targets/trial.log parallel/
cp parallel/trial.log parallel/samplebuild.log
audit_changed 'samplebuild:'
cp targets/samplebuild.log parallel/
sed -i.bak '/^U242 matched/d' parallel/controller.log
audit_changed 'controller:'
cp targets/controller.log parallel/
sed -i.bak '/^BLOCKED: J4/d' parallel/integration.log
audit_changed 'integration:'
cp targets/integration.log parallel/
sed -i.bak '/^stage15b-study fresh run 2 passed/d' parallel/power.log
audit_changed 'power:'
cp targets/power.log parallel/
sed -i.bak '/^Angular artwork passed/d' parallel/controller.log
audit_changed 'controller:'
cp targets/controller.log parallel/
cat targets/stack.log >>parallel/stack.log
audit_changed 'stack:'
cp targets/stack.log parallel/
sed -i.bak '/^U222 verified/d' parallel/controller.log
audit_changed 'controller:'
cp targets/controller.log parallel/
echo 'power	pass' >>parallel/status.tsv
audit_changed 'duplicate suite'
touch suites/routing/check.sh.fail
if run negative --images;then exit 1;fi
awk '$1=="routing" && $2=="fail"{fail++} $1=="images" && $2=="pass"{after++} END{exit !(fail==1 && after==1)}' negative/status.tsv
sed "s/^routing[[:space:]]fail$/routing$(printf '\t')pass/" negative/status.tsv | cmp - targets/status.tsv
(cd negative; shasum -a 256 --quiet -c checks.sha256)
echo changed >>negative/images.log
if (cd negative; shasum -a 256 --quiet -c checks.sha256) >/dev/null 2>&1;then exit 1;fi
rm suites/routing/check.sh.fail
touch suites/extended.sh.fail suites/mounts/check.sh.fail
if run panels;then exit 1;fi
awk '($1=="mounts" || $1=="controller") && $2=="fail"{fail++} $1=="offline" && $2=="pass"{after++} END{exit !(fail==2 && after==1)}' panels/status.tsv
touch stop
if run halted;then exit 1;fi
test ! -e halted/status.tsv
echo 'Collector fixtures passed, including failure propagation, input gate, log changes and reuse refusal.'
