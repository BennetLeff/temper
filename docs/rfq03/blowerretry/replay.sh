# shellcheck shell=sh
set -eu
: "${age:?}" "${probe:?}" "${work:?}"
touch .scratch
cp "$work/U366.c" test/ui_esp32.c
shasum -a256 --quiet -c "$age/base.sha256"
# Keep the U381 UI transport, mock power recorder and real unbound service.
# shellcheck disable=SC2016
sed -e 's@^here=.*@here="$probe"@' -e '/^sed .*state_machine_stubs.c.*bridge_stubs.c/a\
cp "$age/retry.c" test/bridge.c\
echo "void set_pan(bool p) { mock_sm_set_pan_status(p ? PAN_PRESENT : PAN_ABSENT); }" >>test/bridge_stubs.c
' "$probe/compile.sh" >"$work/compile.sh"
sh "$work/compile.sh"
./build-bridge/bridge base >"$work/run.tsv"
patch -s -F0 -p1 -i "$age/deny.patch"
shasum -a256 --quiet -c "$age/fixed.sha256"
# Never reuse a pre-patch object, even on a same-second edit.
sed -n '/^cmake -S test /,$p' "$work/compile.sh" | sed 's/build-bridge/build-fixed/g' >"$work/rebuild.sh"
sh -e "$work/rebuild.sh"
grep -Fq "state_handlers.c.o" build.log
./build-fixed/bridge fixed >>"$work/run.tsv"
cat "$work/run.tsv"
cmp "$work/run.tsv" "$age/results.tsv"
