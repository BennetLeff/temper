# shellcheck shell=sh
set -eu
: "${work:?}" "${checkroot:?}" "${study_root:?}"
cp "$work/ui_esp32.c" "$work/base.c"
for profile in stagger six seven;do
    if test "$profile" != stagger;then
       (cd "$work";cp base.c ui_esp32.c;patch -s -F0 -p1 -i "$checkroot/$profile.patch"
        shasum -a256 --quiet -c "$checkroot/$profile.sha256")
    fi
    if test "$profile" = seven; then
        (cd "$work";patch -s -F0 -p1 -i "$checkroot/raw.patch"; shasum -a256 --quiet -c "$checkroot/seven-raw.sha256")
    fi
    sed '/bool released = controls_ok/i\
        window(false, knob_polled, temp_polled);
    /if (!screen) {/i\
        window(true, knob_polled, temp_polled);
    ' "$work/ui_esp32.c" >"$work/timed.c"
    sed 's|"ui_esp32.c"|"timed.c"|' "$work/transport.inc" >"$work/timed.inc"
    sed -e '/assert(t - previous/c\
                assert(stagger ? (t-previous == 4 || t-previous == 5) : (t-previous >= 5 \&\& t-previous <= 7));
' -e 's/920 + offset/870 + offset/' -e '/^int main(/,$d' "$study_root/replay.c" >"$work/probe.c"
    cat "$checkroot/timing.c" >>"$work/probe.c"
    compile "$work/probe.c"
    "$work/probe" "$profile"
done
. "$checkroot/guards.sh"
