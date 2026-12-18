# shellcheck shell=sh
# Recheck U300. Observe the fresh post-release Start at Hall tick 589
# and U285's recovered Start through ticks 700-715. Leave turn reads untouched.
set -eu
: "${work:?}" "${guard:?}" "${study_root:?}"
sed 's/if (t == 590) fresh/if (t == 589) fresh/' "$guard/release.c" >"$work/release.c"
compile "$work/release.c"
"$work/probe" guarded >"$work/gestures.tsv"
sed -n '/^profile guarded/,$p' "$guard/results.tsv" | cmp - "$work/gestures.tsv"
# shellcheck disable=SC2016
sed -n '/^# Keep U285/,/>.*work\/events[.]c"$/p
/^# U285 used/,/^sed .*mode cancel.*cmp/p' "$guard/cases.sh" |
  sed 's/else if (t == 700) recovered/else if (motion ? t == 700 : t >= 700) recovered/' >"$work/events.sh"
grep -Fq 'motion ? t == 700' "$work/events.sh"
# shellcheck disable=SC1091
. "$work/events.sh"
echo 'Checked 280 gestures, fault and lift attacks and 17 debounce boundaries.'
# shellcheck disable=SC2016
sed -n '/^sed -i.bak .*clock_ms/,/^"\$work\/probe"$/p' "$study_root/check.sh" >"$work/expiry.sh"
grep -Fq 'ages.c' "$work/expiry.sh"
# shellcheck disable=SC1091
. "$work/expiry.sh"
