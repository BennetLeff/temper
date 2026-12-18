# shellcheck shell=sh
set -eu
: "${study_dir:?}" "${group:?}" "${fault:?}" "${work:?}" "${probe:?}"
sed '/^# Build the same/,$d' "$group/replay.sh" >"$work/base"
# shellcheck disable=SC1091
. "$work/base"
: "${pan:?}"
grep -v '  main/state_handlers.c$' "$pan/inputs.sha256" | shasum -a256 --quiet -c -
patch -s -F0 -p1 -i "$fault/unavailable.patch"
shasum -a256 --quiet -c "$fault/patched.sha256"
(
    cd "$work"
    patch -s -F0 -p1 -i "$study_dir/../stopread/lock.patch"
    cp ui_esp32.c locked.c
    grep '  locked.c$' "$study_dir/../stopread/variants.sha256" | shasum -a256 --quiet -c -
)
cp "$work/locked.c" test/ui_esp32.c
# Keep the real classifier and the unbound service. Substitute only the
# detector input stream so that valid edge counts can reach the handlers.
printf 'variant\tinitial\treplacement\tage_ms\tpattern\tthird_delay_ms\treads\tresumed_ms\tstate\n' >"$work/output"
for variant in prior trial; do
    cp "$work/original.cmake" test/CMakeLists.txt
    if test "$variant" = trial; then
        mv test/pan_sdk "$work/sdk"
        # Strip spaces on blank lines only in the copied replacement handler.
        sed -i.bak '/^void state_no_pan_update/,/^}/s/[[:blank:]]*$//' main/state_handlers.c
        patch -s -F0 -p1 -i "$study_dir/replacement.patch"
        shasum -a256 --quiet -c "$study_dir/patched.sha256"
        echo '#define TRIAL 1' >test/variant.h
    else
        echo '#define TRIAL 0' >test/variant.h
    fi
    # shellcheck disable=SC2016
    sed -e 's@^here=.*@here="$probe"@' -e '/^sed -i.bak .*add_dependencies/i\
sh "$study_dir/prepare.sh"
' -e 's/bridge_stubs.c service.c binding.c$/bridge_stubs.c service.c binding.c detector.c/' \
      -e 's/target_include_directories(bridge PRIVATE /target_include_directories(bridge PRIVATE pan_sdk /' \
      -e "s/build-bridge/build-$variant/g" "$probe/compile.sh" >"$work/build"
    sh "$work/build"
    sh "$study_dir/cases.sh" "./build-$variant/bridge" >>"$work/output"
done
cmp "$work/output" "$study_dir/results.tsv"
