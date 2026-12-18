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
    patch -s -F0 -p1 -i "$study_dir/../stopread/lock.patch"
    cp ui_esp32.c locked.c
    patch -s -F0 -p1 -i "$study_dir/../stopread/repeat.patch"
    cp ui_esp32.c dual.c
    shasum -a256 --quiet -c "$study_dir/../stopread/variants.sha256"
)
(
    cd "$work"
    patch -s -F0 -p1 -i "$study_dir/capture.patch"
    cp ui_esp32.c capture.c
    shasum -a256 --quiet -c "$study_dir/variant.sha256"
)
export driver=stop mode=dual
for variant in dual capture; do
    cp "$work/original.cmake" test/CMakeLists.txt
    cp "$work/$variant.c" test/ui_esp32.c
    # shellcheck disable=SC2016
    sed -e 's@^here=.*@here="$probe"@' -e "s@build-bridge@build-$variant@g" -e '/^cp .*service.c.*test\//a\
sh "$study_dir/prepare.sh"
' "$probe/compile.sh" >"$work/build"
    sh "$work/build"
    {
        echo "$variant"
        "./build-$variant/bridge" transport
        "./build-$variant/bridge" "$variant"
    } >>"$work/output"
done
cat "$work/output"
cmp "$work/output" "$study_dir/results.tsv"
