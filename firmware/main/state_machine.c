/**
 * @file state_machine.c
 * @brief State machine implementation for induction cooker
 *
 * States are defined by STATE_LIST in state_machine.h.
 * Fault codes are defined by FAULT_LIST in state_machine.h.
 */

#include "state_machine.h"
#include "../components/sensors/include/rtd_convert.h"
#include "state_handlers.h"
#include "config.h"
#include "../components/control/thermal_mgmt.h"
#include <stddef.h>
#include <math.h>

/* ESP-IDF includes */
#ifdef ESP_PLATFORM
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "esp_log.h"
#include "sdkconfig.h"
#if CONFIG_TEMPER_POWER_MODE_BENCH
#include "diag_console.h"
#endif
#include "controller_board.h"
static const char *TAG = "state_machine";
#endif

/* Include component headers */
/* These will resolve when building with ESP-IDF */
/* #include "pan_detect.h" */
/* #include "pid_control.h" */
/* #include "safety.h" */
/* #include "low_temp_control.h" */
#include "../components/control/thermal_mass.h"
#include "../components/control/profiles.h"
#include "../components/safety/safety.h"

/* State machine context */
static sm_context_t sm_ctx = {
    .current_state = STATE_INIT,
    .previous_state = STATE_INIT,
    .fault_code = FAULT_NONE,
    .target_temperature = COOK_FIRST_TARGET_C,
    .intensity_level = 1,
    .message_pending = false,
    .last_update_time_ms = 0,
};

sm_context_t *sm_get_context(void) {
    return &sm_ctx;
}

/* Forward declaration - not in state_handlers.h */
static void check_runaway_boundary(void);
static bool check_bias_good(void);

/* External function stubs - implement in peripherals module */
extern uint32_t get_time_ms(void);
extern void peripherals_init(void);
extern void peripherals_enter_low_power(void);
extern void peripherals_exit_low_power(void);
extern void led_set_pattern(led_pattern_t pattern);
extern void display_show_message(const char *msg);
extern void display_update_temperature(float temp);
extern void display_update_countdown(uint16_t seconds);
extern void display_show_fault(fault_code_t code);
extern void buzzer_beep(uint32_t duration_ms);
extern void buzzer_beep_continuous(void);
extern void buzzer_stop(void);
extern bool button_is_pressed(button_id_t button);
extern void button_set_enabled(button_id_t button, bool enabled);
extern void pwm_set_duty_cycle(uint8_t duty);
extern void pwm_disable_all(void);
extern void power_set_level(uint8_t level);
#include "power_arm.h"
extern void power_enable(void);
extern void fan_set_speed(fan_speed_t speed);
extern void fan_set_auto_mode(bool enabled);
extern float read_pan_temperature(void);
extern float read_heatsink_temperature(void);
/* Coil NTC, deg C; NaN when the reading is invalid (open, short, stale, not yet settled). */
extern float read_coil_temperature(void);
extern float read_coil_temperature_status(bool *cold_or_open);
extern float read_heatsink_temperature_status(bool *cold_or_open);
/* Over-current sources on native-21 (design lead decision 2026-10-12; DC bus current is not
 * measured on this hardware, so the legacy 40 / 50 A read_dc_bus_current() checks are retired):
 *  - power_bus_fault_tripped(): BUS_FAULT read-back high (shunt OCP, bus OVP, tank-CT comparators,
 *    HOT5) or PERMIT dropped while the binding runs the bridge -> FAULT_IGBT_SHORT;
 *  - power_tank_overcurrent_tripped(): the n21 binding latched its CT peak / RMS trip (or lost the
 *    current-sense channel) -> FAULT_OVER_CURRENT.
 * Both return true whenever the status cannot be read (fail closed). */
extern bool power_bus_fault_tripped(void);
extern const char *board_stop(void); /* thermal_io.c, board_watch.h: why the box must not heat, or NULL */
extern bool power_tank_overcurrent_tripped(void);
/* Power board BIAS_GOOD read-back on J4.1 (OPEN-ITEMS B13 H2, DECISIONS 67), option P
 * (c50-permit-gate: BIAS_GOOD = bias_ok AND PERMIT). One call per control tick; the platform reads
 * PERMIT_RB and J4.1 and debounces both checks (platform_logic.c platform_bias_*). *stuck, check 1
 * (latched by the platform): BIAS_GOOD not low while PERMIT_RB has been low >= 2 ms ->
 * FAULT_BIAS_GOOD_STUCK. *lost, check 3: BIAS_GOOD low for >= BIAS_GOOD_DROP_DEBOUNCE_MS while
 * PERMIT_RB has been high >= 2 ms -> FAULT_BIAS_GOOD_LOST. Unreadable fails both. With no J4.1
 * input on the controller both stay false. Check 2 is the binding's start sequence. */
