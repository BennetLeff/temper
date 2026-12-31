# ============================================================================
# Temper Firmware Test Build
# ============================================================================
# Host-based unit testing using Unity test framework
# 
# Build:   cmake -B build && cmake --build build
# Run:     ./build/test_runner
# Clean:   rm -rf build
# ============================================================================

cmake_minimum_required(VERSION 3.16)
project(temper_tests C)

set(CMAKE_C_STANDARD 99)
set(CMAKE_C_STANDARD_REQUIRED ON)

# Enable warnings
add_compile_options(-Wall -Wextra -Wpedantic)

# Debug build for tests
set(CMAKE_BUILD_TYPE Debug)

# ============================================================================
# Configuration
# ============================================================================

# Define that we're building for host (not ESP32)
add_definitions(-DHOST_BUILD)

# Induction cooker specifications (from design docs)
add_definitions(
    -DOCP_THRESHOLD_AMPS=50.0f
    -DOVP_THRESHOLD_VOLTS=390.0f
    -DTHERMAL_SHUTDOWN_C=85.0f
    -DWATCHDOG_TIMEOUT_MS=1600
    -DTEMP_PRECISION_C=0.5f
    -DFREQ_MIN_KHZ=38.0f
    -DFREQ_MAX_KHZ=50.0f
    -DDEAD_TIME_NS=500
    -DPAN_VALID_MIN_AMPS=3.0f
    -DPAN_VALID_MAX_AMPS=15.0f
    -DPAN_NO_LOAD_AMPS=20.0f
)

# ============================================================================
# Source files
# ============================================================================

# Unity test framework
set(UNITY_SOURCES
    ${CMAKE_CURRENT_SOURCE_DIR}/unity/unity.c
)

# HAL mock implementations
set(MOCK_HAL_SOURCES
    ${CMAKE_CURRENT_SOURCE_DIR}/../components/hal/mock/hal_init_mock.c
    ${CMAKE_CURRENT_SOURCE_DIR}/../components/hal/mock/mock_gpio.c
    ${CMAKE_CURRENT_SOURCE_DIR}/../components/hal/mock/mock_adc.c
    ${CMAKE_CURRENT_SOURCE_DIR}/../components/hal/mock/mock_pwm.c
    ${CMAKE_CURRENT_SOURCE_DIR}/../components/hal/mock/mock_spi.c
    ${CMAKE_CURRENT_SOURCE_DIR}/../components/hal/mock/mock_timer.c
)

# Firmware components to test (the actual production code)
# Note: state_machine.c has unique stub requirements and is tested separately
set(FIRMWARE_SOURCES
    ${CMAKE_CURRENT_SOURCE_DIR}/../components/control/pid_control.c
    ${CMAKE_CURRENT_SOURCE_DIR}/../components/control/low_temp_control.c
    ${CMAKE_CURRENT_SOURCE_DIR}/../components/control/pll_control.c
    ${CMAKE_CURRENT_SOURCE_DIR}/../components/control/zvs_monitor.c
    ${CMAKE_CURRENT_SOURCE_DIR}/../components/safety/safety.c
)

# Test source files (excluding state_machine which is tested separately)
set(TEST_SOURCES
    ${CMAKE_CURRENT_SOURCE_DIR}/test_main.c
    ${CMAKE_CURRENT_SOURCE_DIR}/test_pid_control.c
    ${CMAKE_CURRENT_SOURCE_DIR}/test_low_temp_control.c
    ${CMAKE_CURRENT_SOURCE_DIR}/test_safety.c
)

# ============================================================================
# Include directories
# ============================================================================

set(INCLUDE_DIRS
    ${CMAKE_CURRENT_SOURCE_DIR}
    ${CMAKE_CURRENT_SOURCE_DIR}/..
    ${CMAKE_CURRENT_SOURCE_DIR}/unity
    ${CMAKE_CURRENT_SOURCE_DIR}/../components/hal/include
    ${CMAKE_CURRENT_SOURCE_DIR}/../components/hal/mock
    ${CMAKE_CURRENT_SOURCE_DIR}/../components/control
    ${CMAKE_CURRENT_SOURCE_DIR}/../components/safety
    ${CMAKE_CURRENT_SOURCE_DIR}/../main
)

# ============================================================================
# Codegen: regenerate firmware/config.h from config.yaml
# ============================================================================

add_custom_command(
    OUTPUT ${CMAKE_CURRENT_SOURCE_DIR}/../config.h
    MAIN_DEPENDENCY ${CMAKE_CURRENT_SOURCE_DIR}/../config.yaml
    COMMAND python3 ${CMAKE_CURRENT_SOURCE_DIR}/../tools/gen_config.py
    WORKING_DIRECTORY ${CMAKE_CURRENT_SOURCE_DIR}/..
    COMMENT "Regenerating firmware/config.h from config.yaml"
    VERBATIM
)
add_custom_target(gen_config DEPENDS ${CMAKE_CURRENT_SOURCE_DIR}/../config.h)

# ============================================================================
# Codegen: regenerate firmware/main/fault_list_generated.h from
#          firmware/test/traces/manifest.json + fault_list_supplemental.yaml
# ============================================================================

add_custom_command(
    OUTPUT ${CMAKE_CURRENT_SOURCE_DIR}/../main/fault_list_generated.h
    MAIN_DEPENDENCY ${CMAKE_CURRENT_SOURCE_DIR}/traces/manifest.json
    DEPENDS ${CMAKE_CURRENT_SOURCE_DIR}/../tools/fault_list_supplemental.yaml
    COMMAND python3 ${CMAKE_CURRENT_SOURCE_DIR}/../tools/gen_fault_list.py
    WORKING_DIRECTORY ${CMAKE_CURRENT_SOURCE_DIR}/..
    COMMENT "Regenerating firmware/main/fault_list_generated.h from manifest.json"
    VERBATIM
)
add_custom_target(gen_fault_list DEPENDS ${CMAKE_CURRENT_SOURCE_DIR}/../main/fault_list_generated.h)

# ============================================================================
# Codegen: regenerate firmware/main/transition_table.h from transition_table.yaml
# ============================================================================

add_custom_command(
    OUTPUT ${CMAKE_CURRENT_SOURCE_DIR}/../main/transition_table.h
    MAIN_DEPENDENCY ${CMAKE_CURRENT_SOURCE_DIR}/../transition_table.yaml
    DEPENDS ${CMAKE_CURRENT_SOURCE_DIR}/../main/state_machine.h
    COMMAND python3 ${CMAKE_CURRENT_SOURCE_DIR}/../tools/gen_transition_table.py
    WORKING_DIRECTORY ${CMAKE_CURRENT_SOURCE_DIR}/..
    COMMENT "Regenerating firmware/main/transition_table.h from transition_table.yaml"
    VERBATIM
)
add_custom_target(gen_transition_table DEPENDS ${CMAKE_CURRENT_SOURCE_DIR}/../main/transition_table.h)

# ============================================================================
# Test executable
# ============================================================================

add_executable(test_runner
    ${UNITY_SOURCES}
    ${MOCK_HAL_SOURCES}
    ${FIRMWARE_SOURCES}
    ${TEST_SOURCES}
)

target_include_directories(test_runner PRIVATE ${INCLUDE_DIRS})

# Link math library
target_link_libraries(test_runner m)

# ============================================================================
# Individual test targets (for selective testing)
# ============================================================================

# State machine tests only (uses custom stubs, not mock HAL)
add_executable(test_state_machine_only
    ${UNITY_SOURCES}
    ${CMAKE_CURRENT_SOURCE_DIR}/../main/state_machine.c
    ${CMAKE_CURRENT_SOURCE_DIR}/../main/state_handlers.c
    ${CMAKE_CURRENT_SOURCE_DIR}/../components/control/cook_menu.c ${CMAKE_CURRENT_SOURCE_DIR}/../components/control/cook_notes.c
    ${CMAKE_CURRENT_SOURCE_DIR}/../components/control/probe_loop.c
    ${CMAKE_CURRENT_SOURCE_DIR}/../components/control/thermal_mgmt.c
    ${CMAKE_CURRENT_SOURCE_DIR}/../components/control/low_temp_control.c
    ${CMAKE_CURRENT_SOURCE_DIR}/../components/control/pid_control.c
    ${CMAKE_CURRENT_SOURCE_DIR}/../components/control/thermal_mass.c
    ${CMAKE_CURRENT_SOURCE_DIR}/../components/control/profiles.c
    ${CMAKE_CURRENT_SOURCE_DIR}/state_machine_stubs.c
    ${CMAKE_CURRENT_SOURCE_DIR}/test_state_machine.c
    ${CMAKE_CURRENT_SOURCE_DIR}/test_transition_table_generated.c
    ${CMAKE_CURRENT_SOURCE_DIR}/test_main_state_machine.c
)
target_include_directories(test_state_machine_only PRIVATE ${INCLUDE_DIRS})
target_link_libraries(test_state_machine_only m)
add_dependencies(test_state_machine_only gen_config gen_fault_list gen_transition_table)

# MAX31865 register and terminal-fault-path contract. This target intentionally
# combines the real driver and state machine through the SPI mock so threshold
# programming and decoded fault delivery are exercised together.
add_executable(test_max31865_only
    ${UNITY_SOURCES}
    ${MOCK_HAL_SOURCES}
    ${CMAKE_CURRENT_SOURCE_DIR}/../components/sensors/max31865.c
    ${CMAKE_CURRENT_SOURCE_DIR}/../components/sensors/rtd_service.c
    ${CMAKE_CURRENT_SOURCE_DIR}/../components/sensors/rtd_convert.c
    ${CMAKE_CURRENT_SOURCE_DIR}/../components/sensors/rtd_cal.c
    ${CMAKE_CURRENT_SOURCE_DIR}/../main/state_machine.c
    ${CMAKE_CURRENT_SOURCE_DIR}/../main/state_handlers.c
    ${CMAKE_CURRENT_SOURCE_DIR}/../components/control/cook_menu.c ${CMAKE_CURRENT_SOURCE_DIR}/../components/control/cook_notes.c
    ${CMAKE_CURRENT_SOURCE_DIR}/../components/control/probe_loop.c
    ${CMAKE_CURRENT_SOURCE_DIR}/../components/control/thermal_mgmt.c
    ${CMAKE_CURRENT_SOURCE_DIR}/../components/control/low_temp_control.c
    ${CMAKE_CURRENT_SOURCE_DIR}/../components/control/pid_control.c
    ${CMAKE_CURRENT_SOURCE_DIR}/../components/control/thermal_mass.c
    ${CMAKE_CURRENT_SOURCE_DIR}/../components/control/profiles.c
    ${CMAKE_CURRENT_SOURCE_DIR}/state_machine_stubs.c
    ${CMAKE_CURRENT_SOURCE_DIR}/test_max31865.c
    ${CMAKE_CURRENT_SOURCE_DIR}/test_main_max31865.c
)
target_include_directories(test_max31865_only PRIVATE ${INCLUDE_DIRS}
    ${CMAKE_CURRENT_SOURCE_DIR}/../components/sensors/include)
target_link_libraries(test_max31865_only m)
add_dependencies(test_max31865_only gen_config gen_fault_list gen_transition_table)

# C51 food-probe RTD conversion and unplug classification (assert oracle).
add_executable(test_rtd_food test_rtd_food.c ../components/sensors/rtd_food.c ../components/sensors/rtd_convert.c)
target_include_directories(test_rtd_food PRIVATE ../components/sensors/include ../components/hal/include)
target_link_libraries(test_rtd_food m)
target_compile_options(test_rtd_food PRIVATE -UNDEBUG -Wall -Wextra -Werror)
add_test(NAME rtd_food_tests COMMAND test_rtd_food)

# C51 food-probe RTD service: bus discipline on the shared RTD SPI bus, unplug / open lead / stale config.
add_executable(test_rtd_food_service test_rtd_food_service.c ../components/sensors/rtd_food_service.c
               ../components/sensors/rtd_food.c ../components/sensors/rtd_convert.c)
