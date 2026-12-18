#!/bin/sh
# Run only in isolated copies of the integrated diagnostic.
set -eu
probe=$(cd "$(dirname "$0")" && pwd)
export probe
(cd "$probe"; shasum -a256 --quiet -c results.sha256)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
# Reuse the pinned U231 owner checks, disposable U47 overlay and cleanup.
# shellcheck disable=SC2016
sed -e 's@^study=.*@study="$probe/../input"@' -e '/^for trial in/,$d' "$probe/../input/check.sh" >"$tmp/run"
# shellcheck disable=SC2016
grep -Fqx 'cp main/platform/ui_esp32.c "$work/"' "$tmp/run"
cat >>"$tmp/run" <<'DRIVER'
shasum -a256 --quiet -c "$probe/inputs.sha256"
(
    cd "$work"
    for p in firmware-audit/back input/sample expiry/turn turntime/compact earlyread/cancel readphase/stagger turnguard/release jitterguard/raw liftguard/frame freshstart/demand freshstart/age startwindow/wake startconfirm/confirm; do
        patch -s -F0 -p1 -i "$here/$p.patch"
    done
    shasum -a256 --quiet -c "$here/startconfirm/patched.sha256"
    cp ui_esp32.c U363.c
    patch -s -F0 -p1 -i "$here/lastread/final.patch"
    shasum -a256 --quiet -c "$here/lastread/patched.sha256"
    cp ui_esp32.c U366.c
    patch -s -F0 -p1 -i "$probe/hold.patch"
    cp ui_esp32.c hold.c
    for mode in even cover both; do
        cp hold.c ui_esp32.c
        patch -s -F0 -p1 -i "$probe/$mode.patch"
        cp ui_esp32.c "$mode.c"
    done
    shasum -a256 --quiet -c "$probe/variants.sha256"
)
touch .scratch
for mode in U363 U366 hold even cover both; do
    cp "$work/$mode.c" test/ui_esp32.c
    if test "$mode" = U363; then
        sh "$probe/compile.sh"
    else
        cmake --build build-bridge -j4 --target bridge >build.log 2>&1 || { tail -20 build.log; exit 1; }
    fi
    ./build-bridge/bridge >"$work/$mode.tsv"
    for test in back blower bias; do
        ./build-bridge/bridge "$test" >>"$work/$mode.tsv"
    done
    echo "$mode" >>"$work/observed"
    cat "$work/$mode.tsv" >>"$work/observed"
    cat "$work/$mode.tsv"
done
cmp "$work/observed" "$probe/results.tsv"
DRIVER
sh "$tmp/run" "${1:?original Temper root}"
rustc --edition 2021 -Dwarnings -O "$probe/schedules.rs" -o "$tmp/schedules"
"$tmp/schedules" "$probe/results.tsv" >"$tmp/counts"
cmp "$tmp/counts" "$probe/counts.tsv"
cat "$tmp/counts"
echo 'U381 verified six control replays, timing limits and inhibited power through reset and refusal.'