extern void power_bias_step(bool *stuck, bool *lost);
extern float read_rtd_resistance(void);
/* Class of the latest conversion (rtd_convert.h); no usable conversion is OPEN. */
extern rtd_sensor_fail_t read_pan_sensor_failure(void);
/* One-shot: the manual fault cycle and a later conversion read clean (rtd_service.h). */
extern bool rtd_reset_verified(void);
/* False once RUN_EN has been killed (ctrl_board_run_en_kill(): until MCU reset). */
extern bool power_path_rearmable(void);
#ifdef TEMPER_PAN_CONTROL_C1
#include "pan_control.h"
#define read_pan_temperature() pan_control_reading_c()
#define read_rtd_resistance() pan_control_resistance_ohm()
#define read_pan_sensor_failure() pan_control_reading_failure()
#define rtd_reset_verified() pan_control_sensor_fault_clean()
#endif
extern bool is_fan_running(void);
extern void delay_ms(uint32_t ms);
extern void eeprom_log_fault(fault_code_t code, uint32_t timestamp);

/* Pan detection stubs */
typedef enum { PAN_ABSENT, PAN_PRESENT, PAN_UNKNOWN } pan_status_t;
extern pan_status_t detect_pan_presence(void);
extern float get_pan_impedance(void);

/* PID stubs */
extern void pid_set_tuning(float kp, float ki, float kd);
extern void pid_reset_integral(void);
extern float pid_update(float setpoint, float measurement);

/* Safety stubs */
extern void watchdog_set_timeout(uint32_t timeout_ms);
extern void watchdog_feed(void);
extern void trigger_hardware_shutdown(void);

/* Route software-detected safety faults into the hardware permission path.
 * On the integrated controller (layout L2) that is RUN_EN (GPIO14), ANDed with
 * the interlock latch by U37 (DECISIONS C23): driving it low drops PERMIT at
 * native-21 whatever the PWM pads do, and the kill is latched until MCU reset.
 * The legacy board's RUNAWAY_CUT output does not exist here (its GPIO15 is
 * PWM_HB); the hardware runaway producer is the RTD comparator (C6).
 *
 * The final PERMIT is read back on GPIO36 by the n21 binding, so a damaged
 * RUN_EN driver shows up as PERMIT staying high while the binding expects it
 * low. trigger_hardware_shutdown() still forces the pads low independently. */
static void assert_hardware_fault_cut(void) {
#ifdef ESP_PLATFORM
    (void)ctrl_board_run_en_kill();
#endif
    trigger_hardware_shutdown();
}

/* Every safety fault detected while the power stage can be active takes the
 * same immediate hardware path before entering the recoverable FAULT state.
 * Keep this separate from self-test/configuration faults, which occur before
 * the power stage is enabled. */
void enter_hardware_latched_fault(fault_code_t fault) {
    sm_ctx.fault_code = fault;
    assert_hardware_fault_cut();
    transition_to(STATE_FAULT);
}

/* The converter runs in every state. A report while a fault is already latched re-asserts the cut and
 * keeps the first code: the code decides fault_cleared() and is what the user sees (sensor-r3
 * D-LATCH). Escalation to RUNAWAY_FAULT is separate (check_runaway_boundary). */
static bool fault_already_latched(void) {
    return sm_ctx.current_state == STATE_FAULT ||
           sm_ctx.current_state == STATE_RUNAWAY_FAULT;
}

void state_machine_report_rtd_device_fault(bool short_fault, bool open_fault,
                                           void *context) {
    (void)context;

    if (!short_fault && !open_fault) {
        return;
    }
    if (fault_already_latched()) {
        assert_hardware_fault_cut();
        return;
    }
    /* Both decoded MAX31865 threshold bits still represent a terminal RTD
     * safety failure. Prefer the short diagnosis when both are reported. */
    if (short_fault) {
        enter_hardware_latched_fault(FAULT_PROBE_SHORT);
    } else if (open_fault) {
        enter_hardware_latched_fault(FAULT_PROBE_OPEN);
    }
}

