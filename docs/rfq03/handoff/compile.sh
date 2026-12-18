#!/bin/sh
set -eu
here=$(cd "$(dirname "$0")" && pwd)
test -f .scratch
sed -e 's/^int main(void)$/int transport_tests(void)/' \
    -e 's/uint8_t addr = p\[1\];/& if (p[0] == 0x41) event(addr);/' \
    -e "s/^#define xSemaphoreGive.*/#define xSemaphoreGive(b) (assert((b)==1 \&\& mutex==1), --mutex, 1)/" \
    -e 's|"../main/platform/ui_esp32.c"|"ui_esp32.c"|' \
    -e '/^const char \*state_machine_get_fault_string/d' \
    -e 's/(assert((b) \&\& !mutex/(assert((b)==1 \&\& !mutex/' \
    test/test_ui_transport.c >test/bridge.inc
# Reuse only the original fake HAL and its delay hook.
sed -n '1,/^static n21_config_t commissioned_cfg/{ /^static n21_config_t commissioned_cfg/!p; }
    /^static void f_delay(void .*us)$/,/^}/p' test/test_n21_binding.c >test/binding.inc
cp "$here/binding.c" "$here/bridge.c" "$here/service.c" test/
# Keep the existing state test doubles for clocks and the power request.
# Link the full UI implementation instead of its button/display doubles.
sed -E 's/^((void|bool) (pwm_|power_enable|button_|buzzer_|led_set_|display_))/\2 stub_\3/;s/^uint32_t get_time_ms/uint32_t stub_get_time_ms/;s/^bool thermal_blower_start_permitted/bool simulated_blower/;s/^bool test_pwm_generation/bool mock_pwm/;s/^void power_set_level\(/void mock_request(/' test/state_machine_stubs.c >test/bridge_stubs.c
sed -i.bak '/^add_dependencies(test_state_machine_only /q' test/CMakeLists.txt
cat >>test/CMakeLists.txt <<'CM'
get_target_property(sources test_state_machine_only SOURCES)
list(FILTER sources EXCLUDE REGEX "/(test_[^/]*|state_machine_stubs|unity)[.]c$")
add_executable(bridge ${sources} bridge.c bridge_stubs.c service.c binding.c
  ../components/power/n21_signal.c ../components/power/n21_binding.c ../components/power/input_limits.c
  ../components/power/blower_aux.c ../components/power/line_zc.c ../components/power/tank_freq.c
  ../components/power/fullbridge_adapter.c ../components/power/burst_scheduler.c
  ../components/platform/ui_qual.c ../components/platform/platform_logic.c
  ../components/sensors/tmag5170.c ../components/sensors/knob.c ../components/sensors/tmp122.c)
target_include_directories(bridge PRIVATE ${INCLUDE_DIRS} . ../components/platform/include ../main/platform ../components/sensors/include ../components/power/include)
set_property(TARGET bridge PROPERTY C_STANDARD 11)
target_link_libraries(bridge m)
add_dependencies(bridge gen_config gen_fault_list gen_transition_table)
CM
cmake -S test -B build-bridge -DCMAKE_C_FLAGS="-fsanitize=address,undefined -fno-sanitize-recover=all -fno-omit-frame-pointer -UNDEBUG" >setup.log 2>&1 || { tail -12 setup.log;exit 1; }
cmake --build build-bridge -j4 --target bridge >build.log 2>&1 || { tail -28 build.log;exit 1; }