target_include_directories(test_rtd_food_service PRIVATE ../components/sensors/include ../components/hal/include)
target_link_libraries(test_rtd_food_service m)
target_compile_options(test_rtd_food_service PRIVATE -UNDEBUG -Wall -Wextra -Werror)
add_test(NAME rtd_food_service_tests COMMAND test_rtd_food_service)

# EMC2301 face-fan driver (controller C51) against a register model of its watchdog.
add_executable(test_emc2301_only
    ${UNITY_SOURCES}
    ${CMAKE_CURRENT_SOURCE_DIR}/../components/hal/emc2301.c
    ${CMAKE_CURRENT_SOURCE_DIR}/test_emc2301.c
)
target_include_directories(test_emc2301_only PRIVATE ${INCLUDE_DIRS})
add_test(NAME emc2301_tests COMMAND test_emc2301_only)

# Fault list codegen verification tests
add_executable(test_fault_list_only
    ${UNITY_SOURCES}
    ${CMAKE_CURRENT_SOURCE_DIR}/test_fault_list_generated.c
)
target_include_directories(test_fault_list_only PRIVATE ${INCLUDE_DIRS})
target_link_libraries(test_fault_list_only m)
add_dependencies(test_fault_list_only gen_fault_list)

# PID controller tests only
add_executable(test_pid_only
    ${UNITY_SOURCES}
    ${CMAKE_CURRENT_SOURCE_DIR}/../components/control/pid_control.c
    ${CMAKE_CURRENT_SOURCE_DIR}/test_pid_control.c
    ${CMAKE_CURRENT_SOURCE_DIR}/test_main_pid.c
)
target_include_directories(test_pid_only PRIVATE ${INCLUDE_DIRS})
target_link_libraries(test_pid_only m)

# Low temperature control tests only
add_executable(test_low_temp_only
    ${UNITY_SOURCES}
    ${CMAKE_CURRENT_SOURCE_DIR}/../components/control/low_temp_control.c
    ${CMAKE_CURRENT_SOURCE_DIR}/../components/control/pid_control.c
    ${CMAKE_CURRENT_SOURCE_DIR}/test_low_temp_control.c
    ${CMAKE_CURRENT_SOURCE_DIR}/test_main_low_temp.c
)
target_include_directories(test_low_temp_only PRIVATE ${INCLUDE_DIRS})
target_link_libraries(test_low_temp_only m)

# Safety tests only
add_executable(test_safety_only
    ${UNITY_SOURCES}
    ${MOCK_HAL_SOURCES}
    ${CMAKE_CURRENT_SOURCE_DIR}/../components/control/pll_control.c
    ${CMAKE_CURRENT_SOURCE_DIR}/../components/control/zvs_monitor.c
    ${CMAKE_CURRENT_SOURCE_DIR}/../components/safety/safety.c
    ${CMAKE_CURRENT_SOURCE_DIR}/test_safety.c
    ${CMAKE_CURRENT_SOURCE_DIR}/test_main_safety.c
)
target_include_directories(test_safety_only PRIVATE ${INCLUDE_DIRS})
target_link_libraries(test_safety_only m)

# Pan detection tests only
add_executable(test_pan_detection_only
    ${UNITY_SOURCES}
    ${CMAKE_CURRENT_SOURCE_DIR}/pan_detect_logic.c
    ${CMAKE_CURRENT_SOURCE_DIR}/test_pan_detection.c
    ${CMAKE_CURRENT_SOURCE_DIR}/test_main_pan_detection.c
)
target_include_directories(test_pan_detection_only PRIVATE ${INCLUDE_DIRS})
target_link_libraries(test_pan_detection_only m)

# PLL control tests only
add_executable(test_pll_only
    ${UNITY_SOURCES}
    ${CMAKE_CURRENT_SOURCE_DIR}/../components/control/pll_control.c
    ${CMAKE_CURRENT_SOURCE_DIR}/test_pll_control.c
    ${CMAKE_CURRENT_SOURCE_DIR}/test_main_pll.c
)
target_include_directories(test_pll_only PRIVATE ${INCLUDE_DIRS})
target_link_libraries(test_pll_only m)

# Cascade PID tests only
add_executable(test_cascade_pid_only
    ${UNITY_SOURCES}
    ${CMAKE_CURRENT_SOURCE_DIR}/../components/control/pid_control.c
    ${CMAKE_CURRENT_SOURCE_DIR}/../components/control/cascade_pid.c
    ${CMAKE_CURRENT_SOURCE_DIR}/test_cascade_pid.c
    ${CMAKE_CURRENT_SOURCE_DIR}/test_main_cascade_pid.c
)
target_include_directories(test_cascade_pid_only PRIVATE ${INCLUDE_DIRS})
target_link_libraries(test_cascade_pid_only m)

# Cascade PID integration tests
add_executable(test_cascade_pid_integration_only
    ${UNITY_SOURCES}
    ${CMAKE_CURRENT_SOURCE_DIR}/../components/control/pid_control.c
    ${CMAKE_CURRENT_SOURCE_DIR}/../components/control/cascade_pid.c
    ${CMAKE_CURRENT_SOURCE_DIR}/test_integration_cascade_pid.c
    ${CMAKE_CURRENT_SOURCE_DIR}/test_main_integration_cascade_pid.c
)
target_include_directories(test_cascade_pid_integration_only PRIVATE ${INCLUDE_DIRS})
target_link_libraries(test_cascade_pid_integration_only m)

# Full state-machine integration tests.  Keep this target explicit instead of
# relying on a stale binary left in the build directory: the test exercises the
# same production state-machine sources and host stubs as the focused state
# machine suite.
add_executable(test_integration_only
    ${UNITY_SOURCES}
    ${CMAKE_CURRENT_SOURCE_DIR}/../main/state_machine.c
    ${CMAKE_CURRENT_SOURCE_DIR}/../main/state_handlers.c
    ${CMAKE_CURRENT_SOURCE_DIR}/../components/control/cook_menu.c ${CMAKE_CURRENT_SOURCE_DIR}/../components/control/cook_notes.c
    ${CMAKE_CURRENT_SOURCE_DIR}/../components/control/probe_loop.c
    ${CMAKE_CURRENT_SOURCE_DIR}/../components/control/thermal_mgmt.c
    ${CMAKE_CURRENT_SOURCE_DIR}/../components/control/low_temp_control.c
    ${CMAKE_CURRENT_SOURCE_DIR}/../components/control/pid_control.c
    ${CMAKE_CURRENT_SOURCE_DIR}/../components/control/thermal_mass.c
    ${CMAKE_CURRENT_SOURCE_DIR}/../components/control/profiles.c
    ${CMAKE_CURRENT_SOURCE_DIR}/state_machine_stubs.c
    ${CMAKE_CURRENT_SOURCE_DIR}/test_integration.c
    ${CMAKE_CURRENT_SOURCE_DIR}/test_main_integration.c
)
target_include_directories(test_integration_only PRIVATE ${INCLUDE_DIRS})
target_link_libraries(test_integration_only m)
add_dependencies(test_integration_only gen_config gen_fault_list gen_transition_table)

# Thermal mass estimation tests
add_executable(test_thermal_mass_only
    ${UNITY_SOURCES}
    ${CMAKE_CURRENT_SOURCE_DIR}/../components/control/pid_control.c
    ${CMAKE_CURRENT_SOURCE_DIR}/../components/control/thermal_mass.c
    ${CMAKE_CURRENT_SOURCE_DIR}/test_thermal_mass.c
    ${CMAKE_CURRENT_SOURCE_DIR}/test_main_thermal_mass.c
)
target_include_directories(test_thermal_mass_only PRIVATE ${INCLUDE_DIRS})
target_link_libraries(test_thermal_mass_only m)


# ADC Guard Tests
add_executable(test_adc_guard_only
    ${UNITY_SOURCES}
    test_main_adc_guard.c
    test_adc_guard.c
    ../components/safety/adc_guard.c
    ../components/hal/mock/mock_adc.c
)
target_include_directories(test_adc_guard_only PRIVATE 
    ../components/hal/include
    ../components/safety/include
    unity
)


# PWM Guard Tests
add_executable(test_pwm_guard_only
    ${UNITY_SOURCES}
    test_main_pwm_guard.c
    test_pwm_guard.c
    ../components/safety/pwm_guard.c
)
target_include_directories(test_pwm_guard_only PRIVATE 
    ../components/hal/include
    ../components/safety/include
    unity
)


# NTC Guard Tests
add_executable(test_ntc_guard_only
    ${UNITY_SOURCES}
    test_main_ntc_guard.c
    test_ntc_guard.c
    ../components/safety/ntc_guard.c
    ../components/control/thermal_mgmt.c
)
target_include_directories(test_ntc_guard_only PRIVATE 
    ../components/hal/include
    ../components/safety/include
    ../components/control
    unity
)
target_link_libraries(test_ntc_guard_only m)
add_test(NAME ntc_guard_tests COMMAND test_ntc_guard_only)

# Fan Guard Tests
add_executable(test_fan_guard_only
    ${UNITY_SOURCES}
    test_main_fan_guard.c
    test_fan_guard.c
    ../components/safety/fan_guard.c
)
target_include_directories(test_fan_guard_only PRIVATE 
    ../components/hal/include
    ../components/safety/include
    unity
)

# Coil Guard Tests
add_executable(test_coil_guard_only
    ${UNITY_SOURCES}
    test_main_coil_guard.c
    test_coil_guard.c
    ../components/safety/coil_guard.c
    ../components/control/thermal_mgmt.c
)
target_include_directories(test_coil_guard_only PRIVATE 
    ../components/hal/include
    ../components/safety/include
    ../components/control
    unity
)
target_link_libraries(test_coil_guard_only m)
add_test(NAME coil_guard_tests COMMAND test_coil_guard_only)


# ============================================================================
# CTest integration
# ============================================================================

enable_testing()
add_test(NAME all_tests COMMAND test_runner)
add_test(NAME state_machine_tests COMMAND test_state_machine_only)
add_test(NAME max31865_tests COMMAND test_max31865_only)
add_test(NAME pid_tests COMMAND test_pid_only)
add_test(NAME cascade_pid_tests COMMAND test_cascade_pid_only)
add_test(NAME cascade_pid_integration_tests COMMAND test_cascade_pid_integration_only)
add_test(NAME thermal_mass_tests COMMAND test_thermal_mass_only)
add_test(NAME low_temp_tests COMMAND test_low_temp_only)
add_test(NAME safety_tests COMMAND test_safety_only)
add_test(NAME pan_detection_tests COMMAND test_pan_detection_only)
add_test(NAME pll_tests COMMAND test_pll_only)
add_test(NAME integration_tests COMMAND test_integration_only)

# ============================================================================
# Custom targets
# ============================================================================

# Run all tests
add_custom_target(run_tests
    COMMAND ${CMAKE_CURRENT_BINARY_DIR}/test_runner
    DEPENDS test_runner
    COMMENT "Running all tests..."
)

# Run tests with verbose output
add_custom_target(run_tests_verbose
    COMMAND ${CMAKE_CTEST_COMMAND} --verbose
    DEPENDS test_runner test_state_machine_only test_pid_only test_safety_only test_integration_only
    COMMENT "Running all tests with verbose output..."
)

# UI Tests
add_executable(test_ui_only
    ${UNITY_SOURCES}
    test_main_ui.c
    test_ui.c
    ../main/ui.c
    ../components/hal/mock/hal_encoder_mock.c
    ../components/hal/mock/hal_led_mock.c
)
target_include_directories(test_ui_only PRIVATE ${INCLUDE_DIRS})
target_link_libraries(test_ui_only m)

# Probe Detection Tests
add_executable(test_probe_detection_only
    ${UNITY_SOURCES}
    test_main_probe_detection.c
    test_probe_detection.c
    ../components/control/cascade_pid.c
    ../components/control/pid_control.c
)
target_include_directories(test_probe_detection_only PRIVATE ${INCLUDE_DIRS})
target_link_libraries(test_probe_detection_only m)