void state_machine_report_rtd_frozen(void) {
    if (fault_already_latched()) {
        assert_hardware_fault_cut();
        return;
    }
    enter_hardware_latched_fault(FAULT_ADC_STUCK);
}

void state_machine_report_latched_fault(fault_code_t fault) {
    if (fault_already_latched()) {
        assert_hardware_fault_cut();
        return;
    }
    enter_hardware_latched_fault(fault);
}

void state_machine_report_pan_contact_lost(void) {
    /* EVENT_CONTACT_LOST: a self-loop in PREHEAT and HEATING; D1 holds the power at 0. */
    if (sm_ctx.current_state == STATE_PREHEAT || sm_ctx.current_state == STATE_HEATING) {
        state_handlers_notice("PAN MUST TOUCH SENSOR");
        buzzer_beep(BEEP_PAN_REMOVED_MS);
    }
}

/* Self-test stubs */
extern bool test_adc_calibration(void);
extern bool test_pwm_generation(void);
extern bool test_fan_operation(void);
extern bool test_hardware_comparators(void);
extern bool test_rtd_sensor(void);
extern bool test_display_communication(void);
extern bool test_eeprom_read(void);

/* ============================================================================
 * Public API
 * ============================================================================ */

void state_machine_init(void) {
    /* Reset all state machine context to defaults */
    sm_ctx.current_state = STATE_INIT;
    sm_ctx.previous_state = STATE_INIT;
    sm_ctx.fault_code = FAULT_NONE;
    sm_ctx.state_entry_time = 0;
    sm_ctx.state_duration = 0;
    
    /* Reset state-specific data */
    sm_ctx.pan_detect_confidence = 0;
    sm_ctx.pan_absent_count = 0;
    sm_ctx.initial_pan_impedance = 0.0f;
    sm_ctx.cooldown_start_temp = 0.0f;
    sm_ctx.countdown_timer_ms = 0;
    
    /* Reset user inputs to defaults */
    sm_ctx.target_temperature = COOK_FIRST_TARGET_C;
    sm_ctx.cooking_time_ms = 0;
    sm_ctx.cooking_timer_enabled = false;
    sm_ctx.intensity_level = 10;
    cook_menu_init(&sm_ctx.menu);
    sm_ctx.timer_set_ms = 0;
    sm_ctx.timer_end = COOK_END_STOP;
    sm_ctx.keep_warm = false;
    sm_ctx.warm_c = COOK_KEEP_WARM_C;
    sm_ctx.use_probe = false;
    probe_loop_init(&sm_ctx.probe);
    
    /* Reset profile */
    profile_init_status(&sm_ctx.profile);

    state_handlers_notes_reset();

    /* L3 rim / coil sensor plausibility */
    state_handlers_thermal_plaus_reset();

    /* Reset message display state */
    sm_ctx.message_pending = false;
    sm_ctx.message_next_state = STATE_INIT;
    sm_ctx.message_start_time = 0;
    
    /* Reset timing */
    sm_ctx.last_update_time_ms = 0;
    
    /* Reset runaway interlock latch */
    sm_ctx.runaway_latched = false;
    /* Discard the previous sample when restarting the state machine.  The
     * runaway-rate guard must never compare a new boot/test epoch against a
     * timestamp and temperature from the prior epoch. */
    sm_ctx.last_pan_temp_c = 0.0f;
    sm_ctx.last_pan_temp_time_ms = 0;

    /* Reset stuck-sensor counters */
    sm_ctx.pan_temp_stuck_count = 0;
    sm_ctx.heatsink_temp_stuck_count = 0;
    sm_ctx.prev_stuck_check_temp = -1.0f;

#ifdef TEMPER_PAN_CONTROL_C1
    /* Power-up: the time of the last cook is unknown, so the cold soak (D-SOAK) counts from here. */
    pan_control_soak_restart();
#endif

    transition_to(STATE_INIT);
}

void state_machine_start_profile(const cooking_profile_t *profile) {
#if CONFIG_TEMPER_POWER_MODE_BENCH
    return; /* Only the explicit bench console may request a pulse. */
#endif
    if (sm_ctx.current_state != STATE_IDLE) return;
    
    profile_start(&sm_ctx.profile, profile, get_time_ms());
    transition_to(STATE_PAN_DET);
}

