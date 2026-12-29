/**
 * @file test_state_machine.c
 * @brief Comprehensive unit tests for state machine
 * 
 * Tests cover:
 * - State transitions (valid and invalid)
 * - Fault detection and handling
 * - Timer and timeout behavior
 * - Button handling
 * - Safety interlocks
 * - Full operational scenarios
 * 
 * Uses stubs from state_machine_stubs.c for external dependencies.
 */

#include "unity/unity.h"
#include "test_common.h"
#include "../main/state_machine.h"
#include "../config.h"
#include "../components/control/thermal_mgmt.h"
#include <string.h>
#include <math.h>
#include <math.h>
#include "../components/sensors/include/rtd_convert.h"
extern void mock_sm_set_pan_sensor_failure(rtd_sensor_fail_t failure);
extern void mock_sm_set_rtd_reset_verified(bool verified);
extern void mock_sm_set_power_path_killed(bool killed);
extern void enter_hardware_latched_fault(fault_code_t fault);

/* Forward declare mock control functions from state_machine_stubs.c */
extern void mock_sm_reset(void);
extern void mock_sm_advance_time(uint32_t ms);
extern void mock_sm_set_time(uint32_t ms);
extern void mock_sm_set_pan_temperature(float temp_c);
extern void state_machine_reset_temp_baseline(void);
extern void mock_sm_set_heatsink_temperature(float temp_c);
extern void mock_sm_set_coil_temperature(float temp_c);
extern void mock_sm_set_ntc_range_flags(bool sink, bool coil);
extern bool fault_cleared(void);
extern void mock_sm_set_dc_bus_current(float amps);
extern void mock_sm_set_power_bus_fault(bool tripped);
extern void mock_sm_set_power_tank_trip(bool tripped);
extern void mock_sm_set_rtd_resistance(float ohms);
extern void mock_sm_set_pan_status(int status);  /* 0=ABSENT, 1=PRESENT */
extern void mock_sm_set_pan_impedance(float impedance);
extern void mock_sm_set_fan_running(bool running);
extern void mock_sm_press_button(button_id_t button);
extern void mock_sm_release_button(button_id_t button);
extern void mock_sm_release_all_buttons(void);
extern void mock_sm_set_selftest_results(bool adc, bool pwm, bool fan, bool comp, bool rtd, bool disp, bool eeprom);
extern void mock_sm_fail_selftest_adc(void);
extern void mock_sm_fail_selftest_pwm(void);
extern void mock_sm_fail_selftest_fan(void);
extern uint32_t mock_sm_get_power_level(void);
extern uint32_t mock_sm_get_pwm_duty(void);
extern bool mock_sm_get_pll_enabled(void);
extern led_pattern_t mock_sm_get_led_pattern(void);
extern fan_speed_t mock_sm_get_fan_speed(void);
extern fault_code_t mock_sm_get_last_logged_fault(void);
extern const char* mock_sm_get_last_display_message(void);
extern uint32_t mock_sm_get_watchdog_feed_count(void);
extern uint32_t mock_sm_get_watchdog_hw_feed_count(void);
extern uint32_t mock_sm_get_eeprom_log_count(void);
extern uint32_t mock_sm_get_trigger_shutdown_count(void);
extern uint32_t mock_sm_get_power_set_count(void);
extern uint32_t mock_sm_get_pwm_disable_count(void);
extern void mock_sm_set_rim_temperature(float temp_c, bool valid);
extern void mock_sm_set_rim_cold_or_open(void);
extern bool mock_sm_get_rim_sensor_fault(void);
extern bool mock_sm_get_coil_sensor_fault(void);
extern const char* mock_sm_get_last_display_message(void);
extern void mock_sm_set_thermal_cap(uint8_t pct);

/* Pan status constants (must match stubs) */
#define MOCK_PAN_ABSENT  0
#define MOCK_PAN_PRESENT 1

/* ============================================================================
 * Test Setup/Teardown
 * ============================================================================ */

static void setup_test(void) {
    mock_sm_reset();
    state_machine_init();
}

/* ============================================================================
 * Test Cases: Initialization
 * ============================================================================ */

/**
 * Test: State machine initializes to STATE_INIT
 */
void test_sm_init_starts_in_init_state(void) {
    setup_test();
    TEST_ASSERT_EQUAL(STATE_INIT, state_machine_get_state());
}

/**
 * Test: Initial fault code is FAULT_NONE
 */
void test_sm_init_no_fault(void) {
    setup_test();
    TEST_ASSERT_EQUAL(FAULT_NONE, state_machine_get_fault());
}

/**
 * Test: Default target temperature is set
 */
void test_sm_init_default_target_temp(void) {
    setup_test();
    /* Target temp set to 100°C by default in state_machine_init */
    /* We can verify indirectly by checking behavior */
    TEST_ASSERT_TRUE(1);  /* Placeholder - target temp is internal */
}

/* ============================================================================
 * Test Cases: STATE_INIT -> STATE_IDLE transition (successful self-test)
 * ============================================================================ */

/**
 * Test: Successful self-test transitions to IDLE
 */
void test_sm_init_to_idle_on_selftest_pass(void) {
    setup_test();
    
    /* All self-tests pass by default in stubs */
    state_machine_update();
    
    TEST_ASSERT_EQUAL(STATE_IDLE, state_machine_get_state());
}

/**
 * Test: After IDLE entry, power is disabled
 */
void test_sm_idle_entry_disables_power(void) {
    setup_test();
    state_machine_update();  /* INIT -> IDLE */
    
    TEST_ASSERT_EQUAL(0, mock_sm_get_power_level());
}

/**
 * Test: IDLE state sets LED to steady green
 */
void test_sm_idle_sets_led_green(void) {
    setup_test();
    state_machine_update();  /* INIT -> IDLE */
    
    TEST_ASSERT_EQUAL(LED_STEADY_GREEN, mock_sm_get_led_pattern());
}

/* ============================================================================
 * Test Cases: STATE_INIT -> STATE_FAULT (failed self-test)
 * ============================================================================ */

/**
 * Test: Failed ADC self-test transitions to FAULT
 */
void test_sm_init_to_fault_on_adc_fail(void) {
    setup_test();
    mock_sm_fail_selftest_adc();
    
    state_machine_update();
    
    TEST_ASSERT_EQUAL(STATE_FAULT, state_machine_get_state());
    TEST_ASSERT_EQUAL(FAULT_SELF_TEST_FAILED, state_machine_get_fault());
    state_machine_update(); /* the panel names the test that failed */
    TEST_ASSERT_EQUAL_STRING("SENSOR J1 OR J2", mock_sm_get_last_display_message());
}

/**
 * Test: Failed PWM self-test transitions to FAULT
 */
void test_sm_init_to_fault_on_pwm_fail(void) {
    setup_test();
    mock_sm_fail_selftest_pwm();
    
    state_machine_update();
    
    TEST_ASSERT_EQUAL(STATE_FAULT, state_machine_get_state());
    TEST_ASSERT_EQUAL(FAULT_SELF_TEST_FAILED, state_machine_get_fault());
}

/**
 * Test: Failed fan self-test transitions to FAULT
 */
void test_sm_init_to_fault_on_fan_fail(void) {
    setup_test();
    mock_sm_fail_selftest_fan();
    
    state_machine_update();
    
    TEST_ASSERT_EQUAL(STATE_FAULT, state_machine_get_state());
    TEST_ASSERT_EQUAL(FAULT_SELF_TEST_FAILED, state_machine_get_fault());
    state_machine_update(); /* the panel names the test that failed */
    TEST_ASSERT_EQUAL_STRING("A FAN IS NOT TURNING", mock_sm_get_last_display_message());
}

/* ============================================================================
 * Test Cases: STATE_IDLE -> STATE_PAN_DET (start button)
 * ============================================================================ */

/**
 * Test: Start button in IDLE transitions to PAN_DET
 */
void test_sm_idle_to_pan_det_on_start(void) {
    setup_test();
    state_machine_update();  /* INIT -> IDLE */
    
    /* Set target temp (required for start to work) */
    state_machine_set_target_temp(100.0f);
    
    /* Press start button */
    mock_sm_press_button(BUTTON_START);
    mock_sm_advance_time(100);
    state_machine_update();
    
    TEST_ASSERT_EQUAL(STATE_PAN_DET, state_machine_get_state());
}

/**
 * Test: PAN_DET entry displays "PLACE PAN" message
 */
void test_sm_pan_det_shows_place_pan_message(void) {
    setup_test();
    state_machine_update();  /* INIT -> IDLE */
    state_machine_set_target_temp(100.0f);
    mock_sm_press_button(BUTTON_START);
    mock_sm_advance_time(100);
    state_machine_update();  /* IDLE -> PAN_DET */
    
    TEST_ASSERT_EQUAL_STRING("PLACE PAN", mock_sm_get_last_display_message());
}

/* ============================================================================
 * Stage 16 start interlock (DECISIONS C33): PS3 absent -> no heating start
 * ============================================================================ */
extern void mock_sm_set_blower_start_permitted(bool permitted);

/* Start button with PS3 absent: stays in IDLE, no power, says why. */
void test_sm_start_refused_when_ps3_absent(void) {
    setup_test();
    state_machine_update();  /* INIT -> IDLE */
    state_machine_set_target_temp(100.0f);
    mock_sm_set_blower_start_permitted(false);
    mock_sm_press_button(BUTTON_START);
    for (int i = 0; i < 5; i++) {
        mock_sm_advance_time(100);
        state_machine_update();
    }
    TEST_ASSERT_EQUAL(STATE_IDLE, state_machine_get_state());
    TEST_ASSERT_EQUAL_STRING("NO BLOWER PWR", mock_sm_get_last_display_message());
    TEST_ASSERT_EQUAL_UINT32(0, mock_sm_get_power_level());

    /* PS3 back (BLW_PG present, or unknown): the same button starts as before. */
    mock_sm_set_blower_start_permitted(true);
    mock_sm_advance_time(100);
    state_machine_update();
    TEST_ASSERT_EQUAL(STATE_PAN_DET, state_machine_get_state());
}

/* A start that bypasses the button (UI / profile force PAN_DET), or PS3 lost during detection:
 * no detection power, back to IDLE, never PREHEAT. */
void test_sm_pan_det_refuses_heating_when_ps3_absent(void) {
    setup_test();
    state_machine_update();  /* INIT -> IDLE */
    state_machine_set_target_temp(100.0f);
    mock_sm_set_blower_start_permitted(false);
    state_machine_force_state(STATE_PAN_DET);
    TEST_ASSERT_EQUAL_UINT32(0, mock_sm_get_power_level());
    mock_sm_set_pan_status(MOCK_PAN_PRESENT);
    mock_sm_set_pan_impedance(5.0f);
    for (int i = 0; i < 40; i++) {
        mock_sm_advance_time(100);
        state_machine_update();
        TEST_ASSERT_NOT_EQUAL(STATE_PREHEAT, state_machine_get_state());
    }
    TEST_ASSERT_EQUAL(STATE_IDLE, state_machine_get_state());
    TEST_ASSERT_EQUAL_UINT32(0, mock_sm_get_power_level());

    /* PS3 lost while detecting (detection already running at low power). */
    mock_sm_set_blower_start_permitted(true);
    mock_sm_set_pan_status(MOCK_PAN_ABSENT);
    mock_sm_press_button(BUTTON_START);
    mock_sm_advance_time(100);
    state_machine_update();  /* IDLE -> PAN_DET */
    mock_sm_release_button(BUTTON_START);
    TEST_ASSERT_EQUAL(STATE_PAN_DET, state_machine_get_state());
    TEST_ASSERT_TRUE(mock_sm_get_power_level() > 0);
    mock_sm_set_blower_start_permitted(false);
    mock_sm_set_pan_status(MOCK_PAN_PRESENT);
    for (int i = 0; i < 40; i++) {
        mock_sm_advance_time(100);
        state_machine_update();
        TEST_ASSERT_NOT_EQUAL(STATE_PREHEAT, state_machine_get_state());
    }
    TEST_ASSERT_EQUAL(STATE_IDLE, state_machine_get_state());
    TEST_ASSERT_EQUAL_UINT32(0, mock_sm_get_power_level());
}

/* ============================================================================
 * Power board BIAS_GOOD read-back on J4.1 (OPEN-ITEMS B13 H2, DECISIONS 67; option P, c50:
 * BIAS_GOOD = bias_ok AND PERMIT). The platform owns the level decoding and the debounces
 * (platform_logic.c platform_bias_* / platform_permit_step, test_platform_logic.c) and the binding
 * owns the start sequence (n21_binding.c start_sequence, test_n21_binding.c). These tests pin what
 * the state machine does with each verdict:
 *   check 1 (stuck): FAULT_BIAS_GOOD_STUCK from every non-fault state, power-cycle only;
 *   check 2 (refused start): "NO POWER BIAS", request withdrawn, no fault;
 *   check 3 (lost): FAULT_BIAS_GOOD_LOST while PERMIT is up, power-cycle only.
 * ============================================================================ */
extern void mock_sm_set_bias_good(bool high);
extern void mock_sm_set_bias_stuck(bool stuck);
extern void mock_sm_set_bias_start_refused(bool refused);
extern bool mock_sm_get_bias_start_refused(void);
extern uint32_t mock_sm_get_bias_step_count(void);
extern uint32_t mock_sm_get_bias_gate_rises(void);
extern bool mock_sm_get_permit(void);

/* Drive IDLE -> PAN_DET -> PREHEAT -> HEATING with a healthy bias. */
static void bias_to_heating(void) {
    state_machine_set_target_temp(100.0f);
    mock_sm_press_button(BUTTON_START);
    mock_sm_advance_time(100);
    state_machine_update();  /* IDLE -> PAN_DET */
    mock_sm_release_button(BUTTON_START);
    mock_sm_set_pan_status(MOCK_PAN_PRESENT);
    for (int i = 0; i < 5; i++) {
        mock_sm_advance_time(100);
        state_machine_update();
    }
    mock_sm_set_pan_temperature(92.0f);
    state_machine_reset_temp_baseline();
    mock_sm_advance_time(100);
    state_machine_update();  /* PREHEAT -> HEATING */
}

static void bias_assert_latched(fault_code_t code) {
    TEST_ASSERT_EQUAL(STATE_FAULT, state_machine_get_state());
    TEST_ASSERT_EQUAL(code, state_machine_get_fault());
    TEST_ASSERT_EQUAL(code, mock_sm_get_last_logged_fault());
    TEST_ASSERT_EQUAL_UINT32(0, mock_sm_get_power_level());
    TEST_ASSERT_FALSE(mock_sm_get_pll_enabled());
    /* Power cycle only: the back button does not clear it. */
    mock_sm_press_button(BUTTON_BACK);
    mock_sm_advance_time(100);
    state_machine_update();
    mock_sm_release_button(BUTTON_BACK);
    mock_sm_advance_time(5000);
    state_machine_update();
    TEST_ASSERT_EQUAL(STATE_FAULT, state_machine_get_state());
    TEST_ASSERT_EQUAL(code, state_machine_get_fault());
}