# Profile Tests
add_executable(test_profiles_only
    ${UNITY_SOURCES}
    test_main_profiles.c
    test_profiles.c
    ../components/control/profiles.c
)
target_include_directories(test_profiles_only PRIVATE ${INCLUDE_DIRS})
target_link_libraries(test_profiles_only m)
add_test(NAME profiles_tests COMMAND test_profiles_only)

# SIL Fault Injection Tests
add_executable(test_sil_fault_injection
    ${UNITY_SOURCES}
    ${CMAKE_CURRENT_SOURCE_DIR}/../main/state_machine.c
    ${CMAKE_CURRENT_SOURCE_DIR}/../main/state_handlers.c
    ${CMAKE_CURRENT_SOURCE_DIR}/../components/control/cook_menu.c ${CMAKE_CURRENT_SOURCE_DIR}/../components/control/cook_notes.c
    ${CMAKE_CURRENT_SOURCE_DIR}/../components/control/probe_loop.c
    ${CMAKE_CURRENT_SOURCE_DIR}/../components/control/thermal_mgmt.c
    ${CMAKE_CURRENT_SOURCE_DIR}/../components/control/low_temp_control.c
    ${CMAKE_CURRENT_SOURCE_DIR}/../components/control/pid_control.c
    ${CMAKE_CURRENT_SOURCE_DIR}/../components/control/thermal_mass.c
    ${CMAKE_CURRENT_SOURCE_DIR}/../components/control/profiles.c
    ${CMAKE_CURRENT_SOURCE_DIR}/state_machine_stubs.c
    ${CMAKE_CURRENT_SOURCE_DIR}/test_sil_fault_injection.c
)
target_include_directories(test_sil_fault_injection PRIVATE ${INCLUDE_DIRS})
target_link_libraries(test_sil_fault_injection m)

# CTest registration
add_test(NAME sil_fault_tests
    COMMAND test_sil_fault_injection
    WORKING_DIRECTORY ${CMAKE_CURRENT_SOURCE_DIR}
)

# Native19 energy supervisor and synchronized bridge contract, independent of IDF.
add_executable(test_power_adapter_only
    test_power_adapter.c
    ../components/power/energy_supervisor.c
    ../components/power/fullbridge_adapter.c
    ../components/power/energy_link.c
    ../components/power/power_service.c)
target_sources(test_power_adapter_only PRIVATE ../components/power/burst_scheduler.c)
target_include_directories(test_power_adapter_only PRIVATE ../components/power/include)
target_link_libraries(test_power_adapter_only m)
# Assertions are the oracle, including Release builds.
target_compile_options(test_power_adapter_only PRIVATE -UNDEBUG -Wall -Wextra -Werror)
add_test(NAME power_adapter_tests COMMAND test_power_adapter_only)
add_executable(test_power_no_burst_only test_power_no_burst.c ../components/control/low_temp_control.c)
target_include_directories(test_power_no_burst_only PRIVATE ../components/control)
target_compile_definitions(test_power_no_burst_only PRIVATE ESP_PLATFORM=1)
target_compile_options(test_power_no_burst_only PRIVATE -UNDEBUG -Wall -Wextra -Werror)
add_test(NAME power_no_burst_tests COMMAND test_power_no_burst_only)

add_executable(test_pwm_esp32_only ${UNITY_SOURCES} test_pwm_esp32.c
    pwm_sdk_stub/sdk_stub.c ../components/hal/esp32/hal_pwm_esp32.c)
target_include_directories(test_pwm_esp32_only PRIVATE pwm_sdk_stub ${INCLUDE_DIRS})
target_link_libraries(test_pwm_esp32_only m)
add_test(NAME pwm_esp32_tests COMMAND test_pwm_esp32_only)
add_executable(test_input_limits test_input_limits.c ../components/power/input_limits.c
    ../components/power/blower_aux.c)
target_include_directories(test_input_limits PRIVATE ../components/power/include)
target_link_libraries(test_input_limits m)
target_compile_options(test_input_limits PRIVATE -UNDEBUG -Wall -Wextra -Werror)
add_test(NAME input_limits_tests COMMAND test_input_limits)
# Power board s59's wall-current sensor on the controller's J14.
add_executable(test_wall_current test_wall_current.c ../components/power/wall_current.c)
target_include_directories(test_wall_current PRIVATE ../components/power/include)
target_link_libraries(test_wall_current m)
target_compile_options(test_wall_current PRIVATE -UNDEBUG -Wall -Wextra -Werror)
add_test(NAME wall_current_tests COMMAND test_wall_current)
add_executable(test_burst_scheduler test_burst_scheduler.c ../components/power/burst_scheduler.c)
target_include_directories(test_burst_scheduler PRIVATE ../components/power/include)
target_link_libraries(test_burst_scheduler m)
target_compile_options(test_burst_scheduler PRIVATE -UNDEBUG -Wall -Wextra -Werror)
add_test(NAME burst_scheduler_tests COMMAND test_burst_scheduler)

add_executable(test_pwm_release test_pwm_release.c)
target_include_directories(test_pwm_release PRIVATE ../components/power/include)
target_compile_options(test_pwm_release PRIVATE -UNDEBUG -Wall -Wextra -Werror)
add_test(NAME pwm_release_tests COMMAND test_pwm_release)

add_executable(test_line_zc test_line_zc.c ../components/power/line_zc.c)
target_include_directories(test_line_zc PRIVATE ../components/power/include)
target_compile_options(test_line_zc PRIVATE -UNDEBUG -Wall -Wextra -Werror)
add_test(NAME line_zc_tests COMMAND test_line_zc)
set(PROTOTYPE ${CMAKE_CURRENT_SOURCE_DIR}/../../zapote/power-stage-120v/prototype-closure/round5/firmware)
add_executable(test_prototype_pwm ${PROTOTYPE}/tests/test_pwm_target.c ../components/power/fullbridge_adapter.c)
target_include_directories(test_prototype_pwm PRIVATE ${PROTOTYPE}/tests/pwm_stub ../components/power/include)
target_compile_options(test_prototype_pwm PRIVATE -UNDEBUG -Wall -Wextra -Werror)
target_link_libraries(test_prototype_pwm m)
add_test(NAME prototype_pwm_tests COMMAND test_prototype_pwm)

# Native-21 hardware binding (integrated SELV controller): pure signal layer plus the binding
# driven through power_service and the unchanged fullbridge adapter with a fake HAL.
add_executable(test_n21_binding test_n21_binding.c
    ../components/power/wall_current.c ../components/power/n21_signal.c ../components/power/n21_binding.c
    ../components/power/power_service.c ../components/power/fullbridge_adapter.c
    ../components/power/burst_scheduler.c ../components/power/input_limits.c
    ../components/power/blower_aux.c ../components/power/line_zc.c ../components/power/tank_freq.c
    ../components/power/off_check.c ../components/power/relay24.c)
target_include_directories(test_n21_binding PRIVATE ../components/power/include ../components/hal/include)
target_link_libraries(test_n21_binding m)
target_compile_options(test_n21_binding PRIVATE -UNDEBUG -Wall -Wextra -Werror)
add_test(NAME n21_binding_tests COMMAND test_n21_binding)
get_target_property(N21_BINDING_SOURCES test_n21_binding SOURCES)
# The owner's option TEMPER_LINE_PAUSE: with it on, only its own tests (the others expect a lost line to lock).
add_executable(test_n21_line_pause ${N21_BINDING_SOURCES})
target_compile_definitions(test_n21_line_pause PRIVATE CONFIG_TEMPER_BENCH_COOKER=1 CONFIG_TEMPER_LINE_PAUSE=1)
target_include_directories(test_n21_line_pause PRIVATE ../components/power/include ../components/hal/include)
target_link_libraries(test_n21_line_pause m)
target_compile_options(test_n21_line_pause PRIVATE -UNDEBUG -Wall -Wextra -Werror -Wno-unused-function)
add_test(NAME n21_line_pause_tests COMMAND test_n21_line_pause)
add_executable(test_n21_binding_bench ${N21_BINDING_SOURCES})
target_compile_definitions(test_n21_binding_bench PRIVATE CONFIG_TEMPER_BENCH_COOKER=1)
target_include_directories(test_n21_binding_bench PRIVATE ../components/power/include ../components/hal/include)
target_link_libraries(test_n21_binding_bench m)
target_compile_options(test_n21_binding_bench PRIVATE -UNDEBUG -Wall -Wextra -Werror)
add_test(NAME n21_binding_bench_tests COMMAND test_n21_binding_bench)
# The option of the 100 C range that leaves out the check for power while switched off: the same suite, without that check's own tests.
add_executable(test_n21_binding_no_off_check ${N21_BINDING_SOURCES})
target_compile_definitions(test_n21_binding_no_off_check PRIVATE CONFIG_TEMPER_BENCH_COOKER=1 CONFIG_TEMPER_POWER_NO_OFF_CHECK=1)
target_include_directories(test_n21_binding_no_off_check PRIVATE ../components/power/include ../components/hal/include)
target_link_libraries(test_n21_binding_no_off_check m)
target_compile_options(test_n21_binding_no_off_check PRIVATE -UNDEBUG -Wall -Wextra -Werror -Wno-unused-function)
add_test(NAME n21_binding_no_off_check_tests COMMAND test_n21_binding_no_off_check)
add_executable(test_n21_binding_sprung ${N21_BINDING_SOURCES})
target_compile_definitions(test_n21_binding_sprung PRIVATE CONFIG_TEMPER_BENCH_COOKER=1 CONFIG_TEMPER_BENCH_SPRUNG_MAX_C=250)
target_include_directories(test_n21_binding_sprung PRIVATE ../components/power/include ../components/hal/include)
target_link_libraries(test_n21_binding_sprung m)
target_compile_options(test_n21_binding_sprung PRIVATE -UNDEBUG -Wall -Wextra -Werror)
add_test(NAME n21_binding_sprung_tests COMMAND test_n21_binding_sprung)
# The person's limit of the wall current, on the board's model
set(WALL_LIMIT_SOURCES ${N21_BINDING_SOURCES})
list(REMOVE_ITEM WALL_LIMIT_SOURCES test_n21_binding.c) # included by test_wall_limit.c
add_executable(test_wall_limit test_wall_limit.c ${WALL_LIMIT_SOURCES})
target_compile_definitions(test_wall_limit PRIVATE CONFIG_TEMPER_BENCH_COOKER=1)
target_include_directories(test_wall_limit PRIVATE ../components/power/include ../components/hal/include)
target_link_libraries(test_wall_limit m)
target_compile_options(test_wall_limit PRIVATE -UNDEBUG -Wall -Wextra -Werror -Wno-unused-function -Wno-unused-variable)
add_test(NAME wall_limit_tests COMMAND test_wall_limit)
# Relay K2 in the 24 V supply's mains feed and relay K1 on that 24 V, on the real binding with a model of the power board; also with
# the owner's option TEMPER_LINE_PAUSE.
set(BOARD_R2_SOURCES ${N21_BINDING_SOURCES})
list(REMOVE_ITEM BOARD_R2_SOURCES test_n21_binding.c) # included by test_board_r2.c
foreach(v "test_board_r2;0" "test_board_r2_pause;1")
    list(GET v 0 t)
    list(GET v 1 pause)
    add_executable(${t} test_board_r2.c ${BOARD_R2_SOURCES})
    target_compile_definitions(${t} PRIVATE CONFIG_TEMPER_BENCH_COOKER=1 CONFIG_TEMPER_LINE_PAUSE=${pause})
    target_include_directories(${t} PRIVATE ../components/power/include ../components/hal/include)
    target_link_libraries(${t} m)
    target_compile_options(${t} PRIVATE -UNDEBUG -Wall -Wextra -Werror -Wno-unused-function)
    add_test(NAME ${t}_tests COMMAND ${t})
