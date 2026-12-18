# shellcheck shell=sh
set -eu
: "${study_dir:?}" "${work:?}" "${probe:?}"
parent="$study_dir/../panreturn"
export parent
sed '/^# Keep the real classifier/,$d' "$parent/replay.sh" >"$work/prepare"
# shellcheck disable=SC1091
. "$work/prepare"
sed -i.bak '/^void state_no_pan_update/,/^}/s/[[:blank:]]*$//' main/state_handlers.c
patch -s -F0 -p1 -i "$parent/replacement.patch"
shasum -a256 --quiet -c "$parent/patched.sha256"
cp main/state_handlers.c "$work/previous.c"
sed -i.bak '/Calculate relative impedance/,/return analyze_edges(detected_edges);/s/[[:blank:]]*$//' components/control/pan_detect.c
patch -s -F0 -p1 -i "$study_dir/producer.patch"
shasum -a256 --quiet -c "$study_dir/modified.sha256"
cp main/state_handlers.c "$work/trial.c"
printf 'handler\tphase\tinjection\treads\tfirst_zero\tentered_preheat\treplaced\tstate\n' >"$work/output"
export variant
for variant in previous trial control; do
    if test "$variant" = previous; then
        cp "$work/previous.c" main/state_handlers.c
    else
        cp "$work/trial.c" main/state_handlers.c
    fi
    cp "$work/original.cmake" test/CMakeLists.txt
    if test "$variant" != previous; then
        mv test/pan_sdk "$work/sdk-$variant"
        shasum -a256 --quiet -c "$study_dir/modified.sha256"
        echo '#define TRIAL 1' >test/variant.h
    else
        shasum -a256 --quiet -c "$parent/patched.sha256"
        echo '#define TRIAL 0' >test/variant.h
    fi
    # shellcheck disable=SC2016
    sed -e 's@^here=.*@here="$probe"@' -e '/^sed -i.bak .*add_dependencies/i\
sh "$study_dir/prepare.sh"
' -e 's/bridge_stubs.c service.c binding.c$/bridge_stubs.c service.c binding.c detector.c/' \
      -e 's/target_include_directories(bridge PRIVATE /target_include_directories(bridge PRIVATE pan_sdk /' \
      -e "s/build-bridge/build-$variant/g" "$probe/compile.sh" >"$work/build"
    sh "$work/build"
    if test "$variant" = control; then
        grep "^trial[[:space:]]" "$parent/results.tsv" >"$work/retained"
        test "$(wc -l <"$work/retained")" -eq 45
        sh "$parent/cases.sh" "./build-$variant/bridge" >"$work/controls"
        cmp "$work/controls" "$work/retained"
        continue
    fi
    for phase in initial replacement; do
        for fault_name in fresh duplicate rewind gap old future missing delayed boundary disagreement invalid refused same_raw; do
            "./build-$variant/bridge" "$phase" "$fault_name" >>"$work/output"
        done
    done
done
cmp "$work/output" "$study_dir/results.tsv"
