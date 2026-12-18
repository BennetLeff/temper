# shellcheck shell=sh
set -eu
: "${age:?}" "${probe:?}" "${work:?}"
(
    cd "$work"
    patch -s -F0 -p1 -i "$age/guard.patch"
    cp ui_esp32.c guard.c
    patch -s -F0 -p1 -i "$age/age.patch"
    cp ui_esp32.c age.c
    shasum -a256 --quiet -c "$age/variants.sha256"
)
touch .scratch
# Reuse the same source list, unbound service and sanitizer settings as U381.
# shellcheck disable=SC2016
sed -e 's@^here=.*@here="$probe"@' -e '/^cp .*service.c.*test\//a\
sh "$age/prepare.sh"
' "$probe/compile.sh" >"$work/compile.sh"
for mode in U366 guard age; do
    cp "$work/$mode.c" test/ui_esp32.c
    if test "$mode" = U366; then
        sh "$work/compile.sh"
    else
        cmake --build build-bridge -j4 --target bridge >build.log 2>&1 || { tail -20 build.log; exit 1; }
    fi
    {
        echo "$mode"
        ./build-bridge/bridge transport
        ./build-bridge/bridge "$mode"
    } >>"$work/observed"
done
cat "$work/observed"
cmp "$work/observed" "$age/results.tsv"