extern void watchdog_hardware_feed(void);
void state_machine_control_complete(bool monitor_progress, bool rtd_fresh) {
    if (monitor_progress && rtd_fresh) watchdog_hardware_feed();
}

void state_machine_update(void) {
    /* Update state duration */
    uint32_t now = get_time_ms();
    sm_ctx.state_duration = now - sm_ctx.state_entry_time;
    
#ifdef TEMPER_PAN_CONTROL_C1
    /* Cold-soak history (D-SOAK), in every state. */
    pan_control_soak_note(now);
#endif

    state_handlers_notes();

    /* Runaway boundary interlock: check before ALL state-specific logic.
     * This fires even during message display to ensure safety-critical
     * events preempt all normal operation. */
    check_runaway_boundary();

    /* BIAS_GOOD checks 1 and 3 (B13 H2): every tick, every state, keyed to PERMIT_RB. */
    if (check_bias_good()) return;

    /* Power flows on after a stop: nothing the user presses may hide that or lead out of it. */
    if (power_stage_still_on()) {
        sm_ctx.message_pending = false;
        if (!fault_already_latched()) enter_hardware_latched_fault(FAULT_POWER_STAGE);
        state_handlers_unplug();
        return;
    }

#if !CONFIG_TEMPER_POWER_MODE_BENCH
    /* A tripped bridge stays off until the MCU resets, whatever the state asks for. Say so in every
     * state. POST covers INIT; the specific causes keep their own codes. */
    if (power_stage_tripped() && sm_ctx.current_state != STATE_INIT && !fault_already_latched()) {
        sm_ctx.message_pending = false;
        enter_hardware_latched_fault(
                                     power_stage_stuck()                ? FAULT_POWER_STAGE :
                                     power_bus_fault_tripped()          ? FAULT_IGBT_SHORT
                                     : power_tank_overcurrent_tripped() ? FAULT_OVER_CURRENT
                                                                        : FAULT_POWER_STAGE);
        return;
    }
#endif

    /* Handle non-blocking message display */
    if (sm_ctx.message_pending) {
        if ((now - sm_ctx.message_start_time) >= MESSAGE_DISPLAY_TIME_MS) {
            sm_ctx.message_pending = false;
            transition_to(sm_ctx.message_next_state);
            return;
        }
        /* Still displaying message - feed software watchdog but skip state logic */
        watchdog_feed();
        return;
    }
    
    /* Calculate dt for timer decrement */
    uint32_t dt_ms = 0;
    if (sm_ctx.last_update_time_ms > 0) {
        dt_ms = now - sm_ctx.last_update_time_ms;
    }
    sm_ctx.last_update_time_ms = now;
    
    /* Decrement cooking timer if active */
    if (sm_ctx.cooking_timer_enabled && sm_ctx.cooking_time_ms > 0 && state_handlers_timer_counts()) {
        if (dt_ms >= sm_ctx.cooking_time_ms) {
            sm_ctx.cooking_time_ms = 0;
        } else {
            sm_ctx.cooking_time_ms -= dt_ms;
        }
    }

    /* Run current state update function */
    switch (sm_ctx.current_state) {
        case STATE_INIT:     state_init_update();     break;
        case STATE_IDLE:     state_idle_update();     break;
        case STATE_PAN_DET:  state_pan_det_update();  break;
        case STATE_PREHEAT:  state_preheat_update();  break;
        case STATE_HEATING:  state_heating_update();  break;
        case STATE_NO_PAN:   state_no_pan_update();   break;
        case STATE_COOLDOWN: state_cooldown_update(); break;
        case STATE_FAULT:    state_fault_update();    break;
        case STATE_RUNAWAY_FAULT: state_runaway_fault_update(); break;
        default:
            sm_ctx.fault_code = FAULT_SELF_TEST_FAILED;
            transition_to(STATE_FAULT);
            break;
    }
}

void state_machine_set_target_temp(float temp_celsius) {
    if (temp_celsius >= MIN_TEMP && temp_celsius <= COOK_MAX_TARGET_C) {
        sm_ctx.target_temperature = temp_celsius;
    }
}

system_state_t state_machine_get_state(void) {
    return sm_ctx.current_state;
}