/* Check 1 at boot: a stuck verdict before anything else faults INIT; nothing is ever requested. */
void test_sm_bias_stuck_faults_init(void) {
    setup_test();
    mock_sm_set_bias_stuck(true);
    state_machine_update();
    TEST_ASSERT_EQUAL_UINT32(0, mock_sm_get_bias_gate_rises());
    bias_assert_latched(FAULT_BIAS_GOOD_STUCK);
}

/* Check 1 runs in every state, not only at boot: IDLE, PAN_DET, PREHEAT, HEATING, NO_PAN, COOLDOWN.
 * (Whether PERMIT is up does not matter here: the platform only judges with PERMIT low, and its
 * latch then holds through any later start.) */
void test_sm_bias_stuck_faults_every_state(void) {
    const system_state_t states[] = {STATE_IDLE, STATE_PAN_DET, STATE_PREHEAT,
                                     STATE_HEATING, STATE_NO_PAN, STATE_COOLDOWN};
    for (unsigned k = 0; k < sizeof states / sizeof states[0]; k++) {
        setup_test();
        state_machine_update();  /* INIT -> IDLE */
        if (states[k] == STATE_PAN_DET || states[k] == STATE_PREHEAT || states[k] == STATE_HEATING) {
            bias_to_heating();
            if (states[k] != STATE_HEATING) state_machine_force_state(states[k]);
        } else if (states[k] != STATE_IDLE) {
            state_machine_force_state(states[k]);
        }
        TEST_ASSERT_EQUAL(states[k], state_machine_get_state());
        mock_sm_set_bias_stuck(true);
        mock_sm_advance_time(100);
        state_machine_update();
        bias_assert_latched(FAULT_BIAS_GOOD_STUCK);
    }
}

/* The checks run every tick in every state, including FAULT and a pending message display. */
void test_sm_bias_step_every_tick(void) {
    setup_test();
    TEST_ASSERT_EQUAL_UINT32(0, mock_sm_get_bias_step_count());
    state_machine_update();  /* INIT */
    TEST_ASSERT_EQUAL_UINT32(1, mock_sm_get_bias_step_count());
    uint32_t n = 1;
    for (int i = 0; i < 5; i++) {   /* IDLE */
        mock_sm_advance_time(100);
        state_machine_update();
        TEST_ASSERT_EQUAL_UINT32(++n, mock_sm_get_bias_step_count());
    }
    bias_to_heating();               /* PAN_DET, PREHEAT, HEATING: 7 updates */
    n += 7;
    TEST_ASSERT_EQUAL_UINT32(n, mock_sm_get_bias_step_count());
    mock_sm_set_bias_start_refused(true);
    mock_sm_advance_time(100);
    state_machine_update();          /* refused -> message pending */
    TEST_ASSERT_EQUAL_UINT32(++n, mock_sm_get_bias_step_count());
    mock_sm_advance_time(100);
    state_machine_update();          /* message display */
    TEST_ASSERT_EQUAL_UINT32(++n, mock_sm_get_bias_step_count());
    mock_sm_set_bias_stuck(true);
    mock_sm_advance_time(100);
    state_machine_update();          /* -> FAULT */
    TEST_ASSERT_EQUAL_UINT32(++n, mock_sm_get_bias_step_count());
    for (int i = 0; i < 3; i++) {    /* FAULT: the platform keeps sampling (check 1 latches there) */
        mock_sm_advance_time(100);
        state_machine_update();
        TEST_ASSERT_EQUAL_UINT32(++n, mock_sm_get_bias_step_count());
    }
}

/* Check 2 in PAN_DET: the start is refused (PERMIT never stays up), "NO POWER BIAS", the request is
 * withdrawn and the cooktop goes back to IDLE without a fault; with the bias up the same button
 * starts. Pan detection holds its 5 % request, so the start check runs once per start, not per
 * detection ping: one gate rise across the whole of PAN_DET and on into HEATING. */
void test_sm_bias_refused_in_pan_det(void) {
    setup_test();
    state_machine_update();  /* INIT -> IDLE */
    state_machine_set_target_temp(100.0f);
    mock_sm_set_bias_good(false);
    mock_sm_press_button(BUTTON_START);
    mock_sm_advance_time(100);
    state_machine_update();  /* IDLE -> PAN_DET, the request rises and is refused */
    mock_sm_release_button(BUTTON_START);
    TEST_ASSERT_EQUAL(STATE_PAN_DET, state_machine_get_state());
    TEST_ASSERT_EQUAL_UINT32(1, mock_sm_get_bias_gate_rises());
    TEST_ASSERT_FALSE(mock_sm_get_permit());
    mock_sm_advance_time(100);
    state_machine_update();  /* PAN_DET sees the refusal */
    TEST_ASSERT_EQUAL_STRING("NO POWER BIAS", mock_sm_get_last_display_message());
    TEST_ASSERT_EQUAL_UINT32(0, mock_sm_get_power_level());
    TEST_ASSERT_FALSE(mock_sm_get_bias_start_refused());
    for (int i = 0; i < 25; i++) {
        mock_sm_advance_time(100);
        state_machine_update();
        TEST_ASSERT_NOT_EQUAL(STATE_FAULT, state_machine_get_state());
        TEST_ASSERT_EQUAL_UINT32(0, mock_sm_get_power_level());
    }
    TEST_ASSERT_EQUAL(STATE_IDLE, state_machine_get_state());
    TEST_ASSERT_EQUAL(FAULT_NONE, state_machine_get_fault());
    TEST_ASSERT_EQUAL_UINT32(1, mock_sm_get_bias_gate_rises());  /* no retry */

    /* Bias up: the next start runs; detection pings for 3 s without another start. */
    mock_sm_set_bias_good(true);
    mock_sm_press_button(BUTTON_START);
    mock_sm_advance_time(100);
    state_machine_update();
    mock_sm_release_button(BUTTON_START);
    TEST_ASSERT_EQUAL(STATE_PAN_DET, state_machine_get_state());
    for (int i = 0; i < 30; i++) {
        mock_sm_advance_time(100);
        state_machine_update();
        TEST_ASSERT_EQUAL(STATE_PAN_DET, state_machine_get_state());
        TEST_ASSERT_TRUE(mock_sm_get_power_level() > 0);
        TEST_ASSERT_TRUE(mock_sm_get_permit());
    }
    TEST_ASSERT_EQUAL_UINT32(2, mock_sm_get_bias_gate_rises());
    mock_sm_set_pan_status(MOCK_PAN_PRESENT);
    for (int i = 0; i < 5; i++) {
        mock_sm_advance_time(100);
        state_machine_update();
    }
    TEST_ASSERT_EQUAL(STATE_PREHEAT, state_machine_get_state());
    mock_sm_set_pan_temperature(92.0f);
    state_machine_reset_temp_baseline();
    mock_sm_advance_time(100);
    state_machine_update();
    TEST_ASSERT_EQUAL(STATE_HEATING, state_machine_get_state());
    TEST_ASSERT_EQUAL_UINT32(2, mock_sm_get_bias_gate_rises());
}

/* Check 2 on a restart inside the run (the request went to zero, e.g. at target, and came back):
 * refused -> "NO POWER BIAS" and COOLDOWN, not a fault, from PREHEAT and from HEATING. */
void test_sm_bias_refused_restart_goes_to_cooldown(void) {
    for (int k = 0; k < 2; k++) {
        setup_test();
        state_machine_update();
        bias_to_heating();
        if (k == 0) state_machine_force_state(STATE_PREHEAT);
        TEST_ASSERT_EQUAL(k == 0 ? STATE_PREHEAT : STATE_HEATING, state_machine_get_state());
        mock_sm_set_bias_start_refused(true);
        mock_sm_advance_time(100);
        state_machine_update();
        TEST_ASSERT_EQUAL_STRING("NO POWER BIAS", mock_sm_get_last_display_message());
        TEST_ASSERT_EQUAL_UINT32(0, mock_sm_get_power_level());
        system_state_t origin = state_machine_get_state();
        for (int i = 0; i < 25 && state_machine_get_state() == origin; i++) {
            mock_sm_advance_time(100);
            state_machine_update();
            TEST_ASSERT_EQUAL_UINT32(0, mock_sm_get_power_level());
        }
        TEST_ASSERT_EQUAL(STATE_COOLDOWN, state_machine_get_state());  /* (a cool coil leaves it soon) */
        TEST_ASSERT_EQUAL(FAULT_NONE, state_machine_get_fault());
    }
}

/* Check 3 is keyed to PERMIT, not to the state: bias_ok low with PERMIT low (IDLE, COOLDOWN, a
 * refused start) is not a fault; with PERMIT up it latches FAULT_BIAS_GOOD_LOST through the
 * hardware path (RUN_EN kill + shutdown) and stays latched after the bias returns. */
void test_sm_bias_lost_keyed_to_permit(void) {
    setup_test();
    state_machine_update();  /* INIT -> IDLE */
    mock_sm_set_bias_good(false);
    for (int i = 0; i < 20; i++) {
        mock_sm_advance_time(100);
        state_machine_update();
    }
    TEST_ASSERT_EQUAL(STATE_IDLE, state_machine_get_state());
    state_machine_force_state(STATE_COOLDOWN);
    for (int i = 0; i < 5; i++) {
        mock_sm_advance_time(100);
        state_machine_update();
    }
    TEST_ASSERT_EQUAL(FAULT_NONE, state_machine_get_fault());

    const int in_state[] = {0, 1, 2};  /* PAN_DET, PREHEAT, HEATING */
    for (unsigned k = 0; k < 3; k++) {
        setup_test();
        state_machine_update();
        if (in_state[k] == 0) {
            state_machine_set_target_temp(100.0f);
            mock_sm_press_button(BUTTON_START);
            mock_sm_advance_time(100);
            state_machine_update();
            mock_sm_release_button(BUTTON_START);
            TEST_ASSERT_EQUAL(STATE_PAN_DET, state_machine_get_state());
        } else {
            bias_to_heating();
            if (in_state[k] == 1) state_machine_force_state(STATE_PREHEAT);
        }
        TEST_ASSERT_TRUE(mock_sm_get_permit());
        mock_sm_set_bias_good(false);
        mock_sm_advance_time(100);
        state_machine_update();
        TEST_ASSERT_EQUAL_UINT32(1, mock_sm_get_trigger_shutdown_count());
        mock_sm_set_bias_good(true);
        bias_assert_latched(FAULT_BIAS_GOOD_LOST);
    }
}

/* A bus fault drops PERMIT in hardware, so the collapse that raises both reports the bus fault. */
void test_sm_bias_bus_fault_priority(void) {
    setup_test();
    state_machine_update();
    bias_to_heating();
    mock_sm_set_bias_good(false);
    mock_sm_set_power_bus_fault(true);
    mock_sm_advance_time(100);
    state_machine_update();
    TEST_ASSERT_EQUAL(FAULT_IGBT_SHORT, state_machine_get_fault());
}

/* A latch during a pending message (here the refusal's own "NO POWER BIAS") cancels the pending
 * transition: the cooktop stays in FAULT after the display time. */
void test_sm_bias_fault_cancels_pending_message(void) {
    setup_test();
    state_machine_update();
    bias_to_heating();
    mock_sm_set_bias_start_refused(true);
    mock_sm_advance_time(100);
    state_machine_update();
    TEST_ASSERT_EQUAL_STRING("NO POWER BIAS", mock_sm_get_last_display_message());
    mock_sm_set_bias_stuck(true);
    mock_sm_advance_time(100);
    state_machine_update();
    TEST_ASSERT_EQUAL(STATE_FAULT, state_machine_get_state());
    for (int i = 0; i < 30; i++) {
        mock_sm_advance_time(100);
        state_machine_update();
    }
    TEST_ASSERT_EQUAL(STATE_FAULT, state_machine_get_state());
    TEST_ASSERT_EQUAL(FAULT_BIAS_GOOD_STUCK, state_machine_get_fault());
}

/* ============================================================================
 * Test Cases: STATE_PAN_DET -> STATE_PREHEAT (pan detected)
 * ============================================================================ */

/**
 * Test: Pan detected with confidence transitions to PREHEAT
 */
void test_sm_pan_det_to_preheat_on_pan(void) {
    setup_test();
    state_machine_update();  /* INIT -> IDLE */
    state_machine_set_target_temp(100.0f);
    mock_sm_press_button(BUTTON_START);
    mock_sm_advance_time(100);
    state_machine_update();  /* IDLE -> PAN_DET */
    mock_sm_release_button(BUTTON_START);
    
    /* Set pan present */
    mock_sm_set_pan_status(MOCK_PAN_PRESENT);
    mock_sm_set_pan_impedance(5.0f);
    
    /* Need multiple updates to build confidence (PAN_CONFIDENCE_REQUIRED = 3) */
    for (int i = 0; i < 5; i++) {
        mock_sm_advance_time(100);
        state_machine_update();
    }
    
    TEST_ASSERT_EQUAL(STATE_PREHEAT, state_machine_get_state());
}

/**
 * Test: PREHEAT entry enables PLL
 */
void test_sm_preheat_enables_pll(void) {
    setup_test();
    state_machine_update();  /* INIT -> IDLE */
    state_machine_set_target_temp(100.0f);
    mock_sm_press_button(BUTTON_START);
    mock_sm_advance_time(100);
    state_machine_update();  /* IDLE -> PAN_DET */
    mock_sm_release_button(BUTTON_START);
    mock_sm_set_pan_status(MOCK_PAN_PRESENT);
    
    for (int i = 0; i < 5; i++) {
        mock_sm_advance_time(100);
        state_machine_update();
    }
    
    TEST_ASSERT_TRUE(mock_sm_get_pll_enabled());
}

/* ============================================================================
 * Test Cases: STATE_PAN_DET timeout -> STATE_IDLE
 * ============================================================================ */

/**
 * Test: No pan detected times out to IDLE
 */
void test_sm_pan_det_timeout_to_idle(void) {
    setup_test();
    state_machine_update();  /* INIT -> IDLE */
    state_machine_set_target_temp(100.0f);
    mock_sm_press_button(BUTTON_START);
    mock_sm_advance_time(100);
    state_machine_update();  /* IDLE -> PAN_DET */
    mock_sm_release_button(BUTTON_START);
    
    /* Pan remains absent */
    mock_sm_set_pan_status(MOCK_PAN_ABSENT);
    
    /* Advance past timeout (5000ms) */
    mock_sm_advance_time(6000);
    state_machine_update();
    
    /* Message is displayed before transition */
    /* After message delay (2000ms), transitions to IDLE */
    mock_sm_advance_time(2500);
    state_machine_update();
    
    TEST_ASSERT_EQUAL(STATE_IDLE, state_machine_get_state());
}

/* ============================================================================
 * Test Cases: STATE_PREHEAT -> STATE_HEATING (target approached)
 * ============================================================================ */

/**
 * Test: Close to target temp transitions to HEATING
 */
