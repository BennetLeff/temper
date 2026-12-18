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
case ${RFQ03_PARALLEL:-0} in 0|1) ;; *) exit 2;; esac
mkdir "$out"
out=$(cd "$out" && pwd)
cd "$here"
identity(){
    (cd "$root";make hardware-baseline-check
    sh scripts/check_hardware_baseline.sh --board hardware/native21-stage15b/section.kicad_pcb)
}
identity
run(){
    name=$1
    shift
    echo "Running $name"
    if sh "$@" >"$out/$name.log" 2>&1;then
        state=pass
    else
        state=fail
        tail -12 "$out/$name.log" >&2
    fi
    printf '%s\t%s\n' "$name" "$state" | tee -a "$out/$batch.tsv"
}
collect(){
    batch=$1
    case $batch in
        controller) run controller extended.sh "$root";;
        power) run power native/power.sh "$root" --fresh;;
        independent)
            run coverage coverage/check.sh "$root" --full
            run integration integration/check.sh "$root"
            run routing routing/check.sh "$root"
            run harness trunk/check.sh "$root" --full
            run front placement/check.sh "$root" --full
            run margins margins/check.sh "$root" --full
            run mounts mounts/check.sh "$root"
            run fasteners fasteners/check.sh "$root"
            run stack stack/check.sh "$root"
            run matching matching/check.sh "$root"
            run tapfit tapfit/check.sh "$root"
            run seat seat/check.sh "$root"
            run input input/check.sh "$root"
            run phasefit phasefit/check.sh "$root"
            run expiry expiry/check.sh "$root"
            run polling polling/check.sh "$root"
            run turntime turntime/check.sh "$root"
            run readphase readphase/check.sh "$root"
            run drift drift/check.sh "$root"
            run earlyread earlyread/check.sh "$root"
            run turnguard turnguard/check.sh "$root"
            run jitterguard jitterguard/check.sh "$root"
            run liftguard liftguard/check.sh "$root"
            run framebuild framebuild/check.sh "$root"
            run freshstart freshstart/check.sh "$root"
            run startwindow startwindow/check.sh "$root"
            run startconfirm startconfirm/check.sh "$root"
            run lastread lastread/check.sh "$root"
            run handoff handoff/check.sh "$root"
            run stopage stopage/check.sh "$root"
            run blowerretry blowerretry/check.sh "$root"
            run entryage entryage/check.sh "$root"
            run panpath panpath/check.sh "$root"
            run requestguard requestguard/check.sh "$root"
            run stopread stopread/check.sh "$root"
            run panfault panfault/check.sh "$root"
            run panreturn panreturn/check.sh "$root"
            run stopcapture stopcapture/check.sh "$root"
            run panfresh panfresh/check.sh "$root"
            run panloop panloop/check.sh "$root"
            run panready panready/check.sh "$root"
            run biaspath biaspath/check.sh "$root"
            run stopproof stopproof/check.sh "$root"
            run panlock panlock/check.sh "$root"
            run stockroute stockroute/check.sh "$root"
            run landrisk landrisk/check.sh "$root"
            run u61path u61path/check.sh "$root"
            run readback readback/check.sh "$root"
            run u34fit u34fit/check.sh "$root"
            run stopchannel stopchannel/check.sh "$root"
            run pansense pansense/check.sh "$root"
            run resetproof resetproof/check.sh "$root"
            run edgewire edgewire/check.sh "$root"
            run edgeframe edgeframe/check.sh "$root"
            run edgebind edgebind/check.sh "$root"
            run runproof runproof/check.sh "$root"
            run resetwait resetwait/check.sh "$root"
            run stopfast stopfast/check.sh "$root"
            run wireloss wireloss/check.sh "$root"
            run mountfit mountfit/check.sh "$root"
            run c53source c53source/check.sh "$root"
            run j4source j4source/check.sh "$root"
            run j16regen j16regen/check.sh "$root"
            run j16return j16return/check.sh "$root"
            run j16bias j16bias/check.sh "$root"
            run atonames atonames/check.sh "$root"
            run tabbore tabbore/check.sh "$root"
            run lotcheck lotcheck/check.sh "$root"
            run j16filter j16filter/check.sh "$root"
            run j16limit j16limit/check.sh "$root"
            run u21lot u21lot/check.sh "$root"
            run fixturemap fixturemap/check.sh "$root"
            run framespan framespan/check.sh "$root"
            run availability availability/check.sh "$root"
            run shortages shortages/check.sh "$root"
            run fieldcheck fieldcheck/check.sh "$root"
            run phase j4hold/phase.sh "$root"
            export RFQ03_SANITIZE=1
            run offline check.sh "$root"
            if test "$images" = 1;then
                unset RFQ03_SANITIZE
                run images verify-ui.sh "$root" --images
                export RFQ03_SANITIZE=1
                run trial verify-ui.sh "$root" --trial-images
                run samplebuild samplebuild/check.sh "$root"
                run queuebuild queuebuild/check.sh "$root"
                run timetarget turntime/build.sh "$root"
                run phasebuild phasebuild/check.sh "$root"
                run cancelbuild cancelbuild/check.sh "$root"
                run guardbuild guardbuild/check.sh "$root"
                run releasebuild releasebuild/check.sh "$root"
                run demandbuild demandbuild/check.sh "$root"
                run agebuild agebuild/check.sh "$root"
                run wakebuild wakebuild/check.sh "$root"
                run confirmbuild confirmbuild/check.sh "$root"
                run lastbuild lastbuild/check.sh "$root"
                run retrybuild retrybuild/check.sh "$root"
                run panbuild panbuild/check.sh "$root"
                run lockbuild lockbuild/check.sh "$root"
            fi
            ;;
    esac
}
if test "${RFQ03_PARALLEL:-0}" = 1;then
    collect power & power_pid=$!
    collect controller & controller_pid=$!
    collect independent & other_pid=$!
    failed=0
    for pid in "$power_pid" "$controller_pid" "$other_pid";do
        wait "$pid" || failed=1
    done
    test "$failed" = 0 || exit 1
else
    for group in power controller independent; do collect "$group"; done
fi
identity
cd "$out"
printf 'suite\tstatus\n' >status.tsv
cat power.tsv controller.tsv independent.tsv >>status.tsv
LC_ALL=C shasum -a 256 ./*.tsv ./*.log >checks.sha256
echo "Local checks only. The route to hardware release remains blocked."
if test "$images" = 1; then
    sh "$here/receipts/check.sh" "$out" --images
else
    sh "$here/receipts/check.sh" "$out"
fi
