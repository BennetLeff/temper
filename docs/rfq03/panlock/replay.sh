# shellcheck shell=sh
set -eu
: "${trial:?}" "${phase:?}" "${work:?}" "${probe:?}" "${pan:?}"
shasum -a256 --quiet -c "$pan/inputs.sha256" "$trial/../blowerretry/base.sha256"
patch -s -F0 -p1 -i "$trial/../blowerretry/deny.patch"
sh "$phase/apply.sh"
sh "$trial/apply.sh" "$PWD"
cp test/CMakeLists.txt "$work/original"
cp "$work/U366.c" test/ui_esp32.c
touch .scratch
# shellcheck disable=SC2016
sed -e 's@^here=.*@here="$probe"@' -e '/^sed -i.bak .*add_dependencies/i\
sh "$trial/prepare.sh"\
' -e 's/bridge_stubs.c service.c binding.c$/bridge_stubs.c service.c binding.c detector.c/' \
    -e 's/target_include_directories(bridge PRIVATE /target_include_directories(bridge PRIVATE pan_sdk /' \
    "$probe/compile.sh" >"$work/compile"
printf 'variant\tstart\tmode\tdelay_ms\trequest\twithdraw\tidle\tpreheat\treads\twarnings\tpulse_refusals\n' >"$work/data"
for variant in native control; do
    export variant
    cp "$work/original" test/CMakeLists.txt
    if test "$variant" = control; then
        mv test/pan_sdk "$work/sdk"
        echo '#define CONTROL 1' >test/variant.h
        extra='loss_before loss_after'
    else
        echo '#define CONTROL 0' >test/variant.h
        extra='latched'
    fi
    sed "s/build-bridge/build-$variant/g" "$work/compile" >"$work/run"
    sh "$work/run"
    shasum -a256 --quiet -c "$trial/applied.sha256"
    for start in button profile; do
        for mode in unbound_post mock_present native_default dummy_timer dummy_handles $extra; do
            for delay in 10 20 100; do
                "./build-$variant/bridge" "$start" "$mode" "$delay" >>"$work/data"
            done
        done
    done
done
grep '^trial' "$trial/../panready/results.tsv" >"$work/prior"
sed -n '/loss_/d;s/^control/trial/p' "$work/data" | cmp - "$work/prior"
cmp "$work/data" "$trial/results.tsv"