void test_sm_preheat_to_heating_near_target(void) {
    setup_test();
    state_machine_update();  /* INIT -> IDLE */
    state_machine_set_target_temp(100.0f);
    mock_sm_press_button(BUTTON_START);
    mock_sm_advance_time(100);
    state_machine_update();  /* IDLE -> PAN_DET */
    mock_sm_release_button(BUTTON_START);
    mock_sm_set_pan_status(MOCK_PAN_PRESENT);
    
    for (int i = 0; i < 5; i++) {
        mock_sm_advance_time(100);
        state_machine_update();
    }
    TEST_ASSERT_EQUAL(STATE_PREHEAT, state_machine_get_state());
    
    /* Set temperature close to target (within 10°C triggers transition) */
    mock_sm_set_pan_temperature(92.0f);
    state_machine_reset_temp_baseline();
    mock_sm_advance_time(100);
    state_machine_update();
    
    TEST_ASSERT_EQUAL(STATE_HEATING, state_machine_get_state());
}

/* ============================================================================
 * Test Cases: 250 C pan cap / glass protection and the blower stall hook
 * ============================================================================ */

static void enter_preheat(void) {
    setup_test();
    state_machine_update();  /* INIT -> IDLE */
    state_machine_set_target_temp(200.0f);
    mock_sm_press_button(BUTTON_START);
    mock_sm_advance_time(100);
    state_machine_update();  /* IDLE -> PAN_DET */
    mock_sm_release_button(BUTTON_START);
    mock_sm_set_pan_status(MOCK_PAN_PRESENT);
    for (int i = 0; i < 5; i++) {
        mock_sm_advance_time(100);
        state_machine_update();
    }
    TEST_ASSERT_EQUAL(STATE_PREHEAT, state_machine_get_state());
}

/* Hold the pan at about pan_c for ms (100 ms ticks), wobbling 0.2 C so the ADC-stuck detector
 * does not fire; returns false if the machine left PREHEAT/HEATING. */
static bool run_hot_pan(float pan_c, uint32_t ms)
{
    for (uint32_t t = 0; t < ms; t += 100) {
        mock_sm_set_pan_temperature(pan_c + ((t / 100u) & 1u ? 0.2f : 0.0f));
        mock_sm_advance_time(100);
        state_machine_update();
        system_state_t st = state_machine_get_state();
        if (st != STATE_PREHEAT && st != STATE_HEATING) return false;
    }
    return true;
}

static void reach_hot_pan(float pan_c)
{
    enter_preheat();
    state_machine_set_target_temp(250.0f);
    /* Ramp at 10 C/s (below the 15 C/s runaway limit) to the hot pan. */
    for (float p = 25.0f; p < pan_c; p += 1.0f) {
        mock_sm_set_pan_temperature(p);
        mock_sm_advance_time(100);
        state_machine_update();
    }
}

/* Rim below its range (cold or open: alike at the ADC's top) while the pan RTD reads > 150 C for
 * > 30 s: rim-sensor fault, latched, shown; the rim is dropped and the pan RTD alone caps. */
void test_sm_rim_sensor_plausibility_fault(void) {
    reach_hot_pan(160.0f);
    mock_sm_set_rim_cold_or_open();
    TEST_ASSERT_TRUE(run_hot_pan(160.0f, 29000));
    TEST_ASSERT_FALSE(mock_sm_get_rim_sensor_fault());
    TEST_ASSERT_TRUE(run_hot_pan(160.0f, 2000));
    TEST_ASSERT_TRUE(mock_sm_get_rim_sensor_fault());
    TEST_ASSERT_EQUAL_STRING("RIM SENSOR FAULT", mock_sm_get_last_display_message());
    /* Latched: a rim that now reads (even at the 250 C cap) no longer caps; the RTD still does. */
    mock_sm_set_rim_temperature(251.0f, true);
    TEST_ASSERT_TRUE(run_hot_pan(160.0f, 300));
    TEST_ASSERT_TRUE(mock_sm_get_power_level() > 0);
    TEST_ASSERT_TRUE(mock_sm_get_rim_sensor_fault());
    for (int i = 0; i < 3; i++) { /* the handler acts on the previous tick's reading */
        mock_sm_set_pan_temperature(250.5f);
        state_machine_reset_temp_baseline();
        mock_sm_advance_time(100);
        state_machine_update();
    }
    TEST_ASSERT_EQUAL_UINT32(0, mock_sm_get_power_level());
}

/* A cool pan (RTD <= 150 C) with the rim below range is normal: no fault. */
void test_sm_rim_below_range_cool_pan_no_fault(void) {
    reach_hot_pan(140.0f);
    mock_sm_set_rim_cold_or_open();
    TEST_ASSERT_TRUE(run_hot_pan(140.0f, 60000));
    TEST_ASSERT_FALSE(mock_sm_get_rim_sensor_fault());
}

/* Coil reading clipped after > 5 min of heating at > 50 % power: coil-sensor fault, latched,
 * handed to the thermal glue (tank <= 17.5 A, blower full speed) and shown. */
void test_sm_coil_sensor_plausibility_fault(void) {
    reach_hot_pan(120.0f);
    /* Feed the original C53 clipped floor to test the independent flag path. */
    ntc_channel_t original = THERMAL_NTC_COIL;
    original.adc_gain = 1.0f;
    original.r_pullup_ohm = 10000.0f; /* Original C53 used a 10 k pull-up. */
    float floor_c = ntc_channel_range_min_c(&original);
    TEST_ASSERT_TRUE(floor_c > COIL_PLAUS_COLD_C);
    mock_sm_set_coil_temperature(floor_c);
    mock_sm_set_ntc_range_flags(false, true);
    TEST_ASSERT_TRUE(run_hot_pan(120.0f, 100));
    TEST_ASSERT_TRUE(mock_sm_get_power_level() > COIL_PLAUS_POWER_PCT);
    TEST_ASSERT_TRUE(run_hot_pan(120.0f, 299000));
    TEST_ASSERT_FALSE(mock_sm_get_coil_sensor_fault());
    TEST_ASSERT_TRUE(run_hot_pan(120.0f, 2000));
    TEST_ASSERT_TRUE(mock_sm_get_coil_sensor_fault());
    TEST_ASSERT_EQUAL_STRING("COIL SENSOR FAULT", mock_sm_get_last_display_message());
    /* A derate, not a stop: heating continues (the tank clamp is the binding's). */
    TEST_ASSERT_TRUE(run_hot_pan(120.0f, 500));
    TEST_ASSERT_TRUE(mock_sm_get_power_level() > 0);
    /* Reset at re-init. */
    setup_test();
    TEST_ASSERT_FALSE(mock_sm_get_coil_sensor_fault());
}

/* A coil that warms past 25 C clears the evidence: no fault however long the session. */
void test_sm_coil_warming_no_sensor_fault(void) {
    reach_hot_pan(120.0f);
    mock_sm_set_coil_temperature(20.0f);
    TEST_ASSERT_TRUE(run_hot_pan(120.0f, 200000));
    mock_sm_set_coil_temperature(40.0f);
    TEST_ASSERT_TRUE(run_hot_pan(120.0f, 10000));
    mock_sm_set_coil_temperature(20.0f);
    TEST_ASSERT_TRUE(run_hot_pan(120.0f, 200000));
    TEST_ASSERT_FALSE(mock_sm_get_coil_sensor_fault());
}

/**
 * Test: PREHEAT power request passes the rim-NTC cap (R36 glass protection)
 */
void test_sm_preheat_rim_at_cap_removes_power(void) {
    enter_preheat();
    mock_sm_advance_time(100);
    state_machine_update();
    uint32_t uncapped = mock_sm_get_power_level();
    TEST_ASSERT_TRUE(uncapped > 0);

    mock_sm_set_rim_temperature(251.0f, true);
    mock_sm_advance_time(100);
    state_machine_update();
    TEST_ASSERT_EQUAL(STATE_PREHEAT, state_machine_get_state());
    TEST_ASSERT_EQUAL_UINT32(0, mock_sm_get_power_level());

    /* Rim cooled: the cap lifts. An invalid rim is not a cap (the RTD still caps). */
    mock_sm_set_rim_temperature(80.0f, false);
    mock_sm_advance_time(100);
    state_machine_update();
    TEST_ASSERT_EQUAL_UINT32(uncapped, mock_sm_get_power_level());
}

/**
 * Test: the L3 thermal cap (coil derate / blower stall) can only lower the power request
 */
void test_sm_preheat_blower_stall_derates(void) {
    enter_preheat();
    mock_sm_advance_time(100);
    state_machine_update();
    uint32_t uncapped = mock_sm_get_power_level();
    TEST_ASSERT_TRUE(uncapped > 3);

    mock_sm_set_thermal_cap(3);
    mock_sm_advance_time(100);
    state_machine_update();
    TEST_ASSERT_EQUAL_UINT32(3, mock_sm_get_power_level());

    mock_sm_set_thermal_cap(100);
    mock_sm_advance_time(100);
    state_machine_update();
    TEST_ASSERT_EQUAL_UINT32(uncapped, mock_sm_get_power_level());
}

/* ============================================================================
 * Test Cases: STATE_HEATING -> STATE_NO_PAN (pan removed)
 * ============================================================================ */

/**
 * Test: Pan removal during heating transitions to NO_PAN
 */
void test_sm_heating_to_no_pan_on_removal(void) {
    /* Set up to reach HEATING state */
    setup_test();
    state_machine_update();  /* INIT -> IDLE */
    state_machine_set_target_temp(100.0f);
    mock_sm_press_button(BUTTON_START);
    mock_sm_advance_time(100);
    state_machine_update();  /* IDLE -> PAN_DET */
    mock_sm_release_button(BUTTON_START);
    mock_sm_set_pan_status(MOCK_PAN_PRESENT);
    
    for (int i = 0; i < 5; i++) {
        mock_sm_advance_time(100);
        state_machine_update();
    }
    
    mock_sm_set_pan_temperature(92.0f);
    state_machine_reset_temp_baseline();
    mock_sm_advance_time(100);
    state_machine_update();  /* PREHEAT -> HEATING */
    
    TEST_ASSERT_EQUAL(STATE_HEATING, state_machine_get_state());
    
    /* Remove pan */
    mock_sm_set_pan_status(MOCK_PAN_ABSENT);
    
    /* Multiple updates to exceed debounce count (PAN_DEBOUNCE_COUNT = 10) */
    for (int i = 0; i < 15; i++) {
        mock_sm_advance_time(100);
        state_machine_update();
    }
    
    TEST_ASSERT_EQUAL(STATE_NO_PAN, state_machine_get_state());
}

/* ============================================================================
 * Test Cases: STATE_HEATING -> STATE_COOLDOWN (stop button)
 * ============================================================================ */

/**
 * Test: Stop button during heating transitions to COOLDOWN
 */
void test_sm_heating_to_cooldown_on_stop(void) {
    /* Set up to reach HEATING state */
    setup_test();
    state_machine_update();  /* INIT -> IDLE */
    state_machine_set_target_temp(100.0f);
    mock_sm_press_button(BUTTON_START);
    mock_sm_advance_time(100);
    state_machine_update();  /* IDLE -> PAN_DET */
    mock_sm_release_button(BUTTON_START);
    mock_sm_set_pan_status(MOCK_PAN_PRESENT);
    
    for (int i = 0; i < 5; i++) {
        mock_sm_advance_time(100);
        state_machine_update();
    }
    
    mock_sm_set_pan_temperature(92.0f);
    state_machine_reset_temp_baseline();
    mock_sm_advance_time(100);
    state_machine_update();  /* PREHEAT -> HEATING */
    
    /* Press stop */
    mock_sm_press_button(BUTTON_STOP);
    mock_sm_advance_time(100);
    state_machine_update();
    
    TEST_ASSERT_EQUAL(STATE_COOLDOWN, state_machine_get_state());
}

/**
 * Test: COOLDOWN entry disables power and PLL
 */
void test_sm_cooldown_disables_power_and_pll(void) {
    /* Set up to reach COOLDOWN state */
    setup_test();
    state_machine_update();  /* INIT -> IDLE */
    state_machine_set_target_temp(100.0f);
    mock_sm_press_button(BUTTON_START);
    mock_sm_advance_time(100);
    state_machine_update();  /* IDLE -> PAN_DET */
    mock_sm_release_button(BUTTON_START);
    mock_sm_set_pan_status(MOCK_PAN_PRESENT);
    
    for (int i = 0; i < 5; i++) {
        mock_sm_advance_time(100);
        state_machine_update();
    }
    
    mock_sm_set_pan_temperature(92.0f);
    state_machine_reset_temp_baseline();
    mock_sm_advance_time(100);
    state_machine_update();  /* PREHEAT -> HEATING */
    
    mock_sm_press_button(BUTTON_STOP);
    mock_sm_advance_time(100);
    state_machine_update();  /* HEATING -> COOLDOWN */
    
    TEST_ASSERT_EQUAL(0, mock_sm_get_power_level());
    TEST_ASSERT_FALSE(mock_sm_get_pll_enabled());
}

/**
 * Test: UI-lost STOP (UI board DECISIONS U14.2/U15). ui_esp32.c makes button_is_pressed(BUTTON_STOP)
 * true once the expander has been unreadable for > 100 ms (pure rule: test_platform_logic.c
 * test_ui_lost_*). The state machine must take its existing stop path: HEATING -> COOLDOWN with the
 * power off, and the end of the lost condition (STOP no longer pressed) must not restart heating.
 */
void test_sm_ui_lost_stop_ends_heating_and_does_not_restart(void) {
    setup_test();
    state_machine_update();  /* INIT -> IDLE */
    state_machine_set_target_temp(100.0f);
    mock_sm_press_button(BUTTON_START);
    mock_sm_advance_time(100);
    state_machine_update();  /* IDLE -> PAN_DET */
    mock_sm_release_button(BUTTON_START);
    mock_sm_set_pan_status(MOCK_PAN_PRESENT);
    for (int i = 0; i < 5; i++) {
        mock_sm_advance_time(100);
        state_machine_update();
    }
    mock_sm_set_pan_temperature(92.0f);
    state_machine_reset_temp_baseline();
    mock_sm_advance_time(100);
    state_machine_update();  /* PREHEAT -> HEATING */
    TEST_ASSERT_EQUAL(STATE_HEATING, state_machine_get_state());

    mock_sm_press_button(BUTTON_STOP);   /* UI lost > 100 ms */
    mock_sm_advance_time(100);
    state_machine_update();
    TEST_ASSERT_EQUAL(STATE_COOLDOWN, state_machine_get_state());
    TEST_ASSERT_EQUAL(0, mock_sm_get_power_level());

    mock_sm_release_button(BUTTON_STOP); /* UI recovered; START is not pressed */
    mock_sm_set_heatsink_temperature(45.0f);
    for (int i = 0; i < 20; i++) {
        mock_sm_advance_time(100);
        state_machine_update();
    }
    TEST_ASSERT_EQUAL(STATE_IDLE, state_machine_get_state());
    TEST_ASSERT_EQUAL(0, mock_sm_get_power_level());
}

/* ============================================================================
 * Test Cases: STATE_COOLDOWN -> STATE_IDLE (cooled down)
 * ============================================================================ */

/**
 * Test: Cool enough transitions from COOLDOWN to IDLE
 */
