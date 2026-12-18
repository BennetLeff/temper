# shellcheck shell=sh
set -eu
: "${work:?}" "${guard:?}" "${checkroot:?}" "${expiry:?}"
cp "$work/base.c" "$work/ui_esp32.c"
compile "$checkroot/boundary.c"
"$work/probe" control stagger
(cd "$work";patch -s -F0 -p1 -i "$checkroot/raw.patch";shasum -a256 --quiet -c "$checkroot/stagger-raw.sha256")
compile "$checkroot/boundary.c"
"$work/probe" fixed stagger
(cd "$work";cp base.c ui_esp32.c;patch -s -F0 -p1 -i "$checkroot/seven.patch";shasum -a256 --quiet -c "$checkroot/seven.sha256")
compile "$checkroot/boundary.c"
"$work/probe" control seven
(cd "$work";patch -s -F0 -p1 -i "$checkroot/raw.patch";shasum -a256 --quiet -c "$checkroot/seven-raw.sha256")
compile "$checkroot/boundary.c"
"$work/probe" fixed seven
sed 's/352,356,361,366,371,375,380,385,390,394/350,357,364,371,378,385,392,399,406,413/;s/t + 6 == at/t + 8 == at/' "$guard/release.c" >"$work/release.c"
compile "$work/release.c"
"$work/probe" guarded >"$work/gestures.tsv"
sed -n '/^profile guarded/,$p' "$guard/results.tsv" | cmp - "$work/gestures.tsv"
echo 'Replayed all 280 guarded gestures at seven-tick intervals.'
sed -e 's/379/377/g;s/380/378/g' "$guard/../earlyread/edge.c" >"$work/edge.c"
compile "$work/edge.c"
"$work/probe" cancel >"$work/edge.tsv"
sed -n '/^mode cancel$/,$p' "$guard/../earlyread/results.tsv" | sed -n '/^release_polls/,$p' | cmp - "$work/edge.tsv"
echo 'Replayed 17 release lengths for Back, Stop and failed GPIO.'
sed -i.bak 's/clock_ms = UINT32_MAX - 80u/clock_ms = UINT32_MAX - 375u/' "$work/transport.inc"
sed -e 's/origin + TMAG5170_POLL_MS/origin + 7u/' -e 's/,80,/,77,/g' -e 's/s_ui.set_ms <= 5/s_ui.set_ms <= 6/' \
    -e 's/{180,77,/{177,77,/' -e 's/{101,100,/{106,105,/g' -e 's/{1001,1000,/{995,994,/g' \
    "$expiry/ages.c" >"$work/ages.c"
compile "$work/ages.c"
"$work/probe"
