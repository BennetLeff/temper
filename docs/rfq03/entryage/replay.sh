# shellcheck shell=sh
set -eu
: "${entry:?}" "${probe:?}" "${work:?}"
cp main/state_handlers.c "$work/state_handlers.c"
(
    cd "$work"
    patch -s -F0 -p1 -i "$entry/entry.patch"
    shasum -a256 --quiet -c "$entry/patched.sha256"
)
touch .scratch
# Keep the U381 compiler flags, unbound service and binding.
# shellcheck disable=SC2016
sed -e 's@^here=.*@here="$probe"@' -e '/^cp .*service.c.*test\//a\
awk "/^enum test {/{exit} {print}" test/bridge.c >test/base.inc\
cp "$entry/bridge.c" test/
' "$probe/compile.sh" >"$work/compile.sh"
for mode in U366 guard; do
    if test "$mode" = U366; then
        cp "$work/U366.c" test/ui_esp32.c
        echo "#define CHECK_CONSUMED() ((void)0)" >test/variant.h
        sh "$work/compile.sh"
    else
        cp "$work/ui_esp32.c" test/
        cp "$work/state_handlers.c" main/
        echo "#define CHECK_CONSUMED() assert(!platform_ui_take_start_entry())" >test/variant.h
        cmake --build build-bridge -j4 --target bridge >build.log 2>&1 || { tail -20 build.log; exit 1; }
    fi
    {
        echo "$mode"
        ./build-bridge/bridge transport
        ./build-bridge/bridge "$mode"
    } >>"$work/observed"
done
cat "$work/observed"
cmp "$work/observed" "$entry/results.tsv"