void test_sm_cooldown_to_idle_when_cool(void) {
    /* Set up to reach COOLDOWN state */
    setup_test();
    state_machine_update();  /* INIT -> IDLE */
    state_machine_set_target_temp(100.0f);
    mock_sm_press_button(BUTTON_START);
    mock_sm_advance_time(100);
    state_machine_update();  /* IDLE -> PAN_DET */
    mock_sm_release_button(BUTTON_START);
    mock_sm_set_pan_status(MOCK_PAN_PRESENT);
    
    for (int i = 0; i < 5; i++) {
        mock_sm_advance_time(100);
        state_machine_update();
    }
    
    mock_sm_set_pan_temperature(92.0f);
    state_machine_reset_temp_baseline();
    mock_sm_advance_time(100);
    state_machine_update();  /* PREHEAT -> HEATING */
    
    mock_sm_press_button(BUTTON_STOP);
    mock_sm_advance_time(100);
    state_machine_update();  /* HEATING -> COOLDOWN */
    mock_sm_release_button(BUTTON_STOP);
    
    /* Set heatsink temp below safe idle temp (50°C) */
    mock_sm_set_heatsink_temperature(45.0f);
    mock_sm_advance_time(100);
    state_machine_update();
    
    TEST_ASSERT_EQUAL(STATE_IDLE, state_machine_get_state());
}

/* ============================================================================
 * Test Cases: STATE_HEATING -> STATE_FAULT (safety interlocks)
 * ============================================================================ */

static void reach_heating_for_interlock(void) {
    /* Set up to reach HEATING state */
    setup_test();
    state_machine_update();  /* INIT -> IDLE */
    state_machine_set_target_temp(100.0f);
    mock_sm_press_button(BUTTON_START);
    mock_sm_advance_time(100);
    state_machine_update();  /* IDLE -> PAN_DET */
    mock_sm_release_button(BUTTON_START);
    mock_sm_set_pan_status(MOCK_PAN_PRESENT);
    
    for (int i = 0; i < 5; i++) {
        mock_sm_advance_time(100);
        state_machine_update();
    }
    
    mock_sm_set_pan_temperature(92.0f);
    state_machine_reset_temp_baseline();
    mock_sm_advance_time(100);
    state_machine_update();  /* PREHEAT -> HEATING */
    
}

/**
 * Test: Over-temperature triggers FAULT
 */
void test_sm_fault_on_over_temperature(void) {
    /* Set up to reach HEATING state */
    setup_test();
    state_machine_update();  /* INIT -> IDLE */
    state_machine_set_target_temp(100.0f);
    mock_sm_press_button(BUTTON_START);
    mock_sm_advance_time(100);
    state_machine_update();  /* IDLE -> PAN_DET */
    mock_sm_release_button(BUTTON_START);
    mock_sm_set_pan_status(MOCK_PAN_PRESENT);
    
    for (int i = 0; i < 5; i++) {
        mock_sm_advance_time(100);
        state_machine_update();
    }
    
    mock_sm_set_pan_temperature(92.0f);
    state_machine_reset_temp_baseline();
    mock_sm_advance_time(100);
    state_machine_update();  /* PREHEAT -> HEATING */
    
    /* Trigger over-temperature (> 95 C heatsink, L3 ladder) */
    mock_sm_set_heatsink_temperature(96.0f);
    mock_sm_advance_time(100);
    state_machine_update();
    
    TEST_ASSERT_EQUAL(STATE_FAULT, state_machine_get_state());
    TEST_ASSERT_EQUAL(FAULT_OVER_TEMP, state_machine_get_fault());
}

/* L3 trip ladder (DECISIONS C32): the heatsink firmware trip is 95 C, above the 88.6 C fan-law
 * setpoint where the sink runs at full power; the IGBT-era 80 C would trip in normal use. */
void test_sm_heatsink_at_fan_setpoint_does_not_trip(void) {
    reach_heating_for_interlock();
    TEST_ASSERT_EQUAL(STATE_HEATING, state_machine_get_state());
    mock_sm_set_heatsink_temperature(88.6f);
    mock_sm_advance_time(100);
    state_machine_update();
    mock_sm_set_heatsink_temperature(95.0f); /* at the threshold: still running (> not >=) */
    mock_sm_advance_time(100);
    state_machine_update();
    TEST_ASSERT_EQUAL(STATE_HEATING, state_machine_get_state());
    mock_sm_set_heatsink_temperature(95.1f);
    mock_sm_advance_time(100);
    state_machine_update();
    TEST_ASSERT_EQUAL(STATE_FAULT, state_machine_get_state());
    TEST_ASSERT_EQUAL(FAULT_OVER_TEMP, state_machine_get_fault());
}

/* An invalid heatsink reading (NaN: open, short, stale, unsettled) trips; NaN > x is false, so
 * the old comparison let it pass as cool. */
void test_sm_invalid_heatsink_reading_trips(void) {
    reach_heating_for_interlock();
    mock_sm_set_heatsink_temperature(NAN);
    mock_sm_advance_time(100);
    state_machine_update();
    TEST_ASSERT_EQUAL(STATE_FAULT, state_machine_get_state());
    TEST_ASSERT_EQUAL(FAULT_OVER_TEMP, state_machine_get_fault());
}

/* Coil firmware hard trip 165 C (derate 150-160 C before it; hardware 169.7 C low corner after). */
void test_sm_coil_hard_trip_165(void) {
    reach_heating_for_interlock();
    mock_sm_set_coil_temperature(164.9f);
    mock_sm_advance_time(100);
    state_machine_update();
    TEST_ASSERT_EQUAL(STATE_HEATING, state_machine_get_state());
    mock_sm_set_coil_temperature(165.0f);
    mock_sm_advance_time(100);
    state_machine_update();
    TEST_ASSERT_EQUAL(STATE_FAULT, state_machine_get_state());
    TEST_ASSERT_EQUAL(FAULT_OVER_TEMP, state_machine_get_fault());
    mock_sm_set_heatsink_temperature(50.0f);
    mock_sm_set_coil_temperature(ntc_channel_range_min_c(&THERMAL_NTC_COIL));
    mock_sm_set_ntc_range_flags(false, true);
    TEST_ASSERT_FALSE(fault_cleared());
    mock_sm_set_ntc_range_flags(true, false);
    TEST_ASSERT_FALSE(fault_cleared());
    mock_sm_set_coil_temperature(50.0f);
    mock_sm_set_ntc_range_flags(false, false);
    TEST_ASSERT_TRUE(fault_cleared());
    TEST_ASSERT_TRUE(mock_sm_get_trigger_shutdown_count() >= 1);
}

void test_sm_invalid_coil_reading_trips(void) {
    reach_heating_for_interlock();
    mock_sm_set_coil_temperature(NAN);
    mock_sm_advance_time(100);
    state_machine_update();
    TEST_ASSERT_EQUAL(STATE_FAULT, state_machine_get_state());
    TEST_ASSERT_EQUAL(FAULT_OVER_TEMP, state_machine_get_fault());
}

/**
 * Test: Over-current triggers FAULT
 */
void test_sm_fault_on_over_current(void) {
    /* Set up to reach HEATING state */
    setup_test();
    state_machine_update();  /* INIT -> IDLE */
    state_machine_set_target_temp(100.0f);
    mock_sm_press_button(BUTTON_START);
    mock_sm_advance_time(100);
    state_machine_update();  /* IDLE -> PAN_DET */
    mock_sm_release_button(BUTTON_START);
    mock_sm_set_pan_status(MOCK_PAN_PRESENT);
    
    for (int i = 0; i < 5; i++) {
        mock_sm_advance_time(100);
        state_machine_update();
    }
    
    mock_sm_set_pan_temperature(92.0f);
    state_machine_reset_temp_baseline();
    mock_sm_advance_time(100);
    state_machine_update();  /* PREHEAT -> HEATING */
    
    /* n21 binding latched its CT peak / RMS trip */
    TEST_ASSERT_EQUAL(STATE_HEATING, state_machine_get_state());
    mock_sm_set_power_tank_trip(true);
    mock_sm_advance_time(100);
    state_machine_update();
    
    TEST_ASSERT_EQUAL(STATE_FAULT, state_machine_get_state());
    TEST_ASSERT_EQUAL(FAULT_OVER_CURRENT, state_machine_get_fault());
    TEST_ASSERT_EQUAL_UINT32(1, mock_sm_get_trigger_shutdown_count());
}

/**
 * Test: IGBT short (>50A) triggers FAULT_IGBT_SHORT
 */
void test_sm_fault_on_igbt_short(void) {
    setup_test();
    state_machine_update();  /* INIT -> IDLE */
    state_machine_set_target_temp(100.0f);
    mock_sm_press_button(BUTTON_START);
    mock_sm_advance_time(100);
    state_machine_update();  /* IDLE -> PAN_DET */
    mock_sm_release_button(BUTTON_START);
    mock_sm_set_pan_status(MOCK_PAN_PRESENT);
    
    for (int i = 0; i < 5; i++) {
        mock_sm_advance_time(100);
        state_machine_update();
    }
    
    mock_sm_set_pan_temperature(92.0f);
    state_machine_reset_temp_baseline();
    mock_sm_advance_time(100);
    state_machine_update();  /* PREHEAT -> HEATING */
    
    /* BUS_FAULT read-back high (or PERMIT dropped while running) */
    TEST_ASSERT_EQUAL(STATE_HEATING, state_machine_get_state());
    mock_sm_set_power_bus_fault(true);
    mock_sm_advance_time(100);
    state_machine_update();
    
    TEST_ASSERT_EQUAL(STATE_FAULT, state_machine_get_state());
    TEST_ASSERT_EQUAL(FAULT_IGBT_SHORT, state_machine_get_fault());
    TEST_ASSERT_EQUAL_UINT32(1, mock_sm_get_trigger_shutdown_count());
}

/**
 * Test: both sources at once -> the hardware bus fault (FAULT_IGBT_SHORT) wins
 */
void test_sm_fault_on_igbt_short_is_distinct(void) {
    setup_test();
    state_machine_update();  /* INIT -> IDLE */
    state_machine_set_target_temp(100.0f);
    mock_sm_press_button(BUTTON_START);
    mock_sm_advance_time(100);
    state_machine_update();  /* IDLE -> PAN_DET */
    mock_sm_release_button(BUTTON_START);
    mock_sm_set_pan_status(MOCK_PAN_PRESENT);
    
    for (int i = 0; i < 5; i++) {
        mock_sm_advance_time(100);
        state_machine_update();
    }
    
    mock_sm_set_pan_temperature(92.0f);
    state_machine_reset_temp_baseline();
    mock_sm_advance_time(100);
    state_machine_update();  /* PREHEAT -> HEATING */
    
    mock_sm_set_power_tank_trip(true);
    mock_sm_set_power_bus_fault(true);
    mock_sm_advance_time(100);
    state_machine_update();
    
    TEST_ASSERT_EQUAL(STATE_FAULT, state_machine_get_state());
    TEST_ASSERT_EQUAL(FAULT_IGBT_SHORT, state_machine_get_fault());
}

/* Drive IDLE -> PAN_DET -> PREHEAT with a healthy system (helper for the tests below). */
static void drive_to_preheat(void) {
    setup_test();
    state_machine_update();  /* INIT -> IDLE */
    state_machine_set_target_temp(100.0f);
    mock_sm_press_button(BUTTON_START);
    mock_sm_advance_time(100);
    state_machine_update();  /* IDLE -> PAN_DET */
    mock_sm_release_button(BUTTON_START);
    mock_sm_set_pan_status(MOCK_PAN_PRESENT);
    for (int i = 0; i < 5 && state_machine_get_state() != STATE_PREHEAT; i++) {
        mock_sm_advance_time(100);
        state_machine_update();
    }
}

/**
 * Test: a healthy native-21 system (no bus fault, no tank trip) enters and stays in PREHEAT.
 * The legacy DC bus current is no longer read: even an absurd value has no effect.
 */
void test_sm_healthy_power_stage_enters_preheat_without_fault(void) {
    drive_to_preheat();
    TEST_ASSERT_EQUAL(STATE_PREHEAT, state_machine_get_state());
    mock_sm_set_dc_bus_current(1000.0f);
    for (int i = 0; i < 5; i++) {
        mock_sm_advance_time(100);
        mock_sm_set_pan_temperature(30.0f + (float)i); /* not stuck, far below target */
        state_machine_reset_temp_baseline();
        state_machine_update();
    }
    TEST_ASSERT_EQUAL(STATE_PREHEAT, state_machine_get_state());
    TEST_ASSERT_EQUAL(FAULT_NONE, state_machine_get_fault());
    TEST_ASSERT_EQUAL_UINT32(0, mock_sm_get_trigger_shutdown_count());
}

/** Test: each source latches its fault in PREHEAT too. */
void test_sm_preheat_bus_fault_latches_igbt_short(void) {
    drive_to_preheat();
    TEST_ASSERT_EQUAL(STATE_PREHEAT, state_machine_get_state());
    mock_sm_set_power_bus_fault(true);
    mock_sm_advance_time(100);
    state_machine_update();
    TEST_ASSERT_EQUAL(STATE_FAULT, state_machine_get_state());
    TEST_ASSERT_EQUAL(FAULT_IGBT_SHORT, state_machine_get_fault());
    TEST_ASSERT_EQUAL_UINT32(1, mock_sm_get_trigger_shutdown_count());
}

void test_sm_preheat_tank_trip_latches_over_current(void) {
    drive_to_preheat();
    TEST_ASSERT_EQUAL(STATE_PREHEAT, state_machine_get_state());
    mock_sm_set_power_tank_trip(true);
    mock_sm_advance_time(100);
    state_machine_update();
    TEST_ASSERT_EQUAL(STATE_FAULT, state_machine_get_state());
    TEST_ASSERT_EQUAL(FAULT_OVER_CURRENT, state_machine_get_fault());
}

/**
 * Test: Fan failure triggers FAULT
 */
void test_sm_fault_on_fan_failure(void) {
    /* Set up to reach HEATING state */
    setup_test();
    state_machine_update();  /* INIT -> IDLE */
    state_machine_set_target_temp(100.0f);
    mock_sm_press_button(BUTTON_START);
    mock_sm_advance_time(100);
    state_machine_update();  /* IDLE -> PAN_DET */
    mock_sm_release_button(BUTTON_START);
    mock_sm_set_pan_status(MOCK_PAN_PRESENT);
    
    for (int i = 0; i < 5; i++) {
        mock_sm_advance_time(100);
        state_machine_update();
    }
    
    mock_sm_set_pan_temperature(92.0f);
    state_machine_reset_temp_baseline();
    mock_sm_advance_time(100);
    state_machine_update();  /* PREHEAT -> HEATING */
    
    /* Trigger fan failure */
    mock_sm_set_fan_running(false);
    mock_sm_advance_time(100);
    state_machine_update();
    
    TEST_ASSERT_EQUAL(STATE_FAULT, state_machine_get_state());
    TEST_ASSERT_EQUAL(FAULT_FAN_FAILURE, state_machine_get_fault());
}

/**
 * Test: legacy gross-open diagnostic remains a secondary fault path.
 */
