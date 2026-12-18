# shellcheck shell=sh
set -eu
: "${fault:?}" "${work:?}" "${probe:?}" "${pan:?}"
grep -v '  main/state_handlers.c$' "$pan/inputs.sha256" | shasum -a256 --quiet -c -
cp test/CMakeLists.txt "$work/orig.cmake"
# Use U399's SDK doubles and actual legacy detector implementation.
# shellcheck disable=SC2016
sed -e 's@^here=.*@here="$probe"@' -e '/^sed -i.bak .*add_dependencies/i\
sh "$fault/prepare.sh"
' -e 's/bridge_stubs.c service.c binding.c$/bridge_stubs.c service.c binding.c detector.c/' \
  -e 's/target_include_directories(bridge PRIVATE /target_include_directories(bridge PRIVATE pan_sdk /' \
  "$probe/compile.sh" >"$work/compile"
printf 'mode\tstate\tinput\tspan\tfirst_bad\tbad_reads\tnonzero_during_loss\tfirst_zero\tno_pan\tpreheat_after_loss\tend\n' >"$work/out"
for variant in base trial; do
    cp "$work/orig.cmake" test/CMakeLists.txt
    if test "$variant" = trial; then
        mv test/pan_sdk "$work/base-sdk"
        patch -s -F0 -p1 -i "$fault/unavailable.patch"
        shasum -a256 --quiet -c "$fault/patched.sha256"
        echo '#define TRIAL 1' >test/variant.h
    else
        echo '#define TRIAL 0' >test/variant.h
    fi
    sed "s/build-bridge/build-$variant/g" "$work/compile" >"$work/run"
    sh "$work/run"
    for input in absent timer capture refused; do
        for stage in first third preheat heating no_pan; do
            for width in 1 10 11; do
                "./build-$variant/bridge" "$input" "$stage" "$width" >>"$work/out"
            done
        done
    done
    "./build-$variant/bridge" timer first 501 >>"$work/out"
    "./build-$variant/bridge" post first 1 >>"$work/out"
done
cmp "$work/out" "$fault/results.tsv"
