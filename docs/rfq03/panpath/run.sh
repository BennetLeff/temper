# shellcheck shell=sh
set -eu
: "${work:?}" "${probe:?}" "${pan:?}"
shasum -a256 --quiet -c "$pan/inputs.sha256"
touch .scratch
cp "$work/U366.c" test/ui_esp32.c
# shellcheck disable=SC2016
sed -e 's@^here=.*@here="$probe"@' -e '/^sed -i.bak .*add_dependencies/i\
sh "$pan/prepare.sh"
' -e 's/bridge_stubs.c service.c binding.c$/bridge_stubs.c service.c binding.c detector.c/' \
    -e 's/target_include_directories(bridge PRIVATE /target_include_directories(bridge PRIVATE pan_sdk /' \
    "$probe/compile.sh" >"$work/compile.sh"
sh "$work/compile.sh"
{
printf 'case\trequest\tpreheat\twithdraw\tidle\tchecks\twarnings\tpulse_refusals\n'
for mode in unbound_post mock_present native_default dummy_timer dummy_handles; do
    ./build-bridge/bridge "$mode"
done
} >"$work/host.tsv"
cmp "$work/host.tsv" "$pan/results.tsv"
cat "$work/host.tsv"
if test "${target-}" = --target; then
    cp "$work/U366.c" main/platform/ui_esp32.c
    (cd main/platform; shasum -a256 --quiet -c "$pan/../lastread/patched.sha256")
    TMPDIR="$work" bash tools/home-lab/verify-images.sh
    export work
    (cd "$work"/temper-images.*/INHIBITED; sh "$pan/inspect.sh") >"$work/target.tsv"
    cmp "$work/target.tsv" "$pan/target.tsv"
    cat "$work/target.tsv"
    echo 'Rebuilt and matched U373, including the ELF call sites and discarded sections.'
fi