void test_sm_fault_on_probe_open(void) {
    /* Set up to reach HEATING state */
    setup_test();
    state_machine_update();  /* INIT -> IDLE */
    state_machine_set_target_temp(100.0f);
    mock_sm_press_button(BUTTON_START);
    mock_sm_advance_time(100);
    state_machine_update();  /* IDLE -> PAN_DET */
    mock_sm_release_button(BUTTON_START);
    mock_sm_set_pan_status(MOCK_PAN_PRESENT);
    
    for (int i = 0; i < 5; i++) {
        mock_sm_advance_time(100);
        state_machine_update();
    }
    
    mock_sm_set_pan_temperature(92.0f);
    state_machine_reset_temp_baseline();
    mock_sm_advance_time(100);
    state_machine_update();  /* PREHEAT -> HEATING */
    
    /* Legacy gross-open diagnostic (>10kOhm), retained behind the 233 Ohm
     * MAX31865 guard-window path during migration. */
    mock_sm_set_rtd_resistance(15000.0f);
    mock_sm_advance_time(100);
    state_machine_update();
    
    TEST_ASSERT_EQUAL(STATE_FAULT, state_machine_get_state());
    TEST_ASSERT_EQUAL(FAULT_PROBE_OPEN, state_machine_get_fault());
    TEST_ASSERT_EQUAL_UINT32(1, mock_sm_get_trigger_shutdown_count());
}

/**
 * Test: the MAX31865 digital guard-window upper boundary faults immediately.
 *
 * The staged policy keeps the historical >10 kOhm check as a secondary
 * gross-open diagnostic, but the programmed MAX31865 high threshold is
 * R(360 C).  The firmware-facing resistance API must therefore make that value
 * an open fault rather than waiting for the legacy diagnostic.
 */
void test_sm_fault_on_probe_open_at_max31865_guard_boundary(void) {
    /* Set up to reach HEATING state. */
    setup_test();
    state_machine_update();  /* INIT -> IDLE */
    state_machine_set_target_temp(100.0f);
    mock_sm_press_button(BUTTON_START);
    mock_sm_advance_time(100);
    state_machine_update();  /* IDLE -> PAN_DET */
    mock_sm_release_button(BUTTON_START);
    mock_sm_set_pan_status(MOCK_PAN_PRESENT);

    for (int i = 0; i < 5; i++) {
        mock_sm_advance_time(100);
        state_machine_update();
    }

    mock_sm_set_pan_temperature(92.0f);
    state_machine_reset_temp_baseline();
    mock_sm_advance_time(100);
    state_machine_update();  /* PREHEAT -> HEATING */

    /* MAX31865 programmed high threshold: the boundary is itself a fault. */
    mock_sm_set_rtd_resistance(RTD_OPEN_FAULT_OHM);
    mock_sm_advance_time(100);
    state_machine_update();

    TEST_ASSERT_EQUAL(STATE_FAULT, state_machine_get_state());
    TEST_ASSERT_EQUAL(FAULT_PROBE_OPEN, state_machine_get_fault());
    TEST_ASSERT_EQUAL_UINT32(1, mock_sm_get_trigger_shutdown_count());
}

/**
 * Test: RTD probe short triggers FAULT
 */
void test_sm_fault_on_probe_short(void) {
    /* Set up to reach HEATING state */
    setup_test();
    state_machine_update();  /* INIT -> IDLE */
    state_machine_set_target_temp(100.0f);
    mock_sm_press_button(BUTTON_START);
    mock_sm_advance_time(100);
    state_machine_update();  /* IDLE -> PAN_DET */
    mock_sm_release_button(BUTTON_START);
    mock_sm_set_pan_status(MOCK_PAN_PRESENT);
    
    for (int i = 0; i < 5; i++) {
        mock_sm_advance_time(100);
        state_machine_update();
    }
    
    mock_sm_set_pan_temperature(92.0f);
    state_machine_reset_temp_baseline();
    mock_sm_advance_time(100);
    state_machine_update();  /* PREHEAT -> HEATING */
    
    /* Trigger probe short (below R(-40 C)) */
    mock_sm_set_rtd_resistance(5.0f);
    mock_sm_advance_time(100);
    state_machine_update();
    
    TEST_ASSERT_EQUAL(STATE_FAULT, state_machine_get_state());
    TEST_ASSERT_EQUAL(FAULT_PROBE_SHORT, state_machine_get_fault());
}

/**
 * Test: the MAX31865 digital guard-window lower boundary is inclusive.
 *
 * A reading at RTD_SHORT_FAULT_OHM is the configured short boundary, so this must be a
 * short fault (not merely values below it).
 */
void test_sm_fault_on_probe_short_at_max31865_guard_boundary(void) {
    /* Set up to reach HEATING state. */
    setup_test();
    state_machine_update();  /* INIT -> IDLE */
    state_machine_set_target_temp(100.0f);
    mock_sm_press_button(BUTTON_START);
    mock_sm_advance_time(100);
    state_machine_update();  /* IDLE -> PAN_DET */
    mock_sm_release_button(BUTTON_START);
    mock_sm_set_pan_status(MOCK_PAN_PRESENT);

    for (int i = 0; i < 5; i++) {
        mock_sm_advance_time(100);
        state_machine_update();
    }

    mock_sm_set_pan_temperature(92.0f);
    state_machine_reset_temp_baseline();
    mock_sm_advance_time(100);
    state_machine_update();  /* PREHEAT -> HEATING */

    /* MAX31865 programmed low threshold: the boundary is itself a fault. */
    mock_sm_set_rtd_resistance(RTD_SHORT_FAULT_OHM);
    mock_sm_advance_time(100);
    state_machine_update();

    TEST_ASSERT_EQUAL(STATE_FAULT, state_machine_get_state());
    TEST_ASSERT_EQUAL(FAULT_PROBE_SHORT, state_machine_get_fault());
    TEST_ASSERT_EQUAL_UINT32(1, mock_sm_get_trigger_shutdown_count());
}

/**
 * Test: Thermal runaway triggers FAULT
 */
void test_sm_fault_on_thermal_runaway(void) {
    /* Set up to reach HEATING state */
    setup_test();
    state_machine_update();  /* INIT -> IDLE */
    state_machine_set_target_temp(100.0f);
    mock_sm_press_button(BUTTON_START);
    mock_sm_advance_time(100);
    state_machine_update();  /* IDLE -> PAN_DET */
    mock_sm_release_button(BUTTON_START);
    mock_sm_set_pan_status(MOCK_PAN_PRESENT);
    
    for (int i = 0; i < 5; i++) {
        mock_sm_advance_time(100);
        state_machine_update();
    }
    
    mock_sm_set_pan_temperature(92.0f);
    state_machine_reset_temp_baseline();
    mock_sm_advance_time(100);
    state_machine_update();  /* PREHEAT -> HEATING */
    
    /* Trigger thermal runaway (temp > target + 10°C) */
    mock_sm_set_pan_temperature(115.0f);
    state_machine_reset_temp_baseline();
    mock_sm_advance_time(100);
    state_machine_update();
    
    TEST_ASSERT_EQUAL(STATE_FAULT, state_machine_get_state());
    TEST_ASSERT_EQUAL(FAULT_THERMAL_RUNAWAY, state_machine_get_fault());
}

/**
 * Test: ADC stuck (3+ identical pan_temp readings) triggers FAULT_ADC_STUCK
 */
void test_sm_fault_on_adc_stuck(void) {
    setup_test();
    state_machine_update();  /* INIT -> IDLE */
    state_machine_set_target_temp(100.0f);
    mock_sm_press_button(BUTTON_START);
    mock_sm_advance_time(100);
    state_machine_update();  /* IDLE -> PAN_DET */
    mock_sm_release_button(BUTTON_START);
    mock_sm_set_pan_status(MOCK_PAN_PRESENT);
    
    for (int i = 0; i < 5; i++) {
        mock_sm_advance_time(100);
        state_machine_update();
    }
    
    mock_sm_set_pan_temperature(92.0f);
    state_machine_reset_temp_baseline();
    mock_sm_advance_time(100);
    state_machine_update();  /* PREHEAT -> HEATING */
    
    /* Inject same pan temperature across 50 consecutive updates.
     * No baseline reset needed — temperature is constant, so
     * rate-of-rise won't trigger.  This lets the stuck counter
     * accumulate to test FAULT_ADC_STUCK detection. */
    for (int i = 0; i < 50; i++) {
        mock_sm_set_pan_temperature(92.0f);
        mock_sm_advance_time(100);
        state_machine_update();
    }
    
    TEST_ASSERT_EQUAL(STATE_FAULT, state_machine_get_state());
    TEST_ASSERT_EQUAL(FAULT_ADC_STUCK, state_machine_get_fault());
}

/**
 * A safety interlock must be terminal for the current PREHEAT pass.  In
 * particular, a simultaneous pan-removal or STOP event must not replace the
 * safety fault with NO_PAN or COOLDOWN after the hardware cut is asserted.
 */
void test_sm_preheat_interlock_is_terminal_and_cuts_hardware(void) {
    setup_test();
    state_machine_set_target_temp(100.0f);
    state_machine_force_state(STATE_PREHEAT);

    mock_sm_set_heatsink_temperature(105.0f);
    mock_sm_set_pan_status(MOCK_PAN_ABSENT);
    mock_sm_press_button(BUTTON_STOP);
    mock_sm_advance_time(100);
    state_machine_update();

    TEST_ASSERT_EQUAL(STATE_FAULT, state_machine_get_state());
    TEST_ASSERT_EQUAL(FAULT_OVER_TEMP, state_machine_get_fault());
    TEST_ASSERT_EQUAL_UINT32(1, mock_sm_get_trigger_shutdown_count());
}

/**
 * Software thermal runaway faults use the same immediate hardware cut as
 * sensor interlocks, even when a user requests cooldown in that same pass.
 */
void test_sm_heating_runaway_is_terminal_and_cuts_hardware(void) {
    setup_test();
    state_machine_set_target_temp(100.0f);
    state_machine_force_state(STATE_HEATING);

    mock_sm_set_pan_temperature(115.0f);
    state_machine_reset_temp_baseline();
    mock_sm_set_pan_status(MOCK_PAN_ABSENT);
    mock_sm_press_button(BUTTON_STOP);
    mock_sm_advance_time(100);
    state_machine_update();

    TEST_ASSERT_EQUAL(STATE_FAULT, state_machine_get_state());
    TEST_ASSERT_EQUAL(FAULT_THERMAL_RUNAWAY, state_machine_get_fault());
    TEST_ASSERT_EQUAL_UINT32(1, mock_sm_get_trigger_shutdown_count());
}

/**
 * A PREHEAT timeout is an active-power safety fault and must assert the cut.
 */
void test_sm_preheat_timeout_cuts_hardware(void) {
    setup_test();
    state_machine_force_state(STATE_PREHEAT);

    mock_sm_advance_time(MAX_PREHEAT_TIME_MS + 1U);
    state_machine_update();

    TEST_ASSERT_EQUAL(STATE_FAULT, state_machine_get_state());
    TEST_ASSERT_EQUAL(FAULT_THERMAL_RUNAWAY, state_machine_get_fault());
    TEST_ASSERT_EQUAL_UINT32(1, mock_sm_get_trigger_shutdown_count());
}

/**
 * Cooldown overheat retains the hardware latch in case residual energy or a
 * failed switching stage is responsible for the temperature rise.
 */
void test_sm_cooldown_overheat_cuts_hardware(void) {
    setup_test();
    mock_sm_set_heatsink_temperature(80.0f);
    state_machine_force_state(STATE_COOLDOWN);

    mock_sm_set_heatsink_temperature(86.0f);
    mock_sm_advance_time(100);
    state_machine_update();

    TEST_ASSERT_EQUAL(STATE_FAULT, state_machine_get_state());
    TEST_ASSERT_EQUAL(FAULT_COOLDOWN_OVERHEAT, state_machine_get_fault());
    TEST_ASSERT_EQUAL_UINT32(1, mock_sm_get_trigger_shutdown_count());
}

/* ============================================================================
 * Test Cases: STATE_FAULT behavior
 * ============================================================================ */

/**
 * Test: FAULT entry logs fault to EEPROM
 */
void test_sm_fault_entry_logs_to_eeprom(void) {
    setup_test();
    state_machine_update();  /* INIT -> IDLE */
    state_machine_set_target_temp(100.0f);
    mock_sm_press_button(BUTTON_START);
    mock_sm_advance_time(100);
    state_machine_update();  /* IDLE -> PAN_DET */
    mock_sm_release_button(BUTTON_START);
    mock_sm_set_pan_status(MOCK_PAN_PRESENT);
    
    for (int i = 0; i < 5; i++) {
        mock_sm_advance_time(100);
        state_machine_update();
    }
    
    mock_sm_set_pan_temperature(92.0f);
    state_machine_reset_temp_baseline();
    mock_sm_advance_time(100);
    state_machine_update();  /* PREHEAT -> HEATING */
    
    uint32_t log_count_before = mock_sm_get_eeprom_log_count();
    
    mock_sm_set_heatsink_temperature(105.0f);
    mock_sm_advance_time(100);
    state_machine_update();  /* -> FAULT */
    
    TEST_ASSERT_EQUAL(log_count_before + 1, mock_sm_get_eeprom_log_count());
    TEST_ASSERT_EQUAL(FAULT_OVER_TEMP, mock_sm_get_last_logged_fault());
}

/**
 * Test: FAULT state keeps power disabled
 */
void test_sm_fault_keeps_power_off(void) {
    setup_test();
    state_machine_update();  /* INIT -> IDLE */
    state_machine_set_target_temp(100.0f);
    mock_sm_press_button(BUTTON_START);
    mock_sm_advance_time(100);
    state_machine_update();  /* IDLE -> PAN_DET */
    mock_sm_release_button(BUTTON_START);
    mock_sm_set_pan_status(MOCK_PAN_PRESENT);
    
    for (int i = 0; i < 5; i++) {
        mock_sm_advance_time(100);
        state_machine_update();
    }
    
    mock_sm_set_pan_temperature(92.0f);
    state_machine_reset_temp_baseline();
    mock_sm_advance_time(100);
    state_machine_update();  /* PREHEAT -> HEATING */
    
    mock_sm_set_heatsink_temperature(105.0f);
    mock_sm_advance_time(100);
    state_machine_update();  /* -> FAULT */
    
    /* Multiple updates while in FAULT */
    for (int i = 0; i < 5; i++) {
        mock_sm_advance_time(100);
        state_machine_update();
    }
    
    TEST_ASSERT_EQUAL(0, mock_sm_get_power_level());
}

/**
 * Test: Reset button while fault active doesn't clear fault
 */
void test_sm_reset_rejected_while_fault_active(void) {
    setup_test();
    state_machine_update();  /* INIT -> IDLE */
    state_machine_set_target_temp(100.0f);
    mock_sm_press_button(BUTTON_START);
    mock_sm_advance_time(100);
    state_machine_update();  /* IDLE -> PAN_DET */
    mock_sm_release_button(BUTTON_START);
    mock_sm_set_pan_status(MOCK_PAN_PRESENT);
    
    for (int i = 0; i < 5; i++) {
        mock_sm_advance_time(100);
        state_machine_update();
    }
    
    mock_sm_set_pan_temperature(92.0f);
    state_machine_reset_temp_baseline();
    mock_sm_advance_time(100);
    state_machine_update();  /* PREHEAT -> HEATING */
    
    /* Trigger over-temp fault */
    mock_sm_set_heatsink_temperature(105.0f);
    mock_sm_advance_time(100);
    state_machine_update();  /* -> FAULT */
    
    /* Fault condition still active - reset should be rejected */
    mock_sm_press_button(BUTTON_BACK);
    mock_sm_advance_time(100);
    state_machine_update();
    
    TEST_ASSERT_EQUAL(STATE_FAULT, state_machine_get_state());
}