endforeach()
add_executable(test_power_watch test_power_watch.c ../main/platform/power_watch.c ../components/platform/platform_logic.c ${BOARD_R2_SOURCES})
target_compile_definitions(test_power_watch PRIVATE CONFIG_TEMPER_BENCH_COOKER=1)
target_include_directories(test_power_watch PRIVATE ../components/power/include ../components/hal/include ../components/platform/include)
target_link_libraries(test_power_watch m)
target_compile_options(test_power_watch PRIVATE -UNDEBUG -Wall -Wextra -Werror -Wno-unused-function)
add_test(NAME power_watch_tests COMMAND test_power_watch)
foreach(v "test_k1_open;0" "test_k1_open_pause;1")
    list(GET v 0 t)
    list(GET v 1 pause)
    add_executable(${t} test_k1_open.c ${BOARD_R2_SOURCES})
    target_compile_definitions(${t} PRIVATE CONFIG_TEMPER_BENCH_COOKER=1 CONFIG_TEMPER_LINE_PAUSE=${pause})
    target_include_directories(${t} PRIVATE ../components/power/include ../components/hal/include)
    target_link_libraries(${t} m)
    target_compile_options(${t} PRIVATE -UNDEBUG -O2 -Wall -Wextra -Werror -Wno-unused-function)
    add_test(NAME ${t}_tests COMMAND ${t})
endforeach()
# The bus capacitors at both ends of their tolerance, 20.4 uF +/- 10 %: the suites in which the bus sags, holds or bleeds.
foreach(v "low;18.36e-6" "high;22.44e-6")
    list(GET v 0 end)
    list(GET v 1 farad)
    foreach(t test_n21_binding_bench test_board_r2 test_k1_open)
        get_target_property(src ${t} SOURCES)
        add_executable(${t}_bus_${end} ${src})
        target_compile_definitions(${t}_bus_${end} PRIVATE CONFIG_TEMPER_BENCH_COOKER=1 CONFIG_TEMPER_LINE_PAUSE=0 BUS_F=${farad})
        target_include_directories(${t}_bus_${end} PRIVATE ../components/power/include ../components/hal/include)
        target_link_libraries(${t}_bus_${end} m)
        target_compile_options(${t}_bus_${end} PRIVATE -UNDEBUG -O2 -Wall -Wextra -Werror -Wno-unused-function)
        add_test(NAME ${t}_bus_${end}_tests COMMAND ${t}_bus_${end})
    endforeach()
endforeach()
# EDGE-TEST.md step 2, the image "bench-edge": the pulses, the checks before a shot on the real binding, the pads on a model of the chip.
# Fault injection: mutants_edge_shot.py.
add_executable(test_edge_shot test_edge_shot.c ../components/power/edge_shot.c)
target_include_directories(test_edge_shot PRIVATE ../components/power/include)
target_link_libraries(test_edge_shot m)
target_compile_options(test_edge_shot PRIVATE -UNDEBUG -Wall -Wextra -Werror)
add_test(NAME edge_shot_tests COMMAND test_edge_shot)
add_executable(test_edge_fire test_edge_fire.c ../components/power/edge_shot.c ${BOARD_R2_SOURCES})
target_compile_definitions(test_edge_fire PRIVATE CONFIG_TEMPER_BENCH_COOKER=1 CONFIG_TEMPER_BENCH_EDGE=1 CONFIG_TEMPER_POWER_MODE_BENCH=1)
target_include_directories(test_edge_fire PRIVATE ../components/power/include ../components/hal/include)
target_link_libraries(test_edge_fire m)
target_compile_options(test_edge_fire PRIVATE -UNDEBUG -Wall -Wextra -Werror -Wno-unused-function)
add_test(NAME edge_fire_tests COMMAND test_edge_fire)
add_executable(test_edge_hw test_edge_hw.c ../components/power/edge_shot.c)
target_include_directories(test_edge_hw PRIVATE edge_stub ../components/power/include ../components/hal/include)
target_link_libraries(test_edge_hw m)
target_compile_options(test_edge_hw PRIVATE -UNDEBUG -Wall -Wextra -Werror)
set_target_properties(test_edge_hw PROPERTIES C_STANDARD 11)
add_test(NAME edge_hw_tests COMMAND test_edge_hw)
# The way from the typed line to the shot: the bench part of main/diag_console.c, cut out as it stands.
set(EDGE_CONSOLE ${CMAKE_CURRENT_BINARY_DIR}/edge_console)
add_custom_command(
    OUTPUT ${EDGE_CONSOLE}/bench_part.inc ${EDGE_CONSOLE}/line_part.inc
    COMMAND python3 ${CMAKE_CURRENT_SOURCE_DIR}/cut_edge_console.py ${CMAKE_CURRENT_SOURCE_DIR}/../main/diag_console.c ${EDGE_CONSOLE}
    DEPENDS ${CMAKE_CURRENT_SOURCE_DIR}/cut_edge_console.py ${CMAKE_CURRENT_SOURCE_DIR}/../main/diag_console.c
    VERBATIM
)
add_executable(test_edge_console test_edge_console.c ${EDGE_CONSOLE}/bench_part.inc ${EDGE_CONSOLE}/line_part.inc
    ../components/power/edge_shot.c ../components/platform/diag_cmd.c ../components/sensors/rtd_cal.c ../components/sensors/rtd_convert.c
    ../components/control/thermal_mgmt.c)
target_include_directories(test_edge_console PRIVATE ${EDGE_CONSOLE} ../components/power/include ../components/platform/include ../components/hal/include
    ../main ../components/sensors/include ../components/control)
target_link_libraries(test_edge_console m)
target_compile_options(test_edge_console PRIVATE -UNDEBUG -Wall -Wextra -Werror -Wno-unused-function)
set_target_properties(test_edge_console PROPERTIES C_STANDARD 11)
add_test(NAME edge_console_tests COMMAND test_edge_console)
# The running bridge's read-back, cut out of n21_hw_esp32.c as it stands, on a model of the capture units with time in it. Fault injection: mutants_pad_watch.py.
set(CAPTURES ${CMAKE_CURRENT_BINARY_DIR}/captures)
add_custom_command(
    OUTPUT ${CAPTURES}/regs.inc ${CAPTURES}/captures.inc
    COMMAND python3 ${CMAKE_CURRENT_SOURCE_DIR}/cut_captures.py ${CMAKE_CURRENT_SOURCE_DIR}/../components/power/n21_hw_esp32.c ${CAPTURES}
    DEPENDS ${CMAKE_CURRENT_SOURCE_DIR}/cut_captures.py ${CMAKE_CURRENT_SOURCE_DIR}/../components/power/n21_hw_esp32.c
    VERBATIM
)
add_executable(test_pad_watch test_pad_watch.c ${CAPTURES}/regs.inc ${CAPTURES}/captures.inc ../components/power/n21_signal.c
    ../components/power/fullbridge_adapter.c ../components/power/input_limits.c ../components/power/blower_aux.c)
target_include_directories(test_pad_watch PRIVATE ${CAPTURES} ../components/power/include ../components/hal/include)
target_link_libraries(test_pad_watch m)
target_compile_options(test_pad_watch PRIVATE -UNDEBUG -O2 -Wall -Wextra -Werror)
set_target_properties(test_pad_watch PROPERTIES C_STANDARD 11)
add_test(NAME pad_watch_tests COMMAND test_pad_watch)
# `bench count CONFIRM`, the read-back over and over: the bench part of main/diag_console.c as every image but "bench-edge" has it.
add_executable(test_bench_count test_bench_count.c ${EDGE_CONSOLE}/bench_part.inc ${EDGE_CONSOLE}/line_part.inc ../components/platform/diag_cmd.c)
target_include_directories(test_bench_count PRIVATE ${EDGE_CONSOLE} ../components/power/include ../components/platform/include ../components/hal/include ../main)
target_link_libraries(test_bench_count m)
target_compile_options(test_bench_count PRIVATE -UNDEBUG -Wall -Wextra -Werror -Wno-unused-function)
set_target_properties(test_bench_count PROPERTIES C_STANDARD 11)
add_test(NAME bench_count_tests COMMAND test_bench_count)
# A line of sdkconfig.defaults that ESP-IDF ignores stops the build.
add_test(NAME check_sdkconfig_tests COMMAND python3 ${CMAKE_CURRENT_SOURCE_DIR}/../tools/test_check_sdkconfig.py)
add_executable(test_relay24 test_relay24.c ../components/power/relay24.c)
target_include_directories(test_relay24 PRIVATE ../components/power/include)
target_compile_options(test_relay24 PRIVATE -UNDEBUG -Wall -Wextra -Werror)
add_test(NAME relay24_tests COMMAND test_relay24)
add_executable(test_off_check test_off_check.c ../components/power/off_check.c)
target_include_directories(test_off_check PRIVATE ../components/power/include)
target_link_libraries(test_off_check m)
target_compile_options(test_off_check PRIVATE -UNDEBUG -Wall -Wextra -Werror)
add_test(NAME off_check_tests COMMAND test_off_check)

# Stage-15 tank ceiling: trip derivation, config caps, f_res fit, no-pan clamp and the bounded
# per-pan frequency loop (pure), against a first-harmonic series-RLC tank model.
add_executable(test_tank_freq test_tank_freq.c ../components/power/tank_freq.c)
target_include_directories(test_tank_freq PRIVATE ../components/power/include)
target_link_libraries(test_tank_freq m)
target_compile_options(test_tank_freq PRIVATE -UNDEBUG -Wall -Wextra -Werror)
add_test(NAME tank_freq_tests COMMAND test_tank_freq)
add_executable(test_tank_freq_bench test_tank_freq.c ../components/power/tank_freq.c)
target_compile_definitions(test_tank_freq_bench PRIVATE CONFIG_TEMPER_BENCH_COOKER=1)
target_include_directories(test_tank_freq_bench PRIVATE ../components/power/include)
target_link_libraries(test_tank_freq_bench m)
target_compile_options(test_tank_freq_bench PRIVATE -UNDEBUG -Wall -Wextra -Werror)
add_test(NAME tank_freq_bench_tests COMMAND test_tank_freq_bench)

# Stage-16 blower supply (PS3): inlet allowance scheduled from the blower drive, its model against
# the C28 drive map, the Delta data and the temper-aux-load-r1 MPM-20 / MPM-65 increments, the allowance-first speed-up in closed loop with
# the frequency loop, and the resulting tank holds at 108 / 120 / 132 V.
add_executable(test_blower_aux test_blower_aux.c ../components/power/blower_aux.c
    ../components/power/input_limits.c ../components/power/tank_freq.c
    ../components/control/thermal_mgmt.c)
target_include_directories(test_blower_aux PRIVATE ../components/power/include ../components/control)
target_link_libraries(test_blower_aux m)
target_compile_options(test_blower_aux PRIVATE -UNDEBUG -Wall -Wextra -Werror)
add_test(NAME blower_aux_tests COMMAND test_blower_aux)
add_executable(test_blower_aux_bench test_blower_aux_bench.c ../components/power/blower_aux.c)
target_compile_definitions(test_blower_aux_bench PRIVATE CONFIG_TEMPER_BENCH_COOKER=1 CONFIG_TEMPER_BENCH_COIL_MAX_C=105)
target_include_directories(test_blower_aux_bench PRIVATE ${INCLUDE_DIRS} ../components/power/include)
target_link_libraries(test_blower_aux_bench m)
set_target_properties(test_blower_aux_bench PROPERTIES C_STANDARD 11)
target_compile_options(test_blower_aux_bench PRIVATE -UNDEBUG -Wall -Wextra -Werror)
add_test(NAME blower_aux_bench_tests COMMAND test_blower_aux_bench)

