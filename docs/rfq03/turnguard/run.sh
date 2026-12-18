#!/bin/sh
set -eu
guard=$(cd "$(dirname "$0")" && pwd)
export guard
(cd "$guard/../earlyread";shasum -a256 --quiet -c results.sha256)
tmp=$(mktemp)
trap 'rm -f "$tmp"' EXIT
# Keep U272 scheduling and age checks. Apply cancellation in both arms,
# and the push-release trial only to the staggered arm.
# shellcheck disable=SC2016
sed -e 's@^study_root=.*@study_root="$guard/../readphase"@' \
    -e '/^shasum .*phasefit\/rates/i\
(cd "$work";patch -s -F0 -p1 -i "$guard/../earlyread/cancel.patch";shasum -a256 --quiet -c "$guard/../earlyread/patched.sha256")\
. "$guard/cases.sh"
' -e '/^        (cd .*stagger[.]patch/c\
        (cd "$work";patch -s -F0 -p1 -i "$study_root/stagger.patch";shasum -a256 --quiet -c "$guard/combined.sha256";patch -s -F0 -p1 -i "$guard/release.patch";shasum -a256 --quiet -c "$guard/patched.sha256")
' -e '/^echo "READPHASE_/d' "$guard/../readphase/check.sh" >"$tmp"
grep -Fq 'cases.sh' "$tmp"
grep -Fq 'release.patch' "$tmp"
sh "$tmp" "${1:?original root}"
echo 'U301 verified push-release reanchoring, staggered polling and all prior guards.'