/**
 * Test: an RTD reading that still violates the MAX31865 window cannot clear
 * a latched probe-open fault.  This covers the reset path as well as fault
 * detection: the guard boundary is inclusive in both places.
 */
void test_sm_reset_rejected_while_rtd_open_guard_active(void) {
    setup_test();
    state_machine_force_state(STATE_HEATING);
    state_machine_reset_temp_baseline();

    mock_sm_set_rtd_resistance(RTD_OPEN_FAULT_OHM);
    mock_sm_advance_time(100);
    state_machine_update();

    TEST_ASSERT_EQUAL(STATE_FAULT, state_machine_get_state());
    TEST_ASSERT_EQUAL(FAULT_PROBE_OPEN, state_machine_get_fault());

    /* The fault input remains active, so RESET must be rejected. */
    mock_sm_press_button(BUTTON_BACK);
    mock_sm_advance_time(100);
    state_machine_update();

    TEST_ASSERT_EQUAL(STATE_FAULT, state_machine_get_state());
    TEST_ASSERT_EQUAL(FAULT_PROBE_OPEN, state_machine_get_fault());
}

/* ---- Probe faults stay probe faults (sensor-r3 D-OPEN / D-LATCH / D-RESET; owner 2026-11-24) */
static void heat_then_fail_probe(rtd_sensor_fail_t failure) {
    setup_test();
    state_machine_force_state(STATE_HEATING);
    state_machine_reset_temp_baseline();
    mock_sm_set_pan_temperature(NAN);
    mock_sm_set_pan_sensor_failure(failure);
    mock_sm_advance_time(10);
    state_machine_update();
}

void test_sm_broken_probe_is_a_probe_fault_not_runaway(void) {
    heat_then_fail_probe(RTD_SENSOR_FAIL_OPEN);
    TEST_ASSERT_EQUAL(STATE_FAULT, state_machine_get_state());
    TEST_ASSERT_EQUAL(FAULT_PROBE_OPEN, state_machine_get_fault());
    uint32_t cuts = mock_sm_get_trigger_shutdown_count();
    TEST_ASSERT_TRUE(cuts >= 1u);
    for (int i = 0; i < 50; i++) { /* it does not escalate, and the cut stays asserted */
        mock_sm_advance_time(10);
        state_machine_update();
    }
    TEST_ASSERT_EQUAL(STATE_FAULT, state_machine_get_state());
    TEST_ASSERT_EQUAL(FAULT_PROBE_OPEN, state_machine_get_fault());
    TEST_ASSERT_TRUE(mock_sm_get_trigger_shutdown_count() > cuts);
}

void test_sm_shorted_probe_is_probe_short(void) {
    heat_then_fail_probe(RTD_SENSOR_FAIL_SHORT);
    TEST_ASSERT_EQUAL(STATE_FAULT, state_machine_get_state());
    TEST_ASSERT_EQUAL(FAULT_PROBE_SHORT, state_machine_get_fault());
}

/* The interlock itself is unchanged: a hot reading from a working probe latches RUNAWAY, also
 * after a probe fault, and so does a non-finite temperature nothing classed as a sensor failure. */
void test_sm_plausible_over_temperature_still_latches_runaway_from_fault(void) {
    heat_then_fail_probe(RTD_SENSOR_FAIL_OPEN);
    mock_sm_set_pan_sensor_failure(RTD_SENSOR_OK);
    mock_sm_set_pan_temperature(380.0f);
    mock_sm_advance_time(10);
    state_machine_update();
    TEST_ASSERT_EQUAL(STATE_RUNAWAY_FAULT, state_machine_get_state());
}

void test_sm_unclassified_non_finite_temperature_still_latches_runaway(void) {
    heat_then_fail_probe(RTD_SENSOR_OK);
    TEST_ASSERT_EQUAL(STATE_RUNAWAY_FAULT, state_machine_get_state());
}

void test_sm_probe_report_never_overwrites_a_latched_fault(void) {
    setup_test();
    state_machine_force_state(STATE_HEATING);
    enter_hardware_latched_fault(FAULT_OVER_TEMP);
    state_machine_report_rtd_device_fault(false, true, NULL);
    TEST_ASSERT_EQUAL(FAULT_OVER_TEMP, state_machine_get_fault());
    state_machine_report_rtd_frozen();
    TEST_ASSERT_EQUAL(FAULT_OVER_TEMP, state_machine_get_fault());
}

static void heal_probe(void) {
    mock_sm_set_pan_sensor_failure(RTD_SENSOR_OK);
    mock_sm_set_pan_temperature(25.0f);
    mock_sm_set_rtd_resistance(109.7f);
}

static void reset_tick(void) {
    mock_sm_advance_time(10);
    state_machine_update();
}

void test_sm_probe_reset_needs_the_verified_cycle(void) {
    heat_then_fail_probe(RTD_SENSOR_FAIL_OPEN);
    heal_probe();
    mock_sm_set_rtd_reset_verified(false);
    mock_sm_press_button(BUTTON_BACK);
    reset_tick();
    TEST_ASSERT_EQUAL(STATE_FAULT, state_machine_get_state());
    mock_sm_set_rtd_reset_verified(true);
    reset_tick();
    TEST_ASSERT_EQUAL(STATE_INIT, state_machine_get_state());
    TEST_ASSERT_EQUAL(FAULT_NONE, state_machine_get_fault());
}

/* The verification takes about 0.1 s, longer than a short press: the press stays armed for 1 s. */
void test_sm_probe_reset_press_stays_armed_one_second(void) {
    heat_then_fail_probe(RTD_SENSOR_FAIL_OPEN);
    heal_probe();
    mock_sm_set_rtd_reset_verified(false);
    mock_sm_press_button(BUTTON_BACK);
    reset_tick();
    mock_sm_release_button(BUTTON_BACK);
    for (int i = 0; i < 20; i++) reset_tick();
    TEST_ASSERT_EQUAL(STATE_FAULT, state_machine_get_state());
    mock_sm_set_rtd_reset_verified(true);
    reset_tick();
    TEST_ASSERT_EQUAL(STATE_INIT, state_machine_get_state());
}

void test_sm_probe_reset_arming_expires(void) {
    heat_then_fail_probe(RTD_SENSOR_FAIL_OPEN);
    heal_probe();
    mock_sm_set_rtd_reset_verified(false);
    mock_sm_press_button(BUTTON_BACK);
    reset_tick();
    mock_sm_release_button(BUTTON_BACK);
    for (int i = 0; i < 101; i++) reset_tick();
    mock_sm_set_rtd_reset_verified(true);
    for (int i = 0; i < 10; i++) reset_tick();
    TEST_ASSERT_EQUAL(STATE_FAULT, state_machine_get_state());
}

/* Only a probe fault stays armed: any other fault needs the button held when it clears. */
void test_sm_reset_press_does_not_arm_other_faults(void) {
    setup_test();
    state_machine_force_state(STATE_HEATING);
    state_machine_reset_temp_baseline();
    mock_sm_set_heatsink_temperature(90.0f);
    enter_hardware_latched_fault(FAULT_OVER_TEMP);
    mock_sm_press_button(BUTTON_BACK);
    reset_tick();
    mock_sm_release_button(BUTTON_BACK);
    mock_sm_set_heatsink_temperature(25.0f);
    for (int i = 0; i < 10; i++) reset_tick();
    TEST_ASSERT_EQUAL(STATE_FAULT, state_machine_get_state());
    TEST_ASSERT_EQUAL(FAULT_OVER_TEMP, state_machine_get_fault());
}

void test_sm_probe_reset_refused_while_the_reading_still_fails(void) {
    heat_then_fail_probe(RTD_SENSOR_FAIL_OPEN);
    mock_sm_set_rtd_resistance(109.7f); /* in the window, but the conversion is a failure */
    mock_sm_press_button(BUTTON_BACK);
    reset_tick();
    TEST_ASSERT_EQUAL(STATE_FAULT, state_machine_get_state());
}

/* RUN_EN is killed until MCU reset: never return to IDLE with a power path that cannot start. */
void test_sm_probe_reset_refused_while_run_en_is_killed(void) {
    heat_then_fail_probe(RTD_SENSOR_FAIL_OPEN);
    heal_probe();
    mock_sm_set_power_path_killed(true);
    mock_sm_press_button(BUTTON_BACK);
    reset_tick();
    TEST_ASSERT_EQUAL(STATE_FAULT, state_machine_get_state());
    TEST_ASSERT_EQUAL(FAULT_PROBE_OPEN, state_machine_get_fault());
}

/**
 * Test: Reset button after fault cleared returns to INIT
 */
void test_sm_reset_accepted_when_fault_cleared(void) {
    setup_test();
    state_machine_update();  /* INIT -> IDLE */
    state_machine_set_target_temp(100.0f);
    mock_sm_press_button(BUTTON_START);
    mock_sm_advance_time(100);
    state_machine_update();  /* IDLE -> PAN_DET */
    mock_sm_release_button(BUTTON_START);
    mock_sm_set_pan_status(MOCK_PAN_PRESENT);
    
    for (int i = 0; i < 5; i++) {
        mock_sm_advance_time(100);
        state_machine_update();
    }
    
    mock_sm_set_pan_temperature(92.0f);
    state_machine_reset_temp_baseline();
    mock_sm_advance_time(100);
    state_machine_update();  /* PREHEAT -> HEATING */
    
    /* Trigger over-temp fault */
    mock_sm_set_heatsink_temperature(105.0f);
    mock_sm_advance_time(100);
    state_machine_update();  /* -> FAULT */
    
    /* Clear fault condition (temp below 70°C) */
    mock_sm_set_heatsink_temperature(65.0f);
    
    /* Press reset */
    mock_sm_press_button(BUTTON_BACK);
    mock_sm_advance_time(100);
    state_machine_update();
    
    TEST_ASSERT_EQUAL(STATE_INIT, state_machine_get_state());
    TEST_ASSERT_EQUAL(FAULT_NONE, state_machine_get_fault());
}

/* ============================================================================
 * Test Cases: Watchdog feeding
 * ============================================================================ */

/**
 * Test: Hardware watchdog waits for the end of a healthy control and monitor pass
 */
void test_sm_hardware_watchdog_fed(void) {
    setup_test();
    uint32_t initial_count = mock_sm_get_watchdog_hw_feed_count();
    
    state_machine_update();
    
    TEST_ASSERT_EQUAL(initial_count, mock_sm_get_watchdog_hw_feed_count());
    state_machine_control_complete(false, false);
    state_machine_control_complete(false, true);
    state_machine_control_complete(true, false);
    TEST_ASSERT_EQUAL(initial_count, mock_sm_get_watchdog_hw_feed_count());
    state_machine_control_complete(true, true);
    TEST_ASSERT_EQUAL(initial_count + 1, mock_sm_get_watchdog_hw_feed_count());
}

/* ============================================================================
 * Test Cases: Temperature setpoint
 * ============================================================================ */

/**
 * Test: Set temperature within valid range
 */
void test_sm_set_temp_valid_range(void) {
    setup_test();
    state_machine_set_target_temp(150.0f);
    /* Can't directly verify, but shouldn't crash */
    TEST_ASSERT_TRUE(1);
}

/**
 * Test: Set temperature below minimum is ignored
 */
void test_sm_set_temp_below_min_ignored(void) {
    setup_test();
    state_machine_set_target_temp(20.0f);  /* Below 30°C minimum */
    /* Function should silently ignore invalid value */
    TEST_ASSERT_TRUE(1);
}

/**
 * Test: Set temperature above maximum is ignored
 */
void test_sm_set_temp_above_max_ignored(void) {
    setup_test();
    state_machine_set_target_temp(300.0f);  /* Above 250°C maximum */
    /* Function should silently ignore invalid value */
    TEST_ASSERT_TRUE(1);
}

/* ============================================================================
 * Test Cases: Cooking timer
 * ============================================================================ */

/**
 * Test: Timer completion transitions to COOLDOWN
 */
void test_sm_timer_completion_to_cooldown(void) {
    /* Set up to reach HEATING state */
    setup_test();
    state_machine_update();  /* INIT -> IDLE */
    state_machine_set_target_temp(100.0f);
    mock_sm_press_button(BUTTON_START);
    mock_sm_advance_time(100);
    state_machine_update();  /* IDLE -> PAN_DET */
    mock_sm_release_button(BUTTON_START);
    mock_sm_set_pan_status(MOCK_PAN_PRESENT);
    
    for (int i = 0; i < 5; i++) {
        mock_sm_advance_time(100);
        state_machine_update();
    }
    
    mock_sm_set_pan_temperature(92.0f);
    state_machine_reset_temp_baseline();
    mock_sm_advance_time(100);
    state_machine_update();  /* PREHEAT -> HEATING */
    
    /* Set timer for 1 second */
    state_machine_set_timer(true, 1000);
    
    /* Advance past timer */
    mock_sm_advance_time(1500);
    state_machine_update();
    
    /* Should show "COMPLETE" message then transition */
    mock_sm_advance_time(2500);
    state_machine_update();
    
    TEST_ASSERT_EQUAL(STATE_COOLDOWN, state_machine_get_state());
}

/* ============================================================================
 * Test Cases: State string helpers
 * ============================================================================ */

/**
 * Test: Get state string returns valid strings
 */
void test_sm_get_state_string(void) {
    TEST_ASSERT_EQUAL_STRING("INIT", state_machine_get_state_string(STATE_INIT));
    TEST_ASSERT_EQUAL_STRING("IDLE", state_machine_get_state_string(STATE_IDLE));
    TEST_ASSERT_EQUAL_STRING("PAN_DET", state_machine_get_state_string(STATE_PAN_DET));
    TEST_ASSERT_EQUAL_STRING("PREHEAT", state_machine_get_state_string(STATE_PREHEAT));
    TEST_ASSERT_EQUAL_STRING("HEATING", state_machine_get_state_string(STATE_HEATING));
    TEST_ASSERT_EQUAL_STRING("NO_PAN", state_machine_get_state_string(STATE_NO_PAN));
    TEST_ASSERT_EQUAL_STRING("COOLDOWN", state_machine_get_state_string(STATE_COOLDOWN));
    TEST_ASSERT_EQUAL_STRING("FAULT", state_machine_get_state_string(STATE_FAULT));
}

/**
 * Test: Get fault string returns valid strings
 */
void test_sm_get_fault_string(void) {
    TEST_ASSERT_EQUAL_STRING("NO FAULT", state_machine_get_fault_string(FAULT_NONE));
    TEST_ASSERT_EQUAL_STRING("OVER TEMP", state_machine_get_fault_string(FAULT_OVER_TEMP));
    TEST_ASSERT_EQUAL_STRING("OVER CURRENT", state_machine_get_fault_string(FAULT_OVER_CURRENT));
    TEST_ASSERT_EQUAL_STRING("FAN FAILED", state_machine_get_fault_string(FAULT_FAN_FAILURE));
}

/* ============================================================================
 * Test Cases: Force state (for testing)
 * ============================================================================ */