add_executable(test_board_watch test_board_watch.c ../components/control/board_watch.c ../components/control/thermal_mgmt.c)
target_include_directories(test_board_watch PRIVATE ../components/hal/include)
target_link_libraries(test_board_watch m)
set_target_properties(test_board_watch PROPERTIES C_STANDARD 11)
target_compile_options(test_board_watch PRIVATE -UNDEBUG -Wall -Wextra -Werror)
add_test(NAME board_watch_tests COMMAND test_board_watch)
# main.c's monitor loop, thermal_io.c, platform_esp32.c and controller_board_esp32.c as they are, with fake ESP headers
set(TARGET_FILES ../main/thermal_io.c ../main/platform/platform_esp32.c ../main/platform/power_watch.c ../components/hal/esp32/controller_board_esp32.c
    ../components/hal/controller_board.c ../components/hal/emc2301.c ../components/power/blower_aux.c ../components/platform/platform_logic.c
    ../components/control/thermal_mgmt.c ../components/control/board_watch.c ../components/control/box_fans.c ../components/sensors/hs_ntc.c
    ../components/sensors/rim_ntc.c ../components/sensors/rtd_convert.c)
add_executable(test_target_files test_target_files.c ${TARGET_FILES})
target_compile_definitions(test_target_files PRIVATE ESP_PLATFORM=1 CONFIG_TEMPER_BENCH_COOKER=1 CONFIG_TEMPER_BENCH_COIL_MAX_C=105
    CONFIG_TEMPER_POWER_HW_BINDING=1 CONFIG_TEMPER_POWER_WALL_SENSOR=1 CONFIG_TEMPER_POWER_MODE_COMMISSIONED=1)
target_include_directories(test_target_files BEFORE PRIVATE esp_stub .. ../main ../main/platform ../components/control ../components/safety
    ../components/hal/include ../components/power/include ../components/platform/include ../components/sensors/include)
target_link_libraries(test_target_files m)
set_target_properties(test_target_files PROPERTIES C_STANDARD 11 C_EXTENSIONS ON)
target_compile_options(test_target_files PRIVATE -UNDEBUG -Wno-unused-parameter)
add_test(NAME target_files_tests COMMAND test_target_files)
add_executable(test_panel_task test_panel_task.c ../main/platform/ui_panel.c ../components/platform/platform_logic.c ../components/platform/ui_qual.c
    ../components/sensors/tmag5170.c ../components/sensors/knob.c ../components/sensors/tmp122.c ../components/sensors/rtd_food.c
    ../components/sensors/rtd_food_service.c ../components/sensors/rtd_convert.c)
target_compile_definitions(test_panel_task PRIVATE ESP_PLATFORM=1 TEST_OWNS_TASK_DELAY=1 CONFIG_TEMPER_BENCH_COOKER=1 CONFIG_TEMPER_BENCH_COIL_MAX_C=105)
target_include_directories(test_panel_task BEFORE PRIVATE esp_stub .. ../main ../main/platform ../components/control ../components/safety
    ../components/hal/include ../components/power/include ../components/platform/include ../components/sensors/include)
target_link_libraries(test_panel_task m)
set_target_properties(test_panel_task PROPERTIES C_STANDARD 11 C_EXTENSIONS ON)
target_compile_options(test_panel_task PRIVATE -UNDEBUG -Wno-unused-parameter)
add_test(NAME panel_task_tests COMMAND test_panel_task)
add_executable(test_slow_burst ${UNITY_SOURCES} test_slow_burst.c ../components/control/slow_burst.c)
target_link_libraries(test_slow_burst m)
add_test(NAME slow_burst_tests COMMAND test_slow_burst)
add_executable(test_cook_notes test_cook_notes.c ../components/control/cook_notes.c ../components/control/cook_menu.c)
target_compile_options(test_cook_notes PRIVATE -UNDEBUG)
target_link_libraries(test_cook_notes m)
add_test(NAME cook_notes_tests COMMAND test_cook_notes)
add_executable(test_cook_ask test_cook_ask.c ../components/platform/platform_logic.c)
target_include_directories(test_cook_ask PRIVATE ../main ../components/platform/include ../components/sensors/include ../components/hal/include ../components/power/include)
target_compile_options(test_cook_ask PRIVATE -UNDEBUG -O2 -Wall -Wextra -Werror)
target_link_libraries(test_cook_ask m)
add_dependencies(test_cook_ask gen_config gen_fault_list gen_transition_table)
add_test(NAME cook_ask_tests COMMAND test_cook_ask)
add_executable(test_pan_heat_watch test_pan_heat_watch.c ../components/control/pan_heat_watch.c)
target_compile_options(test_pan_heat_watch PRIVATE -UNDEBUG)
target_link_libraries(test_pan_heat_watch m)
add_test(NAME pan_heat_watch_tests COMMAND test_pan_heat_watch)
add_executable(test_cook_live test_cook_live.c)
target_include_directories(test_cook_live BEFORE PRIVATE esp_stub ../components/control)
target_compile_options(test_cook_live PRIVATE -UNDEBUG)
add_test(NAME cook_live_tests COMMAND test_cook_live)
add_executable(test_box_fans test_box_fans.c ../components/control/box_fans.c ../components/control/thermal_mgmt.c)
target_compile_definitions(test_box_fans PRIVATE CONFIG_TEMPER_BENCH_COOKER=1 CONFIG_TEMPER_BENCH_COIL_MAX_C=105 KCONFIG_FILE="${CMAKE_CURRENT_SOURCE_DIR}/../components/power/Kconfig")
target_include_directories(test_box_fans PRIVATE ${INCLUDE_DIRS} ../components/power/include)
target_link_libraries(test_box_fans m)
set_target_properties(test_box_fans PROPERTIES C_STANDARD 11)
target_compile_options(test_box_fans PRIVATE -UNDEBUG -Wall -Wextra -Werror)
add_test(NAME box_fans_tests COMMAND test_box_fans)
foreach(pct 75 84)
    add_executable(test_box_fans_${pct} test_box_fans.c ../components/control/box_fans.c ../components/control/thermal_mgmt.c)
    target_compile_definitions(test_box_fans_${pct} PRIVATE CONFIG_TEMPER_BENCH_COOKER=1 CONFIG_TEMPER_BENCH_COIL_MAX_C=105 CONFIG_TEMPER_BENCH_FAN_PCT=${pct}
        KCONFIG_FILE="${CMAKE_CURRENT_SOURCE_DIR}/../components/power/Kconfig")
    target_include_directories(test_box_fans_${pct} PRIVATE ${INCLUDE_DIRS} ../components/power/include)
    target_link_libraries(test_box_fans_${pct} m)
    set_target_properties(test_box_fans_${pct} PROPERTIES C_STANDARD 11)
    target_compile_options(test_box_fans_${pct} PRIVATE -UNDEBUG -Wall -Wextra -Werror)
    add_test(NAME box_fans_${pct}_tests COMMAND test_box_fans_${pct})
endforeach()

# CR-2 RTD gain calibration (pure): record encode/decode/CRC, validation and load states, the sampling
# accumulator, finish/commit ordering, the console parser. The service wiring is in test_max31865.c.
add_executable(test_rtd_cal test_rtd_cal.c ../components/sensors/rtd_cal.c ../components/sensors/rtd_convert.c)
target_include_directories(test_rtd_cal PRIVATE ../components/sensors/include)
target_link_libraries(test_rtd_cal m)
target_compile_options(test_rtd_cal PRIVATE -UNDEBUG -Wall -Wextra -Werror -ffp-contract=off)
add_test(NAME rtd_cal_tests COMMAND test_rtd_cal)

# Integrated controller pin map (layout L2 + L3 blower lines): no duplicates, strap rules, RUN_EN
# low at boot, UART0 console off while GPIO44 is UI MISO, TCA9555 plan. The map is also
# cross-checked against the controller ato by firmware/tools/test_check_controller_pinmap.py.
add_executable(test_controller_pins test_controller_pins.c ../components/hal/controller_board.c)
target_include_directories(test_controller_pins PRIVATE ../components/hal/include ../components/power/include)
target_compile_definitions(test_controller_pins PRIVATE
    SDKCONFIG_DEFAULTS_PATH="${CMAKE_CURRENT_SOURCE_DIR}/../sdkconfig.defaults")
target_compile_options(test_controller_pins PRIVATE -UNDEBUG -Wall -Wextra -Werror)
add_test(NAME controller_pins_tests COMMAND test_controller_pins)

# Rim NTC conversion, 250 C pan cap, R32 fan law, L3 blower stall hook (pure).
add_executable(test_thermal_mgmt test_thermal_mgmt.c ../components/control/thermal_mgmt.c)
target_include_directories(test_thermal_mgmt PRIVATE ../components/control)
target_link_libraries(test_thermal_mgmt m)
target_compile_options(test_thermal_mgmt PRIVATE -UNDEBUG -Wall -Wextra -Werror)
add_test(NAME thermal_mgmt_tests COMMAND test_thermal_mgmt)

# ESP32 platform layer, pure part (components/platform): MAX31865 word -> ohm -> PT100 with the
# fail-safe sentinels, blower full-speed floor, NVS fault-log ring, display text, UI-board inputs.
add_executable(test_platform_logic test_platform_logic.c ../components/platform/platform_logic.c
    ../components/sensors/max31865.c ../components/sensors/rtd_convert.c
    ../components/hal/mock/hal_init_mock.c ../components/hal/mock/mock_gpio.c
    ../components/hal/mock/mock_adc.c ../components/hal/mock/mock_pwm.c ../components/hal/mock/mock_spi.c
    ../components/hal/mock/mock_timer.c)
target_include_directories(test_platform_logic PRIVATE ../components/platform/include
    ../components/sensors/include ../components/hal/include ../components/power/include ..)
target_link_libraries(test_platform_logic m)
target_compile_options(test_platform_logic PRIVATE -UNDEBUG -Wall -Wextra -Werror)
add_test(NAME platform_logic_tests COMMAND test_platform_logic)

# UI board Rev 2 (zapote/ui-board DECISIONS U20-U25): the qualified chip-select transport against an
# MCP23S08 + gate model, the TMAG5170 knob sensor against a register-level part model, the knob
# interpretation, and the TMP122 fascia temperature.
add_executable(test_ui_qual test_ui_qual.c ../components/platform/ui_qual.c ../components/sensors/rtd_food_service.c
               ../components/sensors/rtd_food.c ../components/sensors/rtd_convert.c)
target_link_libraries(test_ui_qual m)
target_include_directories(test_ui_qual PRIVATE ../components/platform/include ../main/platform ../components/sensors/include ../components/hal/include)
target_compile_options(test_ui_qual PRIVATE -UNDEBUG -Wall -Wextra -Werror)
add_test(NAME ui_qual_tests COMMAND test_ui_qual)

# Bench bring-up console (pure, components/platform/diag_cmd.c): the "diag ..." parser and its
# non-interference with "rtdcal ...", the RUN_EN-low + non-heating gate, the self-expiring overrides, and
# the blower / face-fan mapping. Fault injection: mutants_diag_cmd.py.
add_executable(test_diag_cmd test_diag_cmd.c ../components/platform/diag_cmd.c
    ../components/sensors/rtd_cal.c ../components/sensors/rtd_convert.c ../components/control/thermal_mgmt.c)
target_include_directories(test_diag_cmd PRIVATE ../components/platform/include ../main
    ../components/sensors/include ../components/control)
target_link_libraries(test_diag_cmd m)
target_compile_options(test_diag_cmd PRIVATE -UNDEBUG -Wall -Wextra -Werror)
add_test(NAME diag_cmd_tests COMMAND test_diag_cmd)

add_executable(test_tmag5170 test_tmag5170.c ../components/sensors/tmag5170.c)
target_include_directories(test_tmag5170 PRIVATE ../components/sensors/include)
target_link_libraries(test_tmag5170 m)
target_compile_options(test_tmag5170 PRIVATE -UNDEBUG -Wall -Wextra -Werror)
add_test(NAME tmag5170_tests COMMAND test_tmag5170)

add_executable(test_knob test_knob.c ../components/sensors/knob.c)
target_include_directories(test_knob PRIVATE ../components/sensors/include)
target_link_libraries(test_knob m)
target_compile_options(test_knob PRIVATE -UNDEBUG -Wall -Wextra -Werror)
add_test(NAME knob_tests COMMAND test_knob)