bool state_machine_sounder(void) {
#if CONFIG_TEMPER_POWER_MODE_INHIBITED
    /* This image never heats, so its self test never passes: that is how it stands on the bench, not an alarm. */
    if (sm_ctx.fault_code == FAULT_SELF_TEST_FAILED && !power_stage_alarm()) return false;
#endif
    return sm_ctx.current_state == STATE_FAULT || sm_ctx.current_state == STATE_RUNAWAY_FAULT;
}

fault_code_t state_machine_get_fault(void) {
    return sm_ctx.fault_code;
}

const char* state_machine_get_fault_string(fault_code_t code) {
    for (size_t i = 0; i < FAULT_COUNT; i++) {
        if (fault_name_table[i].value == code) return fault_name_table[i].name;
    }
    return "UNKNOWN FAULT";
}

const char* state_machine_get_state_string(system_state_t state) {
    for (size_t i = 0; i < STATE_COUNT; i++) {
        if (state_name_table[i].value == state) return state_name_table[i].name;
    }
    return "UNKNOWN";
}

void state_machine_set_timer(bool enabled, uint32_t time_ms) {
    sm_ctx.cooking_timer_enabled = enabled;
    sm_ctx.cooking_time_ms = time_ms;
    sm_ctx.timer_set_ms = enabled ? time_ms : 0u;
}

void state_machine_set_intensity(uint8_t level) {
    if (level >= 1 && level <= 10) {
        sm_ctx.intensity_level = level;
    }
}

uint8_t state_machine_get_intensity(void) {
    return sm_ctx.intensity_level;
}

void state_machine_force_state(system_state_t new_state) {
    transition_to(new_state);
}

/* ============================================================================
 * Helper Functions
 * ============================================================================ */

static const char *s_self_test_why;

const char *self_test_failure(void) { return s_self_test_why; }

bool run_self_test(void) {
    static const struct { bool (*run)(void); const char *fails; } TESTS[] = {
        {test_adc_calibration, "SENSOR J1 OR J2"}, /* open, shorted, or a coil in a cold room */
#if CONFIG_TEMPER_POWER_MODE_BENCH
        {bench_pwm_qualified, "PWM PADS NOT CHECKED"}, /* measured pad captures with RUN_EN low */
#else
        {test_pwm_generation, "PWM NOT RUNNING"},
#endif
        {test_fan_operation, "A FAN IS NOT TURNING"},
        {test_hardware_comparators, "SENSOR OFF OR TOO HOT"},
        {test_rtd_sensor, "NO PAN SENSOR READING"},
        {test_display_communication, "PANEL NOT ANSWERING"},
        {test_eeprom_read, "SETTINGS MEMORY"},
    };
    for (unsigned i = 0; i < sizeof TESTS / sizeof TESTS[0]; i++) {
        s_self_test_why = TESTS[i].fails;
        if (!TESTS[i].run()) return false;
    }
    s_self_test_why = NULL;
    return true;
}

void transition_to(system_state_t new_state) {
    /* Runaway interlock: block all transitions once latched */
    if (sm_ctx.runaway_latched && new_state != STATE_RUNAWAY_FAULT) {
        return;
    }

    /* Stop low-temperature control if transitioning out of heating state */
    if (sm_ctx.current_state == STATE_HEATING) {
        /* low_temp_stop(); */
    }
#ifdef TEMPER_PAN_CONTROL_C1
    /* Leaving the power states stops the C1 loop (command 0). */
    if ((sm_ctx.current_state == STATE_PREHEAT || sm_ctx.current_state == STATE_HEATING) &&
        new_state != STATE_PREHEAT && new_state != STATE_HEATING) {
        pan_control_stop();
    }
#endif

    /* Record previous state */
    sm_ctx.previous_state = sm_ctx.current_state;
    sm_ctx.current_state = new_state;
    sm_ctx.state_entry_time = get_time_ms();
    sm_ctx.state_duration = 0;

    /* Reset burst mode on any transition */
    /* low_temp_stop(); */

#ifdef ESP_PLATFORM
    ESP_LOGI(TAG, "State transition: %s -> %s",
             state_machine_get_state_string(sm_ctx.previous_state),
             state_machine_get_state_string(new_state));
#endif

    /* Call entry function for new state */
    switch (new_state) {
        case STATE_INIT:     state_init_entry();     break;
        case STATE_IDLE:     state_idle_entry();     break;
        case STATE_PAN_DET:  state_pan_det_entry();  break;
        case STATE_PREHEAT:  state_preheat_entry();  break;
        case STATE_HEATING:  state_heating_entry();  break;
        case STATE_NO_PAN:   state_no_pan_entry();   break;
        case STATE_COOLDOWN: state_cooldown_entry(); break;
        case STATE_FAULT:    state_fault_entry();    break;
        case STATE_RUNAWAY_FAULT: state_runaway_fault_entry(); break;
        default:
            sm_ctx.fault_code = FAULT_SELF_TEST_FAILED;
            transition_to(STATE_FAULT);
            break;
    }
}

