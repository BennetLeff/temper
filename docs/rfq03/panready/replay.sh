# shellcheck shell=sh
set -eu
: "${trial:?}" "${phase:?}" "${work:?}" "${probe:?}" "${pan:?}"
shasum -a256 --quiet -c "$pan/inputs.sha256" "$trial/../blowerretry/base.sha256"
patch -s -F0 -p1 -i "$trial/../blowerretry/deny.patch"
sh "$phase/apply.sh"
cp test/CMakeLists.txt "$work/original"
cp "$work/U366.c" test/ui_esp32.c
touch .scratch
# shellcheck disable=SC2016
sed -e 's@^here=.*@here="$probe"@' -e '/^sed -i.bak .*add_dependencies/i\
sh "$pan/prepare.sh"\
cp "$trial/bridge.c" test/\
sed -i.bak "s/if (mode >= 3)/if (mode == 1 || mode >= 3)/;s/if (mode == 4) assert(pan_detect_init/if (mode == 1 || mode == 4) assert(pan_detect_init/;s/assert(result == PAN_ABSENT)/assert(result == PAN_UNAVAILABLE)/" test/detector.c
' -e 's/bridge_stubs.c service.c binding.c$/bridge_stubs.c service.c binding.c detector.c/' \
    -e 's/target_include_directories(bridge PRIVATE /target_include_directories(bridge PRIVATE pan_sdk /' \
    "$probe/compile.sh" >"$work/compile"
printf 'variant\tstart\tmode\tdelay_ms\trequest\twithdraw\tidle\tpreheat\treads\twarnings\tpulse_refusals\n' >"$work/data"
for variant in prior guarded; do
    cp "$work/original" test/CMakeLists.txt
    if test "$variant" = guarded; then
        mv test/pan_sdk "$work/sdk"
        patch -s -F0 -p1 -i "$trial/ready.patch"
        shasum -a256 --quiet -c "$trial/applied.sha256"
        echo '#define GUARDED 1' >test/variant.h
    else
        echo '#define GUARDED 0' >test/variant.h
    fi
    sed "s/build-bridge/build-$variant/g" "$work/compile" >"$work/run"
    sh "$work/run"
    for start in button profile; do
        for mode in unbound_post mock_present native_default dummy_timer dummy_handles; do
            for delay in 10 20 100; do
                "./build-$variant/bridge" "$start" "$mode" "$delay" >>"$work/data"
            done
        done
    done
done
cmp "$work/data" "$trial/results.tsv"