add_executable(test_tmp122 test_tmp122.c ../components/sensors/tmp122.c)
target_include_directories(test_tmp122 PRIVATE ../components/sensors/include)
target_link_libraries(test_tmp122 m)
target_compile_options(test_tmp122 PRIVATE -UNDEBUG -Wall -Wextra -Werror)
add_test(NAME tmp122_tests COMMAND test_tmp122)

# Half-cycle RMS estimator scatter vs slot phase (evidence: build-evidence/rms-estimator)
add_executable(test_rms_estimator test_rms_estimator.c
    ../components/power/n21_signal.c ../components/power/input_limits.c ../components/power/blower_aux.c)
target_include_directories(test_rms_estimator PRIVATE ../components/power/include ../components/hal/include)
target_link_libraries(test_rms_estimator m)
target_compile_options(test_rms_estimator PRIVATE -UNDEBUG -Wall -Wextra -Werror)
add_test(NAME rms_estimator_tests COMMAND test_rms_estimator)

# Bench-only shadow tank RMS (pure computation, lock case, telemetry-only) (evidence: build-evidence/rms-estimator)
add_executable(test_rms_shadow test_rms_shadow.c
    ../components/power/rms_shadow.c ../components/power/wall_current.c ../components/power/n21_signal.c ../components/power/n21_binding.c
    ../components/power/power_service.c ../components/power/fullbridge_adapter.c
    ../components/power/burst_scheduler.c ../components/power/input_limits.c
    ../components/power/blower_aux.c ../components/power/line_zc.c ../components/power/tank_freq.c
    ../components/power/off_check.c ../components/power/relay24.c)
target_include_directories(test_rms_shadow PRIVATE ../components/power/include ../components/hal/include)
target_link_libraries(test_rms_shadow m)
target_compile_options(test_rms_shadow PRIVATE -UNDEBUG -Wall -Wextra -Werror)
add_test(NAME rms_shadow_tests COMMAND test_rms_shadow)

# ============================================================================
# sensor-r3 C1 pan-temperature loop, ported byte for byte from origin/main
# (components/control/pan_*.c and friends; output/temper-sensor-r3/firmware).
# ============================================================================
set(PAN_TEMP_LOOP_SOURCES
    ${CMAKE_CURRENT_SOURCE_DIR}/../components/control/pan_temp_estimator.c
    ${CMAKE_CURRENT_SOURCE_DIR}/../components/control/contact_shift.c
    ${CMAKE_CURRENT_SOURCE_DIR}/../components/control/plant_gain.c
    ${CMAKE_CURRENT_SOURCE_DIR}/../components/control/pan_rate_pid.c
    ${CMAKE_CURRENT_SOURCE_DIR}/../components/control/contact_check.c
    ${CMAKE_CURRENT_SOURCE_DIR}/../components/control/pan_sensor_guard.c
    ${CMAKE_CURRENT_SOURCE_DIR}/../components/control/pan_temp_loop.c
    ${CMAKE_CURRENT_SOURCE_DIR}/../components/control/slow_burst.c
)
set(C1_CHECK_SOURCES
    ${CMAKE_CURRENT_SOURCE_DIR}/../components/control/pan_supervisor.c
    ${CMAKE_CURRENT_SOURCE_DIR}/../components/control/current_sense_check.c
    ${CMAKE_CURRENT_SOURCE_DIR}/../components/control/pan_leak_check.c
    ${CMAKE_CURRENT_SOURCE_DIR}/../components/control/pan_rim_limit.c
    ${CMAKE_CURRENT_SOURCE_DIR}/../components/control/pan_cold_soak.c
    ${CMAKE_CURRENT_SOURCE_DIR}/../components/control/pan_soak_store.c
    ${CMAKE_CURRENT_SOURCE_DIR}/../components/control/pan_dry_guard.c
    ${CMAKE_CURRENT_SOURCE_DIR}/../components/sensors/rtd_convert.c
)
set(SPRUNG_SOURCES
    ${CMAKE_CURRENT_SOURCE_DIR}/../components/control/pan_heat_watch.c
    ${CMAKE_CURRENT_SOURCE_DIR}/../components/control/pan_bead_check.c
    ${CMAKE_CURRENT_SOURCE_DIR}/../components/control/pan_boil_budget.c
    ${CMAKE_CURRENT_SOURCE_DIR}/../components/control/pan_sensor_proof.c
    ${CMAKE_CURRENT_SOURCE_DIR}/../components/control/preheat_progress.c
)
add_executable(test_pan_temp_estimator_only ${UNITY_SOURCES}
    ${CMAKE_CURRENT_SOURCE_DIR}/../components/control/pan_temp_estimator.c
    test_pan_temp_estimator.c test_main_pan_temp_estimator.c)
add_executable(test_contact_check_only ${UNITY_SOURCES}
    ${CMAKE_CURRENT_SOURCE_DIR}/../components/control/contact_check.c
    test_contact_check.c test_main_contact_check.c)
target_compile_definitions(test_contact_check_only PRIVATE CC_NEW_PAN=1)
add_executable(test_pan_temp_loop_only ${UNITY_SOURCES} ${PAN_TEMP_LOOP_SOURCES}
    test_pan_temp_loop.c test_main_pan_temp_loop.c)
target_compile_definitions(test_pan_temp_loop_only PRIVATE CC_NEW_PAN=1)
add_executable(test_c1_units_only ${UNITY_SOURCES} ${C1_CHECK_SOURCES}
    test_c1_units.c test_main_c1_units.c)
add_executable(test_pan_bead_check_only ${UNITY_SOURCES}
    ${CMAKE_CURRENT_SOURCE_DIR}/../components/control/pan_bead_check.c
    ${CMAKE_CURRENT_SOURCE_DIR}/../components/control/contact_check.c
    ${CMAKE_CURRENT_SOURCE_DIR}/../components/control/pan_heat_watch.c test_pan_bead_check.c)
add_executable(test_pan_boil_budget_only ${UNITY_SOURCES}
    ${CMAKE_CURRENT_SOURCE_DIR}/../components/control/pan_boil_budget.c test_pan_boil_budget.c)
foreach(t pan_temp_estimator contact_check pan_temp_loop c1_units pan_bead_check pan_boil_budget)
    target_include_directories(test_${t}_only PRIVATE ${INCLUDE_DIRS}
        ${CMAKE_CURRENT_SOURCE_DIR}/../components/sensors/include)
    target_compile_options(test_${t}_only PRIVATE -ffp-contract=off)
    target_link_libraries(test_${t}_only m)
    add_test(NAME ${t}_tests COMMAND test_${t}_only)
endforeach()

# The C1 runtime (TEMPER_PAN_CONTROL_C1): the state machine driving the loop through
# main/pan_control.c with the native-21 stage power. The other targets build without it.
add_executable(test_c1_runtime_only ${UNITY_SOURCES} ${PAN_TEMP_LOOP_SOURCES} ${C1_CHECK_SOURCES}
    ../components/sensors/rim_ntc.c ../main/pan_control.c ../main/state_machine.c ../main/state_handlers.c
    ../components/control/cook_menu.c ../components/control/cook_notes.c ../components/control/probe_loop.c
    ../components/control/thermal_mgmt.c ../components/control/low_temp_control.c
    ../components/control/pid_control.c ../components/control/thermal_mass.c ../components/control/profiles.c
    state_machine_stubs.c test_c1_runtime.c test_main_c1_runtime.c)
target_compile_definitions(test_c1_runtime_only PRIVATE TEMPER_PAN_CONTROL_C1=1)
target_compile_options(test_c1_runtime_only PRIVATE -ffp-contract=off)
target_include_directories(test_c1_runtime_only PRIVATE ${INCLUDE_DIRS}
    ${CMAKE_CURRENT_SOURCE_DIR}/../components/sensors/include)
target_link_libraries(test_c1_runtime_only m)
add_dependencies(test_c1_runtime_only gen_config gen_fault_list gen_transition_table)
add_test(NAME c1_runtime_tests COMMAND test_c1_runtime_only)

# The bench cooker's limits and its single START press, on a modelled pan of water.
add_executable(test_bench_cooker_only ${UNITY_SOURCES} ${PAN_TEMP_LOOP_SOURCES} ${C1_CHECK_SOURCES}
    ../components/sensors/rim_ntc.c ../main/pan_control.c ../main/state_machine.c ../main/state_handlers.c
    ../components/control/cook_menu.c ../components/control/cook_notes.c ../components/control/probe_loop.c
    ../components/control/thermal_mgmt.c ../components/control/low_temp_control.c
    ../components/control/pid_control.c ../components/control/thermal_mass.c ../components/control/profiles.c
    state_machine_stubs.c test_bench_cooker.c)
target_compile_definitions(test_bench_cooker_only PRIVATE TEMPER_PAN_CONTROL_C1=1 CONFIG_TEMPER_BENCH_COOKER=1
    CONFIG_TEMPER_BENCH_COIL_MAX_C=105)
target_compile_options(test_bench_cooker_only PRIVATE -ffp-contract=off)
target_include_directories(test_bench_cooker_only PRIVATE ${INCLUDE_DIRS}
    ${CMAKE_CURRENT_SOURCE_DIR}/../components/sensors/include)
target_link_libraries(test_bench_cooker_only m)
add_dependencies(test_bench_cooker_only gen_config gen_fault_list gen_transition_table)
add_test(NAME bench_cooker_tests COMMAND test_bench_cooker_only)

# The panel's plain logic: buttons, knob, words, the probe's age. Then the same under the real state machine: a START that jams never starts a cook.
set(PANEL_SOURCES ../main/platform/ui_panel.c ../components/sensors/knob.c ../components/platform/platform_logic.c
    ../components/sensors/max31865.c ../components/sensors/rtd_convert.c
    ../components/hal/mock/hal_init_mock.c ../components/hal/mock/mock_gpio.c ../components/hal/mock/mock_adc.c
    ../components/hal/mock/mock_pwm.c ../components/hal/mock/mock_spi.c ../components/hal/mock/mock_timer.c)
set(PANEL_INCLUDES ../main/platform ../components/platform/include ../components/sensors/include ../components/hal/include ../components/power/include ../main ..)
add_executable(test_ui_panel test_ui_panel.c ${PANEL_SOURCES})
target_include_directories(test_ui_panel PRIVATE ${PANEL_INCLUDES})
target_link_libraries(test_ui_panel m)
target_compile_options(test_ui_panel PRIVATE -UNDEBUG -Wall -Wextra -Werror)
add_dependencies(test_ui_panel gen_config gen_fault_list gen_transition_table)
add_test(NAME ui_panel_tests COMMAND test_ui_panel)
add_executable(test_start_gate_only ${UNITY_SOURCES} ${PAN_TEMP_LOOP_SOURCES} ${C1_CHECK_SOURCES} ${PANEL_SOURCES}
    ../components/sensors/rim_ntc.c ../main/pan_control.c ../main/state_machine.c ../main/state_handlers.c
    ../components/control/cook_menu.c ../components/control/cook_notes.c ../components/control/probe_loop.c
    ../components/control/thermal_mgmt.c ../components/control/low_temp_control.c
    ../components/control/pid_control.c ../components/control/thermal_mass.c ../components/control/profiles.c
    state_machine_stubs.c test_start_gate.c)
target_compile_definitions(test_start_gate_only PRIVATE TEMPER_PAN_CONTROL_C1=1 CONFIG_TEMPER_BENCH_COOKER=1
    CONFIG_TEMPER_BENCH_COIL_MAX_C=105)
target_compile_options(test_start_gate_only PRIVATE -O2 -ffp-contract=off)
target_include_directories(test_start_gate_only PRIVATE ${INCLUDE_DIRS} ${PANEL_INCLUDES})
target_link_libraries(test_start_gate_only m)
add_dependencies(test_start_gate_only gen_config gen_fault_list gen_transition_table)
add_test(NAME start_gate_tests COMMAND test_start_gate_only)