bool check_safety_interlocks(void) {
    /* Keep the original 95/165 C limits. They are nominal and do not
     * guarantee trip order over ADC error. BENCH has an earlier stop too. */
    float hs_c = read_heatsink_temperature();
    float coil_c = read_coil_temperature();
    bool stop = !isfinite(hs_c) || !isfinite(coil_c) ||
                hs_c > COOK_SINK_TRIP_C || coil_c >= COIL_FW_TRIP_C;
#if CONFIG_TEMPER_POWER_MODE_BENCH
    stop |= thermal_pilot_stop_required(hs_c, coil_c);
#endif
    if (stop) {
        enter_hardware_latched_fault(FAULT_OVER_TEMP);
        return true;
    }

    /* U15 (board_watch.h): no air over the board, or a bead that must be there and is not. */
    if (board_stop() != NULL) {
        enter_hardware_latched_fault(FAULT_OVER_TEMP);
        return true;
    }

    /* Over-current: the hardware bus fault / PERMIT drop (FAULT_IGBT_SHORT) takes priority over
     * the n21 binding's tank-current trip (FAULT_OVER_CURRENT). The trip levels are the hardware
     * comparators' and the binding's (n21_config_t tank_peak_trip_a / tank_rms_trip_a). */
    if (power_bus_fault_tripped()) {
        enter_hardware_latched_fault(FAULT_IGBT_SHORT);
        return true;
    }
    if (power_tank_overcurrent_tripped()) {
        enter_hardware_latched_fault(FAULT_OVER_CURRENT);
        return true;
    }

    /* Fan failure check */
    if (!is_fan_running()) {
        enter_hardware_latched_fault(FAULT_FAN_FAILURE);
        return true;
    }

    /* RTD probe checks */
    float rtd_resistance = read_rtd_resistance();
    /* Preserve the legacy gross-open condition for its SIL diagnostic while
     * the MAX31865 guard threshold below provides the PT100 safety boundary. */
    if (rtd_resistance > RTD_GROSS_OPEN_DIAGNOSTIC_OHM) {
        enter_hardware_latched_fault(FAULT_PROBE_OPEN);
        return true;
    }
    if (rtd_resistance >= RTD_OPEN_FAULT_OHM) {
        enter_hardware_latched_fault(FAULT_PROBE_OPEN);
        return true;
    }
    if (rtd_resistance <= RTD_SHORT_FAULT_OHM) {
        enter_hardware_latched_fault(FAULT_PROBE_SHORT);
        return true;
    }

#ifndef TEMPER_PAN_CONTROL_C1
    /* C1 builds: 49 identical 15-bit codes are normal; rtd_service's stale and 250-code frozen checks
     * replace this one (sensor-r3 D-STALE). */
    /* ADC stuck check — identical pan temperature across consecutive reads
     * indicates a frozen sensor. Uses its own tracking separate from the
     * runaway rate-of-rise tracker (which updates every pass). */
    float pan_temp = read_pan_temperature();
    if (sm_ctx.prev_stuck_check_temp == pan_temp) {
        sm_ctx.pan_temp_stuck_count++;
        if (sm_ctx.pan_temp_stuck_count >= 49) {
            enter_hardware_latched_fault(FAULT_ADC_STUCK);
            sm_ctx.prev_stuck_check_temp = -1.0f;
            sm_ctx.pan_temp_stuck_count = 0;
            return true;
        }
    } else {
        sm_ctx.pan_temp_stuck_count = 0;
        sm_ctx.prev_stuck_check_temp = pan_temp;
    }
#endif

    return false;
}

