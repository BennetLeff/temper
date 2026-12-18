# shellcheck shell=sh
set -eu
: "${work:?}" "${checkroot:?}" "${soon:?}" "${wake:?}" "${confirm:?}"
(cd "$wake"; shasum -a256 --quiet -c results.sha256)
# shellcheck disable=SC2016
sed -e '/^# Reproduce the immediate/,/^cat .*control.tsv/d' \
    -e '/^shasum .*transport.sha256/i\
(cd "$work";patch -s -F0 -p1 -i "$confirm/confirm.patch";shasum -a256 --quiet -c "$confirm/patched.sha256")
' -e '/^compile .*wake\/probe.c/,$d' "$wake/cases.sh" >"$work/assemble.sh"
# shellcheck disable=SC1091
. "$work/assemble.sh"
# shellcheck disable=SC1091
. "$confirm/adapt.sh"