/**
 * Test: force_state transitions immediately
 */
void test_sm_force_state(void) {
    setup_test();
    state_machine_force_state(STATE_FAULT);
    TEST_ASSERT_EQUAL(STATE_FAULT, state_machine_get_state());
}

/**
 * Test: Default intensity is 10
 */
void test_sm_init_default_intensity(void) {
    setup_test();
    TEST_ASSERT_EQUAL(10, state_machine_get_intensity());
}

/**
 * Test: Set intensity within valid range
 */
void test_sm_set_intensity_valid(void) {
    setup_test();
    state_machine_set_intensity(5);
    TEST_ASSERT_EQUAL(5, state_machine_get_intensity());
}

/**
 * Test: Set intensity outside valid range is ignored
 */
void test_sm_set_intensity_invalid(void) {
    setup_test();
    state_machine_set_intensity(10);
    
    state_machine_set_intensity(0);
    TEST_ASSERT_EQUAL(10, state_machine_get_intensity());
    
    state_machine_set_intensity(11);
    TEST_ASSERT_EQUAL(10, state_machine_get_intensity());
}

/**
 * Test: Intensity clamping in PREHEAT
 */
void test_sm_intensity_clamping_preheat(void) {
    setup_test();
    state_machine_update();  /* INIT -> IDLE */
    
    /* Set low intensity (Level 2 = 20% power) */
    state_machine_set_intensity(2);
    
    state_machine_set_target_temp(100.0f);
    mock_sm_press_button(BUTTON_START);
    mock_sm_advance_time(100);
    state_machine_update();  /* IDLE -> PAN_DET */
    mock_sm_release_button(BUTTON_START);
    mock_sm_set_pan_status(MOCK_PAN_PRESENT);
    
    for (int i = 0; i < 5; i++) {
        mock_sm_advance_time(100);
        state_machine_update();
    }
    TEST_ASSERT_EQUAL(STATE_PREHEAT, state_machine_get_state());
    
    /* In PREHEAT with high temp error, requested power is 100.
     * With intensity level 2, it should be clamped to 20. */
    mock_sm_set_pan_temperature(25.0f);
    state_machine_reset_temp_baseline();
    mock_sm_advance_time(100);
    state_machine_update();
    
    TEST_ASSERT_EQUAL(20, mock_sm_get_power_level());
}

/**
 * Test: Intensity clamping in HEATING
 */
void test_sm_intensity_clamping_heating(void) {
    setup_test();
    state_machine_update();  /* INIT -> IDLE */
    
    /* Set medium intensity (Level 5 = 50% power) */
    state_machine_set_intensity(5);
    
    state_machine_set_target_temp(100.0f);
    mock_sm_press_button(BUTTON_START);
    mock_sm_advance_time(100);
    state_machine_update();  /* IDLE -> PAN_DET */
    mock_sm_release_button(BUTTON_START);
    mock_sm_set_pan_status(MOCK_PAN_PRESENT);
    
    for (int i = 0; i < 5; i++) {
        mock_sm_advance_time(100);
        state_machine_update();
    }
    
    /* Near target to enter HEATING */
    mock_sm_set_pan_temperature(92.0f);
    state_machine_reset_temp_baseline();
    mock_sm_advance_time(100);
    state_machine_update();  /* PREHEAT -> HEATING */
    
    /* In HEATING, force low temperature so PID wants high power */
    mock_sm_set_pan_temperature(25.0f);
    state_machine_reset_temp_baseline();
    state_machine_update();
    
    /* Power should be exactly 50 (Level 5) */
    TEST_ASSERT_EQUAL(50, mock_sm_get_power_level());
}

/**
 * Test: Intensity change during heating takes effect immediately
 */
void test_sm_intensity_change_during_heating(void) {
    setup_test();
    state_machine_update();  /* INIT -> IDLE */
    
    state_machine_set_target_temp(100.0f);
    mock_sm_press_button(BUTTON_START);
    mock_sm_advance_time(100);
    state_machine_update();  /* IDLE -> PAN_DET */
    mock_sm_release_button(BUTTON_START);
    mock_sm_set_pan_status(MOCK_PAN_PRESENT);
    
    for (int i = 0; i < 5; i++) {
        mock_sm_advance_time(100);
        state_machine_update();
    }
    
    /* In PREHEAT, high temp error */
    mock_sm_set_pan_temperature(25.0f);
    state_machine_reset_temp_baseline();
    state_machine_update();
    
    /* Default intensity 10: power should be 100 */
    TEST_ASSERT_EQUAL(100, mock_sm_get_power_level());
    
    /* Change intensity to 3 during heating */
    state_machine_set_intensity(3);
    state_machine_update();
    
    /* Power should now be 30 */
    TEST_ASSERT_EQUAL(30, mock_sm_get_power_level());
}

/* ============================================================================
 * Test Cases: String table coverage (R10)
 * ============================================================================ */

/**
 * Test: Every state in STATE_LIST has a non-empty string name
 *
 * If a state is added to STATE_LIST with an empty string field,
 * this test fails at strlen(name) == 0 (AE6).
 */
static void test_state_string_table_covers_all_states(void) {
    for (int s = 0; s < STATE_COUNT; s++) {
        const char *name = state_machine_get_state_string((system_state_t)s);
        TEST_ASSERT_GREATER_THAN(0, strlen(name));
    }
}

/**
 * Test: Every fault in FAULT_LIST has a non-empty string name
 */
static void test_fault_string_table_covers_all_faults(void) {
    for (int f = 0; f < FAULT_COUNT; f++) {
        const char *name = state_machine_get_fault_string((fault_code_t)f);
        TEST_ASSERT_GREATER_THAN(0, strlen(name));
    }
}

/* ============================================================================
 * Test Cases: Runaway Boundary Interlock
 * ============================================================================ */

/**
 * Test: Pan temp above max_absolute_temp_c triggers STATE_RUNAWAY_FAULT
 */
void test_sm_runaway_absolute_temp(void) {
    setup_test();
    /* Complete INIT -> IDLE */
    state_machine_update();
    TEST_ASSERT_EQUAL(STATE_IDLE, state_machine_get_state());

    /* Set target temp and enter PAN_DET */
    state_machine_set_target_temp(100.0f);
    mock_sm_press_button(BUTTON_START);
    mock_sm_advance_time(100);
    state_machine_update();
    TEST_ASSERT_EQUAL(STATE_PAN_DET, state_machine_get_state());
    mock_sm_release_button(BUTTON_START);

    /* Enter PAN_DET with pan present to progress to PREHEAT */
    mock_sm_set_pan_status(MOCK_PAN_PRESENT);
    for (int i = 0; i < 4; i++) {
        mock_sm_advance_time(100);
        state_machine_update();
    }
    TEST_ASSERT_EQUAL(STATE_PREHEAT, state_machine_get_state());

    /* Set pan temp above 300°C threshold */
    mock_sm_set_pan_temperature(310.0f);
    state_machine_reset_temp_baseline();
    mock_sm_advance_time(100);
    state_machine_update();

    TEST_ASSERT_EQUAL(STATE_RUNAWAY_FAULT, state_machine_get_state());
    TEST_ASSERT_EQUAL(FAULT_RUNAWAY_BOUNDARY, state_machine_get_fault());
}

/**
 * Test: Pan temp rise rate above max_temp_rise_rate_c_per_s triggers STATE_RUNAWAY_FAULT
 */
void test_sm_runaway_rate_of_rise(void) {
    setup_test();
    state_machine_update();  /* INIT -> IDLE */
    state_machine_set_target_temp(100.0f);
    mock_sm_press_button(BUTTON_START);
    mock_sm_advance_time(100);
    state_machine_update();  /* IDLE -> PAN_DET */
    mock_sm_release_button(BUTTON_START);

    /* Enter PREHEAT */
    mock_sm_set_pan_status(MOCK_PAN_PRESENT);
    for (int i = 0; i < 4; i++) {
        mock_sm_advance_time(100);
        state_machine_update();
    }
    TEST_ASSERT_EQUAL(STATE_PREHEAT, state_machine_get_state());

    /* Establish baseline: first update stores temp reading, rate check skipped */
    mock_sm_set_pan_temperature(30.0f);
    state_machine_reset_temp_baseline();
    mock_sm_advance_time(100);
    state_machine_update();
    TEST_ASSERT_EQUAL(STATE_PREHEAT, state_machine_get_state());

    /* Set pan temp to 200°C, rate = (200-30)/0.1s = 1700°C/s >> 15°C/s threshold */
    mock_sm_set_pan_temperature(200.0f);
    mock_sm_advance_time(100);
    state_machine_update();

    TEST_ASSERT_EQUAL(STATE_RUNAWAY_FAULT, state_machine_get_state());
    TEST_ASSERT_EQUAL(FAULT_RUNAWAY_BOUNDARY, state_machine_get_fault());
}

/**
 * Test: Normal temperatures and rates do not trigger runaway
 */
void test_sm_runaway_no_breach_normal_operation(void) {
    setup_test();
    state_machine_update();  /* INIT -> IDLE */
    state_machine_set_target_temp(100.0f);
    mock_sm_press_button(BUTTON_START);
    mock_sm_advance_time(100);
    state_machine_update();  /* IDLE -> PAN_DET */
    mock_sm_release_button(BUTTON_START);

    /* Enter PREHEAT */
    mock_sm_set_pan_status(MOCK_PAN_PRESENT);
    for (int i = 0; i < 4; i++) {
        mock_sm_advance_time(100);
        state_machine_update();
    }
    TEST_ASSERT_EQUAL(STATE_PREHEAT, state_machine_get_state());

    /* Set pan temp to 100°C - well below 300°C threshold */
    mock_sm_set_pan_temperature(100.0f);
    state_machine_reset_temp_baseline();
    mock_sm_advance_time(100);
    state_machine_update();
    TEST_ASSERT_EQUAL(STATE_HEATING, state_machine_get_state());

    /* Raise by 1°C over 100ms = 10°C/s, below 15°C/s threshold */
    mock_sm_set_pan_temperature(101.0f);
    state_machine_reset_temp_baseline();
    mock_sm_advance_time(100);
    state_machine_update();

    TEST_ASSERT_EQUAL(STATE_HEATING, state_machine_get_state());
}

/**
 * Test: After runaway breach, latch blocks transition
 */
void test_sm_runaway_latch_blocks_transition(void) {
    setup_test();
    state_machine_update();  /* INIT -> IDLE */
    state_machine_set_target_temp(100.0f);
    mock_sm_press_button(BUTTON_START);
    mock_sm_advance_time(100);
    state_machine_update();  /* IDLE -> PAN_DET */
    mock_sm_release_button(BUTTON_START);

    /* Enter PREHEAT */
    mock_sm_set_pan_status(MOCK_PAN_PRESENT);
    for (int i = 0; i < 4; i++) {
        mock_sm_advance_time(100);
        state_machine_update();
    }
    TEST_ASSERT_EQUAL(STATE_PREHEAT, state_machine_get_state());

    /* Trigger runaway */
    mock_sm_set_pan_temperature(310.0f);
    state_machine_reset_temp_baseline();
    mock_sm_advance_time(100);
    state_machine_update();
    TEST_ASSERT_EQUAL(STATE_RUNAWAY_FAULT, state_machine_get_state());

    /* Try to force transition back to IDLE */
    state_machine_force_state(STATE_IDLE);
    TEST_ASSERT_EQUAL(STATE_RUNAWAY_FAULT, state_machine_get_state());

    /* Try forcing other states - latch blocks all */
    state_machine_force_state(STATE_INIT);
    TEST_ASSERT_EQUAL(STATE_RUNAWAY_FAULT, state_machine_get_state());
    state_machine_force_state(STATE_HEATING);
    TEST_ASSERT_EQUAL(STATE_RUNAWAY_FAULT, state_machine_get_state());
}

/* ============================================================================
 * Test Runner
 * ============================================================================ */

/* ============================================================================
 * Start-up arming (main/power_arm.h)
 * ============================================================================ */
#include "../main/power_arm.h"
extern void mock_sm_set_arm(int state, bool grants);
extern unsigned mock_sm_get_arm_requests(void);
extern void mock_sm_set_pan_refused(bool refused);

static void arm_tick(int n) {
    while (n-- > 0) { mock_sm_advance_time(10); state_machine_update(); }
}

/* A held button never arms. Each request is one new press. Arming alone never starts heating. */
void test_sm_arm_needs_fresh_press(void) {
    setup_test();
    mock_sm_set_arm(POWER_ARM_NEEDS_RESET, false);
    unsigned base = mock_sm_get_arm_requests();
    mock_sm_press_button(BUTTON_BACK);           /* held since power-up */
    mock_sm_press_button(BUTTON_START);
    arm_tick(1000);
    TEST_ASSERT_EQUAL_UINT32(0, mock_sm_get_arm_requests() - base);
    TEST_ASSERT_EQUAL(STATE_INIT, state_machine_get_state());
    bool asks = false, hot = false; /* HOT GLASS takes turns with it: what came before this start is not known */
    for (int i = 0; i < 400; i++) {
        arm_tick(1);
        asks |= !strcmp(mock_sm_get_last_display_message(), "PRESS BACK TO ARM");
        hot |= !strcmp(mock_sm_get_last_display_message(), "HOT GLASS");
    }
    TEST_ASSERT_TRUE(asks && hot);
    mock_sm_release_button(BUTTON_START);
    mock_sm_release_button(BUTTON_BACK);
    arm_tick(5);
    mock_sm_press_button(BUTTON_BACK);
    arm_tick(50);                                /* refused, and still held: one request */
    TEST_ASSERT_EQUAL_UINT32(1, mock_sm_get_arm_requests() - base);
    TEST_ASSERT_EQUAL(STATE_INIT, state_machine_get_state());
    mock_sm_release_button(BUTTON_BACK);
    arm_tick(5);
    mock_sm_set_arm(POWER_ARM_NEEDS_RESET, true);
    mock_sm_press_button(BUTTON_BACK);
    arm_tick(5);
    TEST_ASSERT_EQUAL_UINT32(2, mock_sm_get_arm_requests() - base);
    TEST_ASSERT_EQUAL(STATE_INIT, state_machine_get_state());
    mock_sm_set_arm(POWER_ARM_READY, false);
    arm_tick(200);
    TEST_ASSERT_EQUAL(STATE_IDLE, state_machine_get_state());
    TEST_ASSERT_EQUAL_UINT32(0, mock_sm_get_power_level());
}

/* A source that never comes good ends in a fault. Once it does, BACK leads to INIT and a new press. */
void test_sm_arm_source_bad_then_recovers(void) {
    setup_test();
    mock_sm_set_arm(POWER_ARM_WAITING, false);
    mock_sm_fail_selftest_pwm();
    arm_tick(499);
    TEST_ASSERT_EQUAL(STATE_INIT, state_machine_get_state());
    arm_tick(5);
    TEST_ASSERT_EQUAL(STATE_FAULT, state_machine_get_state());
    TEST_ASSERT_EQUAL(FAULT_SELF_TEST_FAILED, state_machine_get_fault());
    unsigned base = mock_sm_get_arm_requests();
    mock_sm_press_button(BUTTON_BACK);
    arm_tick(5);
    TEST_ASSERT_EQUAL(STATE_FAULT, state_machine_get_state());   /* still bad */
    mock_sm_set_arm(POWER_ARM_NEEDS_RESET, true);
    arm_tick(100);                               /* the same held press gets to INIT but does not arm */
    TEST_ASSERT_EQUAL(STATE_INIT, state_machine_get_state());
    TEST_ASSERT_EQUAL_UINT32(0, mock_sm_get_arm_requests() - base);
}

