# shellcheck shell=sh
set -eu
: "${work:?}" "${latest:?}" "${confirm:?}" "${wake:?}"
# Assemble U363 with the original fixture before applying either new variant.
sed '/^\. .*assemble.sh/,$d' "$confirm/cases.sh" >"$work/control.sh"
# shellcheck disable=SC1091
. "$work/control.sh"
sed '/^shasum .*transport.sha256/,$d' "$work/assemble.sh" >"$work/prepare.sh"
# shellcheck disable=SC1091
. "$work/prepare.sh"
cp "$work/ui_esp32.c" "$work/parent.c"
sed '1,/^shasum .*transport.sha256/{ /^shasum .*transport.sha256/!d; }' "$work/assemble.sh" >"$work/variant.sh"
for variant in control order final;do
    echo "$variant"
    (cd "$work";cp parent.c ui_esp32.c
        if test "$variant" = control;then
            shasum -a256 --quiet -c "$confirm/patched.sha256"
        else
            if test "$variant" = order;then hash=order;else hash=patched;fi
            patch -s -F0 -p1 -i "$latest/$variant.patch"
            shasum -a256 --quiet -c "$latest/$hash.sha256"
        fi)
    # Unmodified transport followed by the same two-thread delivery fixture.
    # shellcheck disable=SC1091
    . "$work/variant.sh"
    # shellcheck disable=SC1091
    . "$latest/adapt.sh"
done