/* B13 H2 checks 1 and 3 (option P, c50-permit-gate). Both debouncers advance on every tick, in
 * every state, so a fault can never be judged on a stale run. In FAULT / RUNAWAY_FAULT nothing is
 * entered: the power is already off, the platform keeps check 1 latched, and a fault that clears
 * to INIT meets it again on the next tick. A pending message (show_message_then_transition) is
 * cancelled so it cannot later move the machine out of FAULT. Check 1 and check 3 cannot both
 * hold (PERMIT_RB low vs high). A bias collapse that also trips BUS_FAULT at once drops
 * PERMIT, so check 3 is never judged and the bus fault keeps its code. A thermostat's is slower: power_watch.h. */
static bool check_bias_good(void) {
    bool stuck = false, lost = false;
    power_bias_step(&stuck, &lost);
    if (sm_ctx.current_state == STATE_FAULT || sm_ctx.current_state == STATE_RUNAWAY_FAULT) {
        return false;
    }
    if (!stuck && !lost) return false;
    sm_ctx.message_pending = false;
    enter_hardware_latched_fault(stuck ? FAULT_BIAS_GOOD_STUCK : FAULT_BIAS_GOOD_LOST);
    return true;
}

static void check_runaway_boundary(void) {
    /* If already latched, nothing to check */
    if (sm_ctx.runaway_latched) return;

    /* A conversion that is evidently a sensor failure, or no conversion at all, is not a
     * temperature: an open element converts to 988.7 degC. It latches the probe fault with the
     * same hardware cut, not the RUNAWAY lockout (sensor-r3 D-OPEN; owner 2026-11-24). A plausible
     * reading above the limit still latches below, flagged by the 360 degC threshold or not. */
    rtd_sensor_fail_t sensor = read_pan_sensor_failure();
    if (sensor != RTD_SENSOR_OK) {
        state_machine_report_rtd_device_fault(sensor == RTD_SENSOR_FAIL_SHORT,
                                              sensor == RTD_SENSOR_FAIL_OPEN, NULL);
        return;
    }

    float temp = read_pan_temperature();
    uint32_t now = get_time_ms();

    /* NaN/infinite temperature → immediate breach */
    if (!isfinite(temp)) {
        sm_ctx.fault_code = FAULT_RUNAWAY_BOUNDARY;
        goto trigger_runaway;
    }

    /* Absolute temperature check */
    if (temp > g_config.runaway.max_absolute_temp_c) {
        sm_ctx.fault_code = FAULT_RUNAWAY_BOUNDARY;
        goto trigger_runaway;
    }

#ifdef TEMPER_PAN_CONTROL_C1
    /* R1 sustained rise (pan_supervisor.c): 1 s means rising > 15 K/s for 5 blocks. The 10 ms check
     * below trips on C1 noise and on a preheated pan placed on the sensor (sensor-r3 D-RUN). */
    if (pan_control_rate_sample(temp, now)) {
        sm_ctx.fault_code = FAULT_RUNAWAY_BOUNDARY;
        goto trigger_runaway;
    }
#else
    /* Rate-of-rise check (requires at least one prior reading) */
    if (sm_ctx.last_pan_temp_time_ms > 0) {
        uint32_t dt_ms = now - sm_ctx.last_pan_temp_time_ms;
        if (dt_ms >= 10) {  /* Minimum 10ms to avoid noise amplification */
            float dt_s = dt_ms / 1000.0f;
            float rate = (temp - sm_ctx.last_pan_temp_c) / dt_s;
            if (rate > g_config.runaway.max_temp_rise_rate_c_per_s) {
                sm_ctx.fault_code = FAULT_RUNAWAY_BOUNDARY;
                goto trigger_runaway;
            }
        }
    }

#endif
    /* Store for next iteration */
    sm_ctx.last_pan_temp_c = temp;
    sm_ctx.last_pan_temp_time_ms = now;
    return;

trigger_runaway:
    /* Hardware-level cut: RUN_EN low, latched (PERMIT = latch AND RUN_EN, C23) */
#ifdef ESP_PLATFORM
    (void)ctrl_board_run_en_kill();
#endif
    /* Software-level cut: disable PWM and power */
    trigger_hardware_shutdown();

    sm_ctx.runaway_latched = true;
    transition_to(STATE_RUNAWAY_FAULT);
}