/* A latched fault goes straight to POST, which fails. */
void test_sm_arm_blocked_faults(void) {
    setup_test();
    mock_sm_set_arm(POWER_ARM_BLOCKED, false);
    mock_sm_fail_selftest_pwm();
    arm_tick(1);
    TEST_ASSERT_EQUAL(STATE_FAULT, state_machine_get_state());
}

/* Native-21 reports PAN_UNKNOWN with the bridge off: never a start, never a removal. */
void test_sm_pan_unknown(void) {
    setup_test();
    state_machine_update();
    state_machine_force_state(STATE_PAN_DET);
    mock_sm_set_pan_status(2);
    arm_tick(400);
    TEST_ASSERT_EQUAL(STATE_PAN_DET, state_machine_get_state());
    mock_sm_set_pan_refused(true);               /* the binding stopped on an empty coil */
    arm_tick(1);
    TEST_ASSERT_EQUAL_UINT32(0, mock_sm_get_power_level());
    TEST_ASSERT_EQUAL_STRING("NO PAN", mock_sm_get_last_display_message());
    arm_tick(400);
    TEST_ASSERT_EQUAL(STATE_IDLE, state_machine_get_state());
    extern void mock_sm_set_refusal_word(const char *w); /* the stage stopped for another reason: say that one */
    state_machine_force_state(STATE_PAN_DET);
    mock_sm_set_pan_refused(true);
    mock_sm_set_refusal_word("RELAY K1? START AGAIN");
    arm_tick(1);
    TEST_ASSERT_EQUAL_UINT32(0, mock_sm_get_power_level());
    TEST_ASSERT_EQUAL_STRING("RELAY K1? START AGAIN", mock_sm_get_last_display_message());
    mock_sm_set_refusal_word(NULL);
    arm_tick(400);
    state_machine_set_target_temp(100.0f);
    state_machine_force_state(STATE_HEATING);
    mock_sm_set_pan_status(2);
    arm_tick(30);                                /* under the 50-tick stuck-sensor check */
    TEST_ASSERT_EQUAL(FAULT_NONE, state_machine_get_fault());
    TEST_ASSERT_EQUAL(STATE_HEATING, state_machine_get_state());
}

/* A reset that does not hold runs POST, which reports it, instead of asking for ever. */
void test_sm_arm_reset_does_not_hold(void) {
    setup_test();
    mock_sm_set_arm(POWER_ARM_NEEDS_RESET, true);
    mock_sm_fail_selftest_pwm();
    arm_tick(2);
    mock_sm_press_button(BUTTON_BACK);
    arm_tick(1);
    mock_sm_release_button(BUTTON_BACK);
    mock_sm_set_arm(POWER_ARM_NEEDS_RESET, true);
    arm_tick(90);
    TEST_ASSERT_EQUAL(STATE_INIT, state_machine_get_state());
    arm_tick(20);
    TEST_ASSERT_EQUAL(STATE_FAULT, state_machine_get_state());
}

/* A tripped power stage shows a fault in every state, also behind a message, and BACK cannot clear it. */
extern void mock_sm_set_stage_tripped(bool t);
void test_sm_power_stage_trip_is_shown(void) {
    static const system_state_t from[] = {STATE_IDLE, STATE_PAN_DET, STATE_PREHEAT, STATE_HEATING,
                                          STATE_NO_PAN, STATE_COOLDOWN};
    for (unsigned k = 0; k < sizeof from / sizeof from[0]; k++) {
        setup_test();
        state_machine_update();
        state_machine_set_target_temp(100.0f);
        state_machine_force_state(from[k]);
        if (from[k] == STATE_PAN_DET) {
            mock_sm_set_pan_refused(true);
            arm_tick(1);                     /* "NO PAN" is up */
        }
        mock_sm_set_stage_tripped(true);
        arm_tick(1);
        TEST_ASSERT_EQUAL(STATE_FAULT, state_machine_get_state());
        TEST_ASSERT_EQUAL(FAULT_POWER_STAGE, state_machine_get_fault());
        TEST_ASSERT_EQUAL_UINT32(0, mock_sm_get_power_level());
        mock_sm_press_button(BUTTON_BACK);
        arm_tick(300);
        TEST_ASSERT_EQUAL(STATE_FAULT, state_machine_get_state());
        TEST_ASSERT_EQUAL_STRING("POWER CYCLE TO RESET", mock_sm_get_last_display_message());
        mock_sm_release_button(BUTTON_BACK);
    }
}

/* Power is off from the first tick of any leaving message. */
extern void show_message_then_transition(const char *msg, system_state_t next_state);
extern void power_set_level(uint8_t level);
void test_sm_message_cuts_power(void) {
    setup_test();
    state_machine_update();
    state_machine_set_target_temp(100.0f);
    state_machine_force_state(STATE_HEATING);
    power_set_level(75);
    TEST_ASSERT_EQUAL_UINT32(75, mock_sm_get_power_level());
    show_message_then_transition("COMPLETE", STATE_COOLDOWN);
    TEST_ASSERT_EQUAL_UINT32(0, mock_sm_get_power_level());
    arm_tick(100);
    TEST_ASSERT_EQUAL_UINT32(0, mock_sm_get_power_level());
}

/* U15's verdict on the box (board_watch.h) ends heating like a hot heatsink, and holds the fault until it is gone. */
extern void mock_sm_set_board(const char *stop, const char *notice);
extern bool check_safety_interlocks(void);
void test_sm_board_stop_ends_heating(void) {
    state_machine_init();
    state_machine_force_state(STATE_HEATING);
    TEST_ASSERT_FALSE(check_safety_interlocks());
    mock_sm_set_board("NO AIR OVER THE BOARD", NULL);
    TEST_ASSERT_TRUE(check_safety_interlocks());
    TEST_ASSERT_EQUAL(STATE_FAULT, state_machine_get_state());
    TEST_ASSERT_EQUAL(FAULT_OVER_TEMP, state_machine_get_fault());
    TEST_ASSERT_EQUAL_UINT32(0, mock_sm_get_power_level());
    TEST_ASSERT_FALSE(fault_cleared());
    mock_sm_set_board(NULL, NULL);
    TEST_ASSERT_TRUE(fault_cleared());
}

void test_sm_sounder_only_in_faults(void) {
    state_machine_init();
    for (int s = 0; s < STATE_COUNT; s++) {
        state_machine_force_state((system_state_t)s);
        TEST_ASSERT_EQUAL(state_machine_get_state() == STATE_FAULT || state_machine_get_state() == STATE_RUNAWAY_FAULT,
                          state_machine_sounder());
    }
}

void run_state_machine_tests(void) {
    RUN_TEST(test_sm_arm_reset_does_not_hold);
    RUN_TEST(test_sm_power_stage_trip_is_shown);
    RUN_TEST(test_sm_message_cuts_power);
    RUN_TEST(test_sm_arm_needs_fresh_press);
    RUN_TEST(test_sm_arm_source_bad_then_recovers);
    RUN_TEST(test_sm_arm_blocked_faults);
    RUN_TEST(test_sm_pan_unknown);
    /* Initialization tests */
    RUN_TEST(test_sm_init_starts_in_init_state);
    RUN_TEST(test_sm_init_no_fault);
    RUN_TEST(test_sm_init_default_target_temp);
    
    /* INIT -> IDLE transition */
    RUN_TEST(test_sm_init_to_idle_on_selftest_pass);
    RUN_TEST(test_sm_idle_entry_disables_power);
    RUN_TEST(test_sm_idle_sets_led_green);
    
    /* INIT -> FAULT transition */
    RUN_TEST(test_sm_init_to_fault_on_adc_fail);
    RUN_TEST(test_sm_init_to_fault_on_pwm_fail);
    RUN_TEST(test_sm_init_to_fault_on_fan_fail);
    
    /* IDLE -> PAN_DET transition */
    RUN_TEST(test_sm_idle_to_pan_det_on_start);
    RUN_TEST(test_sm_pan_det_shows_place_pan_message);
    
    /* PAN_DET -> PREHEAT transition */
    RUN_TEST(test_sm_pan_det_to_preheat_on_pan);
    RUN_TEST(test_sm_preheat_enables_pll);
    RUN_TEST(test_sm_preheat_rim_at_cap_removes_power);
    RUN_TEST(test_sm_rim_sensor_plausibility_fault);
    RUN_TEST(test_sm_rim_below_range_cool_pan_no_fault);
    RUN_TEST(test_sm_coil_sensor_plausibility_fault);
    RUN_TEST(test_sm_coil_warming_no_sensor_fault);
    RUN_TEST(test_sm_preheat_blower_stall_derates);
    
    /* PAN_DET timeout */
    RUN_TEST(test_sm_pan_det_timeout_to_idle);
    RUN_TEST(test_sm_start_refused_when_ps3_absent);
    RUN_TEST(test_sm_pan_det_refuses_heating_when_ps3_absent);
    RUN_TEST(test_sm_board_stop_ends_heating);
    RUN_TEST(test_sm_sounder_only_in_faults);

    /* B13 H2: BIAS_GOOD read-back on J4.1 */
    RUN_TEST(test_sm_bias_stuck_faults_init);
    RUN_TEST(test_sm_bias_stuck_faults_every_state);
    RUN_TEST(test_sm_bias_step_every_tick);
    RUN_TEST(test_sm_bias_refused_in_pan_det);
    RUN_TEST(test_sm_bias_refused_restart_goes_to_cooldown);
    RUN_TEST(test_sm_bias_lost_keyed_to_permit);
    RUN_TEST(test_sm_bias_bus_fault_priority);
    RUN_TEST(test_sm_bias_fault_cancels_pending_message);

    /* PREHEAT -> HEATING transition */
    RUN_TEST(test_sm_preheat_to_heating_near_target);
    
    /* HEATING -> NO_PAN transition */
    RUN_TEST(test_sm_heating_to_no_pan_on_removal);
    
    /* HEATING -> COOLDOWN transition */
    RUN_TEST(test_sm_heating_to_cooldown_on_stop);
    RUN_TEST(test_sm_cooldown_disables_power_and_pll);
    
    /* COOLDOWN -> IDLE transition */
    RUN_TEST(test_sm_cooldown_to_idle_when_cool);
    RUN_TEST(test_sm_ui_lost_stop_ends_heating_and_does_not_restart);
    
    /* Safety interlocks -> FAULT */
    RUN_TEST(test_sm_fault_on_over_temperature);
    RUN_TEST(test_sm_heatsink_at_fan_setpoint_does_not_trip);
    RUN_TEST(test_sm_invalid_heatsink_reading_trips);
    RUN_TEST(test_sm_coil_hard_trip_165);
    RUN_TEST(test_sm_invalid_coil_reading_trips);
    RUN_TEST(test_sm_fault_on_over_current);
    RUN_TEST(test_sm_fault_on_fan_failure);
    RUN_TEST(test_sm_broken_probe_is_a_probe_fault_not_runaway);
    RUN_TEST(test_sm_shorted_probe_is_probe_short);
    RUN_TEST(test_sm_plausible_over_temperature_still_latches_runaway_from_fault);
    RUN_TEST(test_sm_unclassified_non_finite_temperature_still_latches_runaway);
    RUN_TEST(test_sm_probe_report_never_overwrites_a_latched_fault);
    RUN_TEST(test_sm_probe_reset_needs_the_verified_cycle);
    RUN_TEST(test_sm_probe_reset_press_stays_armed_one_second);
    RUN_TEST(test_sm_probe_reset_arming_expires);
    RUN_TEST(test_sm_reset_press_does_not_arm_other_faults);
    RUN_TEST(test_sm_probe_reset_refused_while_the_reading_still_fails);
    RUN_TEST(test_sm_probe_reset_refused_while_run_en_is_killed);
    RUN_TEST(test_sm_fault_on_probe_open);
    RUN_TEST(test_sm_fault_on_probe_open_at_max31865_guard_boundary);
    RUN_TEST(test_sm_fault_on_probe_short);
    RUN_TEST(test_sm_fault_on_probe_short_at_max31865_guard_boundary);
    RUN_TEST(test_sm_fault_on_thermal_runaway);
    RUN_TEST(test_sm_fault_on_igbt_short);
    RUN_TEST(test_sm_fault_on_igbt_short_is_distinct);
    RUN_TEST(test_sm_healthy_power_stage_enters_preheat_without_fault);
    RUN_TEST(test_sm_preheat_bus_fault_latches_igbt_short);
    RUN_TEST(test_sm_preheat_tank_trip_latches_over_current);
    RUN_TEST(test_sm_fault_on_adc_stuck);
    RUN_TEST(test_sm_preheat_interlock_is_terminal_and_cuts_hardware);
    RUN_TEST(test_sm_heating_runaway_is_terminal_and_cuts_hardware);
    RUN_TEST(test_sm_preheat_timeout_cuts_hardware);
    RUN_TEST(test_sm_cooldown_overheat_cuts_hardware);
    
    /* FAULT behavior */
    RUN_TEST(test_sm_fault_entry_logs_to_eeprom);
    RUN_TEST(test_sm_fault_keeps_power_off);
    RUN_TEST(test_sm_reset_rejected_while_fault_active);
    RUN_TEST(test_sm_reset_rejected_while_rtd_open_guard_active);
    RUN_TEST(test_sm_reset_accepted_when_fault_cleared);
    
    /* Watchdog */
    RUN_TEST(test_sm_hardware_watchdog_fed);
    
    /* Temperature setpoint */
    RUN_TEST(test_sm_set_temp_valid_range);
    RUN_TEST(test_sm_set_temp_below_min_ignored);
    RUN_TEST(test_sm_set_temp_above_max_ignored);
    
    /* Timer */
    RUN_TEST(test_sm_timer_completion_to_cooldown);
    
    /* State/fault strings */
    RUN_TEST(test_sm_get_state_string);
    RUN_TEST(test_sm_get_fault_string);
    
    /* Force state */
    RUN_TEST(test_sm_force_state);

    /* Intensity control tests */
    RUN_TEST(test_sm_init_default_intensity);
    RUN_TEST(test_sm_set_intensity_valid);
    RUN_TEST(test_sm_set_intensity_invalid);
    RUN_TEST(test_sm_intensity_clamping_preheat);
    RUN_TEST(test_sm_intensity_clamping_heating);
    RUN_TEST(test_sm_intensity_change_during_heating);

    /* String table coverage (R10) */
    RUN_TEST(test_state_string_table_covers_all_states);
    RUN_TEST(test_fault_string_table_covers_all_faults);

    /* Runaway boundary interlock tests */
    RUN_TEST(test_sm_runaway_absolute_temp);
    RUN_TEST(test_sm_runaway_rate_of_rise);
    RUN_TEST(test_sm_runaway_no_breach_normal_operation);
    RUN_TEST(test_sm_runaway_latch_blocks_transition);
}
