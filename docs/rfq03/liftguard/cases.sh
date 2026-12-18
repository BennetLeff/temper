# shellcheck shell=sh
set -eu
: "${work:?}" "${checkroot:?}" "${lift:?}" "${study_root:?}"
(cd "$work";patch -s -F0 -p1 -i "$checkroot/raw.patch";shasum -a256 --quiet -c "$checkroot/stagger-raw.sha256")
cp "$work/ui_esp32.c" "$work/base.c"
for profile in base grace frame;do
    if test "$profile" != base; then
        (
          cd "$work"
          cp base.c ui_esp32.c
          patch -s -F0 -p1 -i "$lift/frame.patch"
          shasum -a256 --quiet -c "$lift/patched.sha256"
          if test "$profile" = grace; then
              patch -s -F0 -p1 -i "$lift/grace.patch"
              shasum -a256 --quiet -c "$lift/grace.sha256"
          fi
        )
    fi
    sed '/bool released = controls_ok/i\
        window(false, knob_polled, temp_polled);
    /if (!screen) {/i\
        window(true, knob_polled, temp_polled);
    ' "$work/ui_esp32.c" >"$work/timed.c"
    sed 's|"ui_esp32.c"|"timed.c"|' "$work/transport.inc" >"$work/timed.inc"
    sed -e 's/920 + offset/870 + offset/' -e '/^int main(/,$d' \
        -e '/^static bool hall_at/a\
static unsigned max_age; static bool align_phase;\
static bool occupied(unsigned i)\
{\
    if (duration[i] >= time_us) return true;\
    if (action != START || max_age > 1) return false;\
    return !hall_at[i] \&\& (max_age == 0 || !hall_at[i - 1]);\
}
' -e 's/if (duration\[i\] >= time_us) {/if (align_phase ? hall_at[i] : occupied(i)) {/' "$study_root/replay.c" >"$work/probe.c"
    grep -Fq 'if (align_phase ? hall_at[i] : occupied(i)) {' "$work/probe.c"
    cat "$lift/sweep.c" >>"$work/probe.c"
    compile "$lift/boundary.c"
    "$work/probe" "$profile"
    compile "$work/probe.c"
    "$work/probe" "$profile"
done
. "$lift/errors.sh"
compile "$lift/subtick.c"
"$work/probe"
