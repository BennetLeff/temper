# shellcheck shell=sh
set -eu
: "${group:?}" "${age:?}" "${probe:?}" "${work:?}"
export entry="$group/../entryage" retry="$group/../blowerretry" pan="$group/../panpath"
export age
touch .scratch
cp main/state_handlers.c "$work/state_handlers.c"
(
    cd "$work"
    patch -s -F0 -p1 -i "$age/guard.patch"
    cp ui_esp32.c guard.c
    grep '  guard.c$' "$age/variants.sha256" | shasum -a256 --quiet -c -
    patch -s -F0 -p1 -i "$entry/entry.patch"
    grep '  state_handlers.c$' "$entry/patched.sha256" | shasum -a256 --quiet -c -
    mkdir main
    cp state_handlers.c main/
    patch -s -F0 -p1 -i "$retry/deny.patch"
    shasum -a256 --quiet -c "$group/patched.sha256"
)
cp "$work/ui_esp32.c" test/
cp "$work/main/state_handlers.c" main/
cp test/CMakeLists.txt "$work/original.cmake"
shasum -a256 test/ui_esp32.c main/state_handlers.c >"$work/identity"
# Build the same sources with each of the four existing test drivers.
for driver in stop entry retry pan; do
    cp "$work/original.cmake" test/CMakeLists.txt
    export driver
    # shellcheck disable=SC2016
    sed -e 's@^here=.*@here="$probe"@' -e '/^sed -i.bak .*add_dependencies/i\
sh "$group/prepare.sh"
' "$probe/compile.sh" >"$work/build"
    if test "$driver" = pan; then
        sed -i.bak -e 's/bridge_stubs.c service.c binding.c$/bridge_stubs.c service.c binding.c detector.c/' \
            -e 's/target_include_directories(bridge PRIVATE /target_include_directories(bridge PRIVATE pan_sdk /' "$work/build"
    fi
    sh "$work/build"
    case "$driver" in
        stop|entry)
            if test "$driver" = stop; then source_dir=$age; else source_dir=$entry; fi
            awk '/^guard$/{on=1;next} /^age$/{exit} on' "$source_dir/results.tsv" >"$work/reference"
            ./build-bridge/bridge transport >"$work/output"
            ./build-bridge/bridge guard >>"$work/output";;
        retry)
            grep '^fixed[[:space:]]' "$retry/results.tsv" >"$work/reference"
            ./build-bridge/bridge fixed >"$work/output";;
        pan)
            tail -n +2 "$pan/results.tsv" >"$work/reference"
            for mode in unbound_post mock_present native_default dummy_timer dummy_handles; do
                ./build-bridge/bridge "$mode"
            done >"$work/output";;
        *) exit 1;;
    esac
    shasum -a256 --quiet -c "$work/identity"
    test -s "$work/reference"
    cmp "$work/reference" "$work/output"
    printf '%s\t%s\n' "$driver" "$(wc -l <"$work/output" | tr -d ' ')"
done