void state_machine_reset_temp_baseline(void) {
    sm_ctx.last_pan_temp_c = read_pan_temperature();
    sm_ctx.last_pan_temp_time_ms = get_time_ms();
#ifdef TEMPER_PAN_CONTROL_C1
    pan_control_rate_reset();
#endif
}

void state_machine_reset_stuck_tracking(void) {
    sm_ctx.prev_stuck_check_temp = -1.0f;
    sm_ctx.pan_temp_stuck_count = 0;
}

bool fault_cleared(void) {
    float rtd_resistance;

    /* RUNAWAY_FAULT is hardware-latched; never software-clearable */
    if (sm_ctx.current_state == STATE_RUNAWAY_FAULT) {
        return false;
    }
    
#ifdef TEMPER_PAN_CONTROL_C1
    /* A stopped MAX31865 service needs a power cycle; its report may have been absorbed by another
     * latched fault, so this holds for every fault (sensor-r3 D-RESET). */
    if (!pan_control_sensor_ready()) {
        return false;
    }
#endif

    switch (sm_ctx.fault_code) {
        case FAULT_OVER_TEMP: {
            /* A clipped reading is not evidence of recovery, even when the
             * numerical floor is well below both recovery thresholds. */
            bool hs_low = true, coil_low = true;
            float hs = read_heatsink_temperature_status(&hs_low);
            float coil = read_coil_temperature_status(&coil_low);
            return board_stop() == NULL && !hs_low && !coil_low && isfinite(hs) && isfinite(coil) &&
                   hs < SINK_FW_RECOVER_C && coil < COIL_FW_RECOVER_C;
        }

        case FAULT_FAN_FAILURE:
            return is_fan_running();

        case FAULT_PROBE_OPEN:
        case FAULT_PROBE_SHORT:
            rtd_resistance = read_rtd_resistance();
            /* Do not permit reset while the inclusive MAX31865 guard window
             * still reports a short or open/out-of-range PT100 condition. */
            if (!(rtd_resistance > RTD_SHORT_FAULT_OHM &&
                  rtd_resistance < RTD_OPEN_FAULT_OHM) ||
                read_pan_sensor_failure() != RTD_SENSOR_OK) {
                return false;
            }
            /* RUN_EN killed until MCU reset: a reset would reach IDLE with a stage that cannot
             * start, so it is refused and the display says why (state_fault_update). */
            if (!power_path_rearmable()) {
                return false;
            }
            return rtd_reset_verified();

        case FAULT_SELF_TEST_FAILED:
            /* POST cannot pass with the interlock latch tripped. INIT asks for the reset, then runs
             * the whole POST before IDLE. */
            if (power_arm_state() == POWER_ARM_NEEDS_RESET) return true;
            return run_self_test();

        case FAULT_RUNAWAY_BOUNDARY:
            return false;  /* Never clearable by software */

#ifdef TEMPER_PAN_CONTROL_C1
        case FAULT_PROBE_LEAKAGE:
            /* Only a cold-soak latch clears, once the Pt100 agrees with the heatsink again (D-SOAK). */
            return pan_control_cold_soak_clearable();
#endif

        case FAULT_BIAS_GOOD_STUCK:
            /* U40 / the heartbeat chain cannot go low (check 1): the platform's verdict is
             * latched until the next power-on. Power cycle. */
            return false;

        case FAULT_BIAS_GOOD_LOST:
            /* A monitored HOT rail or the heartbeat chain failed mid-run: power cycle, as for
             * FAULT_IGBT_SHORT. */
            return false;

        case FAULT_NONE:
            return true;   /* No active fault */

        default:
            return false;  /* Most faults require power cycle */
    }
}

/**
 * @brief Non-blocking message display with state transition
 * 
 * Shows a message for MESSAGE_DISPLAY_TIME_MS then transitions to next_state.
 * This replaces blocking delay_ms() calls.
 */
void show_message_then_transition(const char *msg, system_state_t next_state) {
    /* Every caller is leaving a cooking state, and no state logic (STOP button, interlocks, control
     * loop) runs until the message ends. */
#ifdef TEMPER_PAN_CONTROL_C1
    pan_control_stop();
#else
    power_set_level(0);
#endif
    display_show_message(msg);
    sm_ctx.message_pending = true;
    sm_ctx.message_next_state = next_state;
    sm_ctx.message_start_time = get_time_ms();
}