# What a cook tells the person
add_executable(test_comforts ${UNITY_SOURCES} ${PAN_TEMP_LOOP_SOURCES} ${C1_CHECK_SOURCES} ${PANEL_SOURCES}
    ../components/sensors/rim_ntc.c ../main/pan_control.c ../main/state_machine.c ../main/state_handlers.c
    ../components/control/cook_menu.c ../components/control/cook_notes.c ../components/control/probe_loop.c
    ../components/control/thermal_mgmt.c ../components/control/low_temp_control.c
    ../components/control/pid_control.c ../components/control/thermal_mass.c ../components/control/profiles.c
    state_machine_stubs.c test_comforts.c)
target_compile_definitions(test_comforts PRIVATE TEMPER_PAN_CONTROL_C1=1 CONFIG_TEMPER_BENCH_COOKER=1
    CONFIG_TEMPER_BENCH_COIL_MAX_C=105)
target_compile_options(test_comforts PRIVATE -O2 -ffp-contract=off)
target_include_directories(test_comforts PRIVATE ${INCLUDE_DIRS} ${PANEL_INCLUDES})
target_link_libraries(test_comforts m)
add_dependencies(test_comforts gen_config gen_fault_list gen_transition_table)
add_test(NAME comforts_tests COMMAND test_comforts)

# Programs: a chain of memories
add_executable(test_steps ${UNITY_SOURCES} ${PAN_TEMP_LOOP_SOURCES} ${C1_CHECK_SOURCES} ${PANEL_SOURCES}
    ../components/sensors/rim_ntc.c ../main/pan_control.c ../main/state_machine.c ../main/state_handlers.c
    ../components/control/cook_menu.c ../components/control/cook_notes.c ../components/control/probe_loop.c
    ../components/control/thermal_mgmt.c ../components/control/low_temp_control.c
    ../components/control/pid_control.c ../components/control/thermal_mass.c ../components/control/profiles.c
    state_machine_stubs.c test_steps.c)
target_compile_definitions(test_steps PRIVATE TEMPER_PAN_CONTROL_C1=1 CONFIG_TEMPER_BENCH_COOKER=1
    CONFIG_TEMPER_BENCH_COIL_MAX_C=105)
target_compile_options(test_steps PRIVATE -O2 -ffp-contract=off)
target_include_directories(test_steps PRIVATE ${INCLUDE_DIRS} ${PANEL_INCLUDES})
target_link_libraries(test_steps m)
add_dependencies(test_steps gen_config gen_fault_list gen_transition_table)
add_test(NAME steps_tests COMMAND test_steps)

add_executable(test_steps_gate ${UNITY_SOURCES} ${PAN_TEMP_LOOP_SOURCES} ${C1_CHECK_SOURCES} ${PANEL_SOURCES}
    ../components/sensors/rim_ntc.c ../main/pan_control.c ../main/state_machine.c ../main/state_handlers.c
    ../components/control/cook_menu.c ../components/control/cook_notes.c ../components/control/probe_loop.c
    ../components/control/thermal_mgmt.c ../components/control/low_temp_control.c
    ../components/control/pid_control.c ../components/control/thermal_mass.c ../components/control/profiles.c
    state_machine_stubs.c test_steps_gate.c)
target_compile_definitions(test_steps_gate PRIVATE TEMPER_PAN_CONTROL_C1=1 CONFIG_TEMPER_BENCH_COOKER=1
    CONFIG_TEMPER_BENCH_COIL_MAX_C=105)
target_compile_options(test_steps_gate PRIVATE -O2 -ffp-contract=off)
target_include_directories(test_steps_gate PRIVATE ${INCLUDE_DIRS} ${PANEL_INCLUDES})
target_link_libraries(test_steps_gate m)
add_dependencies(test_steps_gate gen_config gen_fault_list gen_transition_table)
add_test(NAME steps_gate_tests COMMAND test_steps_gate)

add_executable(test_wall_menu ${UNITY_SOURCES} ${PAN_TEMP_LOOP_SOURCES} ${C1_CHECK_SOURCES} ${PANEL_SOURCES}
    ../components/sensors/rim_ntc.c ../main/pan_control.c ../main/state_machine.c ../main/state_handlers.c
    ../components/control/cook_menu.c ../components/control/cook_notes.c ../components/control/probe_loop.c
    ../components/control/thermal_mgmt.c ../components/control/low_temp_control.c
    ../components/control/pid_control.c ../components/control/thermal_mass.c ../components/control/profiles.c
    state_machine_stubs.c test_wall_menu.c)
target_compile_definitions(test_wall_menu PRIVATE TEMPER_PAN_CONTROL_C1=1 CONFIG_TEMPER_BENCH_COOKER=1
    CONFIG_TEMPER_BENCH_COIL_MAX_C=105)
target_compile_options(test_wall_menu PRIVATE -O2 -ffp-contract=off)
target_include_directories(test_wall_menu PRIVATE ${INCLUDE_DIRS} ${PANEL_INCLUDES})
target_link_libraries(test_wall_menu m)
add_dependencies(test_wall_menu gen_config gen_fault_list gen_transition_table)
add_test(NAME wall_menu_tests COMMAND test_wall_menu)
add_executable(test_count_up ${UNITY_SOURCES} ${PAN_TEMP_LOOP_SOURCES} ${C1_CHECK_SOURCES} ${PANEL_SOURCES}
    ../components/sensors/rim_ntc.c ../main/pan_control.c ../main/state_machine.c ../main/state_handlers.c
    ../components/control/cook_menu.c ../components/control/cook_notes.c ../components/control/probe_loop.c
    ../components/control/thermal_mgmt.c ../components/control/low_temp_control.c
    ../components/control/pid_control.c ../components/control/thermal_mass.c ../components/control/profiles.c
    state_machine_stubs.c test_count_up.c)
target_compile_definitions(test_count_up PRIVATE TEMPER_PAN_CONTROL_C1=1 CONFIG_TEMPER_BENCH_COOKER=1
    CONFIG_TEMPER_BENCH_COIL_MAX_C=105)
target_compile_options(test_count_up PRIVATE -O2 -ffp-contract=off)
target_include_directories(test_count_up PRIVATE ${INCLUDE_DIRS} ${PANEL_INCLUDES})
target_link_libraries(test_count_up m)
add_dependencies(test_count_up gen_config gen_fault_list gen_transition_table)
add_test(NAME count_up_tests COMMAND test_count_up)
# The loud sounder, in the cook image and in the inhibited one
add_executable(test_sounder_cook ${UNITY_SOURCES} ${PAN_TEMP_LOOP_SOURCES} ${C1_CHECK_SOURCES} ${PANEL_SOURCES}
    ../components/sensors/rim_ntc.c ../main/pan_control.c ../main/state_machine.c ../main/state_handlers.c
    ../components/control/cook_menu.c ../components/control/cook_notes.c ../components/control/probe_loop.c
    ../components/control/thermal_mgmt.c ../components/control/low_temp_control.c
    ../components/control/pid_control.c ../components/control/thermal_mass.c ../components/control/profiles.c
    state_machine_stubs.c test_sounder.c)
target_compile_definitions(test_sounder_cook PRIVATE TEMPER_PAN_CONTROL_C1=1 CONFIG_TEMPER_BENCH_COOKER=1
    CONFIG_TEMPER_BENCH_COIL_MAX_C=105)
target_compile_options(test_sounder_cook PRIVATE -O2 -ffp-contract=off)
target_include_directories(test_sounder_cook PRIVATE ${INCLUDE_DIRS} ${PANEL_INCLUDES})
target_link_libraries(test_sounder_cook m)
add_dependencies(test_sounder_cook gen_config gen_fault_list gen_transition_table)
add_test(NAME sounder_tests COMMAND test_sounder_cook)
add_executable(test_sounder_setup ${UNITY_SOURCES} ${PAN_TEMP_LOOP_SOURCES} ${C1_CHECK_SOURCES} ${PANEL_SOURCES}
    ../components/sensors/rim_ntc.c ../main/pan_control.c ../main/state_machine.c ../main/state_handlers.c
    ../components/control/cook_menu.c ../components/control/cook_notes.c ../components/control/probe_loop.c
    ../components/control/thermal_mgmt.c ../components/control/low_temp_control.c
    ../components/control/pid_control.c ../components/control/thermal_mass.c ../components/control/profiles.c
    state_machine_stubs.c test_sounder.c)
target_compile_definitions(test_sounder_setup PRIVATE TEMPER_PAN_CONTROL_C1=1 CONFIG_TEMPER_BENCH_COOKER=1
    CONFIG_TEMPER_BENCH_COIL_MAX_C=105 CONFIG_TEMPER_POWER_MODE_INHIBITED=1)
target_compile_options(test_sounder_setup PRIVATE -O2 -ffp-contract=off)
target_include_directories(test_sounder_setup PRIVATE ${INCLUDE_DIRS} ${PANEL_INCLUDES})
target_link_libraries(test_sounder_setup m)
add_dependencies(test_sounder_setup gen_config gen_fault_list gen_transition_table)
add_test(NAME sounder_setup_tests COMMAND test_sounder_setup)

# An empty pan, and one that boils dry, at up to 1800 W; and what the guard costs. One group a run, on each of two pan models.
add_executable(test_dry_pan_only ${UNITY_SOURCES} ${PAN_TEMP_LOOP_SOURCES} ${C1_CHECK_SOURCES}
    ../components/sensors/rim_ntc.c ../main/pan_control.c ../main/state_machine.c ../main/state_handlers.c
    ../components/control/cook_menu.c ../components/control/cook_notes.c ../components/control/probe_loop.c
    ../components/control/thermal_mgmt.c ../components/control/low_temp_control.c
    ../components/control/pid_control.c ../components/control/thermal_mass.c ../components/control/profiles.c
    state_machine_stubs.c test_dry_pan.c)
target_compile_definitions(test_dry_pan_only PRIVATE TEMPER_PAN_CONTROL_C1=1 CONFIG_TEMPER_BENCH_COOKER=1
    CONFIG_TEMPER_BENCH_COIL_MAX_C=105)
target_compile_options(test_dry_pan_only PRIVATE -O2 -ffp-contract=off)
target_include_directories(test_dry_pan_only PRIVATE ${INCLUDE_DIRS}
    ${CMAKE_CURRENT_SOURCE_DIR}/../components/sensors/include)
target_link_libraries(test_dry_pan_only m)
add_dependencies(test_dry_pan_only gen_config gen_fault_list gen_transition_table)
# The same rig, wider: an hour of cooks, run by hand (see the file).
get_target_property(DRY_PAN_SOURCES test_dry_pan_only SOURCES)
list(REMOVE_ITEM DRY_PAN_SOURCES test_dry_pan.c)
add_executable(dry_pan_sweep EXCLUDE_FROM_ALL ${DRY_PAN_SOURCES} dry_pan_sweep.c)
target_compile_definitions(dry_pan_sweep PRIVATE TEMPER_PAN_CONTROL_C1=1 CONFIG_TEMPER_BENCH_COOKER=1
    CONFIG_TEMPER_BENCH_COIL_MAX_C=105)
target_compile_options(dry_pan_sweep PRIVATE -O2 -ffp-contract=off)
target_include_directories(dry_pan_sweep PRIVATE ${INCLUDE_DIRS}
    ${CMAKE_CURRENT_SOURCE_DIR}/../components/sensors/include)
target_link_libraries(dry_pan_sweep m)
add_dependencies(dry_pan_sweep gen_config gen_fault_list gen_transition_table)
foreach(g empty start wrong dry heat emptied cost cooking poor ice swap grid uneven turned frozen alone warm added)
    foreach(m ring plate)
        add_test(NAME dry_pan_${g}_${m}_tests COMMAND test_dry_pan_only ${g} ${m})
    endforeach()
endforeach()

# The same with the sprung sensor's higher limit, on modelled oil and empty pans.
add_executable(test_bench_cooker_hot_only ${UNITY_SOURCES} ${PAN_TEMP_LOOP_SOURCES} ${C1_CHECK_SOURCES} ${SPRUNG_SOURCES}
    ../components/sensors/rim_ntc.c ../main/pan_control.c ../main/state_machine.c ../main/state_handlers.c
    ../components/control/cook_menu.c ../components/control/cook_notes.c ../components/control/probe_loop.c
    ../components/control/thermal_mgmt.c ../components/control/low_temp_control.c
    ../components/control/pid_control.c ../components/control/thermal_mass.c ../components/control/profiles.c
    state_machine_stubs.c test_bench_cooker.c)
