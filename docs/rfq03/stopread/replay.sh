# shellcheck shell=sh
set -eu
: "${study_dir:?}" "${group:?}" "${probe:?}" "${work:?}"
sed '/^# Build the same/,$d' "$group/replay.sh" >"$work/base"
# shellcheck disable=SC1091
. "$work/base"
: "${entry:?}"
(
    cd "$work"
    cp ui_esp32.c U404.c
    patch -s -F0 -p1 -i "$study_dir/lock.patch"
    cp ui_esp32.c locked.c
    patch -s -F0 -p1 -i "$study_dir/repeat.patch"
    cp ui_esp32.c dual.c
    shasum -a256 --quiet -c "$study_dir/variants.sha256"
)
# Build each driver in a clean directory with the original CMake options.
export driver
for driver in stop entry; do
    for mode in U404 locked dual; do
        export mode
        cp "$work/original.cmake" test/CMakeLists.txt
        if test "$driver" = stop; then
            # Count lock ownership at every access without changing the field.
            test "$(grep -c 's_ui\.entry_us' "$work/$mode.c")" = 5
            sed 's/s_ui\.entry_us/(*check_entry(\&s_ui.entry_us))/g' "$work/$mode.c" >test/ui_esp32.c
        else
            # Independent handoff regression on the two uninstrumented trials.
            if test "$mode" = U404; then continue; fi
            cp "$work/$mode.c" test/ui_esp32.c
        fi
        dir=build-$driver-$mode
        # shellcheck disable=SC2016
        sed -e 's@^here=.*@here="$probe"@' -e "s@build-bridge@$dir@g" -e '/^cp .*service.c.*test\//a\
sh "$study_dir/prepare.sh"
' "$probe/compile.sh" >"$work/build"
        sh "$work/build"
        if test "$driver" = stop; then
            {
                echo "$mode"
                "./$dir/bridge" transport
                "./$dir/bridge" "$mode"
            } >>"$work/output"
        else
            # Extra transfer precedes Hall. Only two age fields change as the
            # interrupted control resumes before the new transaction on tick 341.
            awk -v mode="$mode" 'BEGIN{FS=OFS="\t"}
                /^guard$/{on=1; next}
                on && mode=="dual" && $1==3 && ($2=="next_gpio" || $2=="seen_stop") {$8-=10}
                on' "$entry/results.tsv" >"$work/expected"
            {
                "./$dir/bridge" transport
                "./$dir/bridge" guard
            } >"$work/handoff"
            cmp "$work/expected" "$work/handoff"
            printf 'entryage matched %s\n' "$mode"
        fi
    done
done
cat "$work/output"
cmp "$work/output" "$study_dir/results.tsv"
