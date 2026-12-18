# shellcheck shell=sh
set -eu
: "${loop:?}" "${phase:?}" "${work:?}"
shasum -a256 --quiet -c "$loop/../panpath/inputs.sha256"
shasum -a256 --quiet -c "$loop/../blowerretry/base.sha256"
patch -s -F0 -p1 -i "$loop/../blowerretry/deny.patch"
shasum -a256 --quiet -c "$loop/../blowerretry/fixed.sha256"
# Retain the C1 runtime harness and its actual sensor and loop implementations.
# Replace the test runner only in this private replay. The IDF build keeps
# the unmodified host suite, including its C1 and transition tests.
cat "$loop/driver.inc" >>test/test_c1_runtime.c
sed -i.bak '/^int main(/,$d' test/test_main_c1_runtime.c
sed -i.bak -e 's/^pan_status_t detect_pan_presence(/pan_status_t mock_presence(/' \
    -e 's/^float get_pan_impedance(/float mock_impedance(/' \
    -e '/^void power_set_level(uint8_t level) {/a\
    extern void observe_level(uint8_t); observe_level(level);
' test/state_machine_stubs.c
sed '/^extern pan_status_t mock_presence/,$d' "$loop/../panpath/detector.c" >test/detector.c
cat "$loop/../panfault/inject.inc" >>test/detector.c
cat >>test/detector.c <<'END'
bool power_service_pan_pulse(uint32_t duration_us)
{
    (void)duration_us;
    return false;
}
END
mkdir -p test/pan_sdk/driver test/pan_sdk/freertos
for h in driver/mcpwm_prelude esp_timer esp_rom_sys freertos/FreeRTOS freertos/task esp_log; do
    touch "test/pan_sdk/$h.h"
done
# This sandbox omits the historical prototype tree. Configure the C1 executable
# without its unrelated sibling PWM executable, which lives outside firmware.
sed -i.bak "/test_prototype_pwm/d" test/CMakeLists.txt
cat >>test/CMakeLists.txt <<'END'
target_sources(test_c1_runtime_only PRIVATE detector.c)
target_include_directories(test_c1_runtime_only PRIVATE pan_sdk)
END
printf 'variant\tstate\tinput\tphase_ms\tspan\tbefore_pct\treads\tnonzero_calls\tzero_tick\tloop_off_tick\theld_ticks\tend\n' >"$work/data"
for variant in prior trial; do
    if test "$variant" = trial; then
        sh "$phase/apply.sh"
        echo '#define TRIAL 1' >test/variant.h
    else
        echo '#define TRIAL 0' >test/variant.h
    fi
    dir=build-$variant
    cmake -S test -B "$dir" -DCMAKE_C_FLAGS="-fsanitize=address,undefined -fno-sanitize-recover=all -fno-omit-frame-pointer -UNDEBUG" >build.log 2>&1 || { tail -20 build.log;exit 1; }
    cmake --build "$dir" -j4 --target test_c1_runtime_only >>build.log 2>&1 || { tail -30 build.log;exit 1; }
    for stage in preheat heating;do
        for source in absent timer capture refused;do
            for offset in 0 10;do
                for span in 1 10 11;do
                    "./$dir/test_c1_runtime_only" "$stage" "$source" "$offset" "$span" >>"$work/data"
                done
            done
        done
    done
done
cmp "$work/data" "$loop/results.tsv"
# Valid absence must keep its behavior. Compare all columns except the variant.
for variant in prior trial; do
    awk -F '\t' -v mode="$variant" '$1==mode && $3=="absent" {$1="";print}' "$work/data" >"$work/$variant"
    test "$(wc -l <"$work/$variant")" -eq 12
done
cmp "$work/prior" "$work/trial"