target_compile_definitions(test_bench_cooker_hot_only PRIVATE TEMPER_PAN_CONTROL_C1=1 CONFIG_TEMPER_BENCH_COOKER=1
    CONFIG_TEMPER_BENCH_COIL_MAX_C=105 CONFIG_TEMPER_BENCH_SPRUNG_MAX_C=250 COOK_SPRUNG_TOP_C=250.0f TEMPER_TEST_SENSOR_PROVEN=1)
target_compile_options(test_bench_cooker_hot_only PRIVATE -ffp-contract=off)
target_include_directories(test_bench_cooker_hot_only PRIVATE ${INCLUDE_DIRS}
    ${CMAKE_CURRENT_SOURCE_DIR}/../components/sensors/include)
target_link_libraries(test_bench_cooker_hot_only m)
add_dependencies(test_bench_cooker_hot_only gen_config gen_fault_list gen_transition_table)
add_test(NAME bench_cooker_hot_tests COMMAND test_bench_cooker_hot_only)

# The sprung sensor's own checks, on a pan with a hot ring (test_sprung_cooker.c). One group a run.
add_executable(test_sprung_cooker_only ${UNITY_SOURCES} ${PAN_TEMP_LOOP_SOURCES} ${C1_CHECK_SOURCES} ${SPRUNG_SOURCES}
    ../components/sensors/rim_ntc.c ../main/pan_control.c ../main/state_machine.c ../main/state_handlers.c
    ../components/control/cook_menu.c ../components/control/cook_notes.c ../components/control/probe_loop.c
    ../components/control/thermal_mgmt.c ../components/control/low_temp_control.c
    ../components/control/pid_control.c ../components/control/thermal_mass.c ../components/control/profiles.c
    state_machine_stubs.c test_sprung_cooker.c)
target_compile_definitions(test_sprung_cooker_only PRIVATE TEMPER_PAN_CONTROL_C1=1 CONFIG_TEMPER_BENCH_COOKER=1
    CONFIG_TEMPER_BENCH_COIL_MAX_C=105 CONFIG_TEMPER_BENCH_SPRUNG_MAX_C=250 COOK_SPRUNG_TOP_C=250.0f)
target_compile_options(test_sprung_cooker_only PRIVATE -O2 -ffp-contract=off)
target_include_directories(test_sprung_cooker_only PRIVATE ${INCLUDE_DIRS}
    ${CMAKE_CURRENT_SOURCE_DIR}/../components/sensors/include)
target_link_libraries(test_sprung_cooker_only m)
add_dependencies(test_sprung_cooker_only gen_config gen_fault_list gen_transition_table)
foreach(g sensor frozen lost fading hold cooking swap boildry unknown unplug)
    add_test(NAME sprung_${g}_tests COMMAND test_sprung_cooker_only ${g})
endforeach()

# The same: how quietly a hold goes on, and a power stage stuck on (test_sprung_quiet.c).
add_executable(test_sprung_quiet_only ${UNITY_SOURCES} ${PAN_TEMP_LOOP_SOURCES} ${C1_CHECK_SOURCES} ${SPRUNG_SOURCES}
    ../components/sensors/rim_ntc.c ../main/pan_control.c ../main/state_machine.c ../main/state_handlers.c
    ../components/control/cook_menu.c ../components/control/cook_notes.c ../components/control/probe_loop.c
    ../components/control/thermal_mgmt.c ../components/control/low_temp_control.c
    ../components/control/pid_control.c ../components/control/thermal_mass.c ../components/control/profiles.c
    ../components/power/off_check.c ../components/power/wall_current.c
    state_machine_stubs.c test_sprung_quiet.c)
target_compile_definitions(test_sprung_quiet_only PRIVATE TEMPER_PAN_CONTROL_C1=1 CONFIG_TEMPER_BENCH_COOKER=1
    CONFIG_TEMPER_BENCH_COIL_MAX_C=105 CONFIG_TEMPER_BENCH_SPRUNG_MAX_C=250 COOK_SPRUNG_TOP_C=250.0f)
target_compile_options(test_sprung_quiet_only PRIVATE -O2 -ffp-contract=off)
target_include_directories(test_sprung_quiet_only PRIVATE ${INCLUDE_DIRS}
    ${CMAKE_CURRENT_SOURCE_DIR}/../components/sensors/include ${CMAKE_CURRENT_SOURCE_DIR}/../components/power/include)
target_link_libraries(test_sprung_quiet_only m)
add_dependencies(test_sprung_quiet_only gen_config gen_fault_list gen_transition_table)
foreach(g quiet stuck)
    add_test(NAME sprung_${g}_tests COMMAND test_sprung_quiet_only ${g})
endforeach()

# The same with the top setting that would ship (COOK_SPRUNG_TOP_C; the others are built with the aim, 250), the question over 230 C, and words.
get_target_property(says_src test_sprung_quiet_only SOURCES)
list(REMOVE_ITEM says_src test_sprung_quiet.c)
get_target_property(says_inc test_sprung_quiet_only INCLUDE_DIRECTORIES)
add_executable(test_sprung_says ${says_src} test_sprung_says.c)
target_compile_definitions(test_sprung_says PRIVATE TEMPER_PAN_CONTROL_C1=1 CONFIG_TEMPER_BENCH_COOKER=1
    CONFIG_TEMPER_BENCH_COIL_MAX_C=105 CONFIG_TEMPER_BENCH_SPRUNG_MAX_C=250)
target_compile_options(test_sprung_says PRIVATE -O2 -ffp-contract=off)
target_include_directories(test_sprung_says PRIVATE ${says_inc})
target_link_libraries(test_sprung_says m)
add_dependencies(test_sprung_says gen_config gen_fault_list gen_transition_table)
add_test(NAME sprung_says_tests COMMAND test_sprung_says)

# The runaway supervisor's rule in a whole cook, with that range compiled off and on.
foreach(v "off;0" "on;250")
    list(GET v 0 name)
    list(GET v 1 sprung)
    set(t test_runaway_rule_${name})
    add_executable(${t} ${UNITY_SOURCES} ${PAN_TEMP_LOOP_SOURCES} ${C1_CHECK_SOURCES} ${SPRUNG_SOURCES}
        ../components/sensors/rim_ntc.c ../main/pan_control.c ../main/state_machine.c ../main/state_handlers.c
        ../components/control/cook_menu.c ../components/control/cook_notes.c ../components/control/probe_loop.c
        ../components/control/thermal_mgmt.c ../components/control/low_temp_control.c
        ../components/control/pid_control.c ../components/control/thermal_mass.c ../components/control/profiles.c
        state_machine_stubs.c test_runaway_rule.c)
    target_compile_definitions(${t} PRIVATE TEMPER_PAN_CONTROL_C1=1 CONFIG_TEMPER_BENCH_COOKER=1
        CONFIG_TEMPER_BENCH_COIL_MAX_C=105 CONFIG_TEMPER_BENCH_SPRUNG_MAX_C=${sprung} COOK_SPRUNG_TOP_C=250.0f)
    target_compile_options(${t} PRIVATE -O2 -ffp-contract=off)
    target_include_directories(${t} PRIVATE ${INCLUDE_DIRS} ${CMAKE_CURRENT_SOURCE_DIR}/../components/sensors/include)
    target_link_libraries(${t} m)
    add_dependencies(${t} gen_config gen_fault_list gen_transition_table)
    add_test(NAME runaway_rule_range_${name}_tests COMMAND ${t})
endforeach()

# The 45 min preheat limit: today's, by progress, and by progress with the sprung sensor.
foreach(v "off;0;0" "on;1;0" "on_sprung;1;250")
    list(GET v 0 name)
    list(GET v 1 on)
    list(GET v 2 sprung)
    set(t test_preheat_progress_${name})
    add_executable(${t} ${UNITY_SOURCES} ${PAN_TEMP_LOOP_SOURCES} ${C1_CHECK_SOURCES} ${SPRUNG_SOURCES}
        ../components/sensors/rim_ntc.c ../main/pan_control.c ../main/state_machine.c ../main/state_handlers.c
        ../components/control/cook_menu.c ../components/control/cook_notes.c ../components/control/probe_loop.c
        ../components/control/thermal_mgmt.c ../components/control/low_temp_control.c
        ../components/control/pid_control.c ../components/control/thermal_mass.c ../components/control/profiles.c
        state_machine_stubs.c test_preheat_progress.c)
    target_compile_definitions(${t} PRIVATE TEMPER_PAN_CONTROL_C1=1 CONFIG_TEMPER_BENCH_COOKER=1
        CONFIG_TEMPER_BENCH_COIL_MAX_C=105 CONFIG_TEMPER_BENCH_PREHEAT_BY_PROGRESS=${on}
        CONFIG_TEMPER_BENCH_SPRUNG_MAX_C=${sprung} COOK_SPRUNG_TOP_C=250.0f)
    target_compile_options(${t} PRIVATE -O2 -ffp-contract=off)
    target_include_directories(${t} PRIVATE ${INCLUDE_DIRS} ${CMAKE_CURRENT_SOURCE_DIR}/../components/sensors/include)
    target_link_libraries(${t} m)
    add_dependencies(${t} gen_config gen_fault_list gen_transition_table)
    add_test(NAME preheat_progress_${name}_tests COMMAND ${t})
endforeach()

# The cook's settings menu and the food-probe loop.
foreach(t cook_menu probe_loop)
    add_executable(test_${t}_only ${UNITY_SOURCES} ../components/control/${t}.c test_${t}.c)
    target_include_directories(test_${t}_only PRIVATE ${INCLUDE_DIRS})
    target_link_libraries(test_${t}_only m)
    add_test(NAME ${t}_tests COMMAND test_${t}_only)
endforeach()

# How often the stage starts at little heat, on both pan models, with the flags of their own tests
foreach(rig dry_pan sprung_cooker)
  get_target_property(low_src test_${rig}_only SOURCES)
  list(REMOVE_ITEM low_src test_${rig}.c)
  get_target_property(low_def test_${rig}_only COMPILE_DEFINITIONS)
  get_target_property(low_inc test_${rig}_only INCLUDE_DIRECTORIES)
  add_executable(test_low_heat_${rig} ${low_src} test_low_heat.c)
  target_compile_definitions(test_low_heat_${rig} PRIVATE ${low_def})
  target_compile_options(test_low_heat_${rig} PRIVATE -O2 -ffp-contract=off)
  target_include_directories(test_low_heat_${rig} PRIVATE ${low_inc})
  target_link_libraries(test_low_heat_${rig} m)
  add_dependencies(test_low_heat_${rig} gen_config gen_fault_list gen_transition_table)
  add_test(NAME low_heat_${rig}_tests COMMAND test_low_heat_${rig})
endforeach()
target_compile_definitions(test_low_heat_sprung_cooker PRIVATE SPRUNG=1)
get_target_property(ex_src test_sprung_cooker_only SOURCES)
list(REMOVE_ITEM ex_src test_sprung_cooker.c ../main/pan_control.c)
get_target_property(ex_def test_sprung_cooker_only COMPILE_DEFINITIONS)
get_target_property(ex_inc test_sprung_cooker_only INCLUDE_DIRECTORIES)
add_executable(test_burst_exempt ${ex_src} test_burst_exempt.c)
target_compile_definitions(test_burst_exempt PRIVATE ${ex_def})
target_compile_options(test_burst_exempt PRIVATE -O2 -ffp-contract=off)
target_include_directories(test_burst_exempt PRIVATE ${ex_inc})
target_link_libraries(test_burst_exempt m)
add_dependencies(test_burst_exempt gen_config gen_fault_list gen_transition_table)
add_test(NAME burst_exempt_tests COMMAND test_burst_exempt)
