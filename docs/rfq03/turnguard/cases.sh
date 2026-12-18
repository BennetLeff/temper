# shellcheck shell=sh
# Inside the pinned U272 host driver after the U286 patch and before timing.
set -eu
: "${work:?}" "${guard:?}" "${study_root:?}"
cp "$work/ui_esp32.c" "$work/fixed.c"
{
for profile in fixed combined drop guarded; do
    (
        cd "$work"
        cp fixed.c ui_esp32.c
        if test "$profile" != fixed; then
            patch -s -F0 -p1 -i "$study_root/stagger.patch"
            shasum -a256 --quiet -c "$guard/combined.sha256"
        fi
        if test "$profile" = drop || test "$profile" = guarded; then
            patch -s -F0 -p1 -i "$guard/release.patch"
            shasum -a256 --quiet -c "$guard/patched.sha256"
        fi
        if test "$profile" = drop; then
            sed '/^                s_knob[.]ref_deg = s_knob[.]last_deg;$/d' ui_esp32.c >drop.c
            mv drop.c ui_esp32.c
        fi
    )
    compile "$guard/release.c"
    "$work/probe" "$profile"
done
} >"$work/gestures.tsv"
cat "$work/gestures.tsv"
cmp "$work/gestures.tsv" "$guard/results.tsv"
# Keep U285's five faults plus push and lift. Select real staggered Hall frames.
sed 's/for (when=350;when<=395;when+=5) {/for (unsigned j=0; j<10; ++j) {\
                        static const unsigned ticks[] = {352,356,361,366,371,375,380,385,390,394};\
                        when = ticks[j];/' "$guard/../earlyread/probe.c" >"$work/events.c"
sed -n '/^mode cancel$/,/^release_polls/{ /^release_polls/!p; }' "$guard/../earlyread/results.tsv" >"$work/events.expected"
cp "$work/ui_esp32.c" "$work/guarded.c"
(cd "$work";cp fixed.c ui_esp32.c;patch -s -F0 -p1 -i "$study_root/stagger.patch";shasum -a256 --quiet -c "$guard/combined.sha256")
compile "$work/events.c"
"$work/probe" cancel >"$work/combined.tsv"
cmp "$work/combined.tsv" "$work/events.expected"
cp "$work/guarded.c" "$work/ui_esp32.c"
# U285 used 15.937 degrees after the push, below the 16 degree threshold
# when the release angle is the origin. Keep that read as a negative control,
# then continue the turn to 17.914 degrees and require one fresh command.
sed '/if (t == 700) recovered += request();/c\
    if (event == PUSH \&\& motion) {\
        if (t == 700) {\
            assert(!request());\
            m.x = dir == 1 ? 11500 : 800;\
            m.y = dir == 1 ? 800 : 11500;\
        }\
        if (t == 715) { recovered += request(); assert(!request()); }\
    } else if (t == 700) recovered += request();
s/run_task(701,inject);/run_task(716,inject);/' "$work/events.c" >"$work/reanchor.c"
compile "$work/reanchor.c"
"$work/probe" cancel >"$work/cancel.tsv"
# Tick 380 is a Hall frame for both schedules.
compile "$guard/../earlyread/edge.c"
"$work/probe" cancel >>"$work/cancel.tsv"
sed -n '/^mode cancel$/,$p' "$guard/../earlyread/results.tsv" | cmp - "$work/cancel.tsv"
echo 'U300 verified cancellation, the post-push turn threshold and all 17 release counts.'
cp "$work/fixed.c" "$work/ui_esp32.c"
