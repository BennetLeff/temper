/**
 * @file state_machine_stubs.c
 * @brief Stub implementations for state_machine.c external dependencies
 * 
 * All state_machine.c extern functions are stubbed here with controllable
 * behavior for unit testing. Tests can use mock_sm_* functions to:
 * - Set return values for sensor readings
 * - Simulate button presses
 * - Inject faults
 * - Advance simulated time
 * 
 * This file is compiled for HOST_BUILD only (not ESP32).
 */

#include "../components/control/cook_menu.h"
#include <stdint.h>
#include <stdbool.h>
#include <string.h>
#include <math.h>
#include "../main/state_machine.h"
#include "../main/state_handlers.h"
#include "../config.h"
#include "../components/sensors/include/rtd_convert.h"

/* Pan detection result type (matches state_machine.c local typedef) */
#include "../main/power_arm.h"
typedef enum { PAN_ABSENT, PAN_PRESENT, PAN_UNKNOWN } pan_status_t;

/* ============================================================================
 * Mock State (controllable from tests)
 * ============================================================================ */

static struct {
    /* Time simulation */
    uint32_t current_time_ms;
    
    /* Sensor readings */
    float pan_temperature;
    rtd_sensor_fail_t pan_sensor_failure;
    bool rtd_reset_refused;
    bool power_path_killed;
    float heatsink_temperature;
    float dc_bus_current;
    float rtd_resistance;
    bool power_bus_fault;        /* BUS_FAULT / PERMIT drop (native-21) */
    bool power_tank_trip;        /* n21 CT peak / RMS trip latched */
    /* BIAS_GOOD read-back (power board J4.1, B13 H2, option P: BIAS_GOOD = bias_ok AND PERMIT).
     * The platform owns the level decoding and the debounce (platform_logic.c platform_bias_*,
     * test_platform_logic.c) and the binding the start sequence (n21_binding.c,
     * test_n21_binding.c); the state machine sees only their verdicts, modelled here:
     *   PERMIT (modelled) = power requested AND the start not refused AND no bus fault;
     *   a power request rising from zero is a gate rise: refused if the bias is not ok (check 2);
     *   power_bias_step(): stuck = bias_stuck (check 1), lost = PERMIT AND NOT bias_ok (check 3).
     * Defaults = a healthy board (or no J4.1 input fitted). */
    bool bias_good;              /* bias_ok: the LS / HS-A / HS-B monitors good, heartbeat running */
    bool bias_stuck;             /* check 1 verdict (U40 stuck high etc.) */
    bool pan_refused;            /* binding pan refusal; cleared when the request goes to zero */
    bool bias_refused;           /* check 2: the current request was refused (power 0 clears) */
    uint32_t bias_step_calls;    /* power_bias_step() calls: once per state_machine_update() */
    uint32_t bias_gate_rises;    /* modelled start sequences (requests rising from zero) */
    float pan_impedance;
    float rim_temperature;      /* R36 rim NTC */
    bool rim_valid;
    bool rim_cold_or_open;      /* rim node above the ADC range (cold) or open */
    bool rim_sensor_fault, coil_sensor_fault; /* last thermal_set_sensor_faults() */
    uint8_t thermal_cap_pct;    /* L3 coil derate + blower stall cap */
    bool blower_start_permitted; /* stage 16 (C33): false = PS3 absent */
    bool coil_cold_or_open, sink_cold_or_open;
    float coil_temperature;     /* L3 coil NTC (Semitec 104GT-2) */
    
    /* Pan detection */
    pan_status_t pan_status;
    
    /* Button states */
    bool button_start_pressed;
    bool button_stop_pressed;
    bool button_temp_up_pressed;
    bool button_temp_down_pressed;
    bool button_back_pressed;
    bool button_start_enabled;
    
    /* System states */
    bool fan_running;
    uint8_t power_level;
    uint8_t pwm_duty_cycle;
    fan_speed_t fan_speed;
    bool pll_enabled;
    led_pattern_t led_pattern;
    
    /* Self-test results */
    bool test_adc_pass;
    bool test_pwm_pass;
    bool test_fan_pass;
    bool test_comparators_pass;
    bool test_rtd_pass;
    bool test_display_pass;
    bool test_eeprom_pass;
    
    /* Call counters for verification */
    uint32_t power_set_level_calls;
    uint32_t pwm_disable_calls;
    uint32_t watchdog_feed_calls;
    uint32_t watchdog_hw_feed_calls;
    uint32_t eeprom_log_fault_calls;
    uint32_t trigger_shutdown_calls;
    uint32_t buzzer_beep_calls;
    uint32_t display_message_calls;
    
    /* Last logged fault */
    fault_code_t last_logged_fault;
    
    /* Last display message */
    char last_display_message[64];
    
} mock_sm_state = {
    .current_time_ms = 0,
    .pan_temperature = 25.0f,
    .heatsink_temperature = 25.0f,
    .dc_bus_current = 0.0f,
    .rtd_resistance = 100.0f,  /* PT100 at ~25°C */
    .pan_impedance = 5.0f,
    .rim_temperature = 25.0f,
    .rim_valid = true,
    .thermal_cap_pct = 100,
    .blower_start_permitted = true,
    .bias_good = true,
    .coil_temperature = 25.0f,
    .pan_status = PAN_ABSENT,
    .button_start_pressed = false,
    .button_stop_pressed = false,
    .button_temp_up_pressed = false,
    .button_temp_down_pressed = false,
    .button_back_pressed = false,
    .button_start_enabled = true,
    .fan_running = true,
    .power_level = 0,
    .pwm_duty_cycle = 0,
    .fan_speed = FAN_SPEED_OFF,
    .pll_enabled = false,
    .led_pattern = LED_OFF,
    .test_adc_pass = true,
    .test_pwm_pass = true,
    .test_fan_pass = true,
    .test_comparators_pass = true,
    .test_rtd_pass = true,
    .test_display_pass = true,
    .test_eeprom_pass = true,
    .power_set_level_calls = 0,
    .pwm_disable_calls = 0,
    .watchdog_feed_calls = 0,
    .watchdog_hw_feed_calls = 0,
    .eeprom_log_fault_calls = 0,
    .trigger_shutdown_calls = 0,
    .buzzer_beep_calls = 0,
    .display_message_calls = 0,
    .last_logged_fault = FAULT_NONE,
    .last_display_message = "",
};

/* ============================================================================
 * Mock Control Functions (called from tests)
 * ============================================================================ */

void mock_flash_write(void); /* below */
#ifdef TEMPER_PAN_CONTROL_C1
void mock_sm_set_heatsink_ntc_state(int state);
void mock_soak_nvs_erase(void);
#endif

static bool s_alarm; /* the continuous one; a beep never ends it (platform_logic.c) */
bool mock_sm_get_alarm(void) { return s_alarm; }
uint32_t s_prefs;
float mock_glass_rim_c = 20.0f;
float read_glass_rim(void) { return mock_glass_rim_c; }
bool mock_sm_fahrenheit;
void display_set_fahrenheit(bool on) { mock_sm_fahrenheit = on; }
uint64_t s_cut_word; /* the cook a fault cut off: gone with mock_sm_reset, kept over state_machine_init */
uint64_t mock_sm_live; /* the cook that runs, in memory that a reset leaves alone: likewise */
uint64_t cook_live(void) { return mock_sm_live; }
void cook_live_set(uint64_t w) { mock_sm_live = w; }
void mock_sm_reset(void) {
    s_cut_word = mock_sm_live = 0u;
    s_prefs = 0u;
    mock_glass_rim_c = 20.0f;
    extern void mock_sm_set_arm(int state, bool grants);
    mock_sm_set_arm(POWER_ARM_READY, false);
    extern void mock_sm_set_stage_tripped(bool t);
    mock_sm_set_stage_tripped(false);
    extern void mock_sm_set_armed(bool a);
    mock_sm_set_armed(false);
    extern void mock_sm_set_board(const char *stop, const char *notice);
    mock_sm_set_board(NULL, NULL);
    extern void mock_sm_set_still_on(bool s);
    mock_sm_set_still_on(false);
    extern void mock_sm_set_stuck(bool s);
    mock_sm_set_stuck(false);
    extern void mock_sm_set_alarm(bool a);
    mock_sm_set_alarm(false);
    s_alarm = false;
#ifdef TEMPER_PAN_CONTROL_C1
    mock_sm_set_heatsink_ntc_state(-1);
    mock_soak_nvs_erase();   /* a fresh unit; a power cycle is state_machine_init() alone */
#endif
    memset(&mock_sm_state, 0, sizeof(mock_sm_state));
    mock_sm_state.pan_temperature = 25.0f;
    mock_sm_state.pan_sensor_failure = RTD_SENSOR_OK;
    mock_sm_state.rtd_reset_refused = false;
    mock_sm_state.power_path_killed = false;
    mock_sm_state.heatsink_temperature = 25.0f;
    mock_sm_state.rtd_resistance = 100.0f;
    mock_sm_state.pan_impedance = 5.0f;
    mock_sm_state.fan_running = true;
    mock_sm_state.button_start_enabled = true;
    mock_sm_state.test_adc_pass = true;
    mock_sm_state.test_pwm_pass = true;
    mock_sm_state.test_fan_pass = true;
    mock_sm_state.test_comparators_pass = true;
    mock_sm_state.test_rtd_pass = true;
    mock_sm_state.test_display_pass = true;
    mock_sm_state.test_eeprom_pass = true;
    mock_sm_state.rim_temperature = 25.0f;
    mock_sm_state.rim_valid = true;
    mock_sm_state.thermal_cap_pct = 100;
    mock_sm_state.blower_start_permitted = true;
    mock_sm_state.bias_good = true;
    mock_sm_state.coil_temperature = 25.0f;
    mock_sm_state.coil_cold_or_open = mock_sm_state.sink_cold_or_open = false;
}

void mock_sm_set_bias_good(bool high) { mock_sm_state.bias_good = high; }
void mock_sm_set_bias_stuck(bool stuck) { mock_sm_state.bias_stuck = stuck; }
void mock_sm_set_pan_refused(bool refused) { mock_sm_state.pan_refused = refused; }
void mock_sm_set_bias_start_refused(bool refused) { mock_sm_state.bias_refused = refused; }
bool mock_sm_get_bias_start_refused(void) { return mock_sm_state.bias_refused; }
uint32_t mock_sm_get_bias_step_count(void) { return mock_sm_state.bias_step_calls; }
uint32_t mock_sm_get_bias_gate_rises(void) { return mock_sm_state.bias_gate_rises; }

void mock_sm_set_blower_start_permitted(bool permitted) {
    mock_sm_state.blower_start_permitted = permitted;
}

void mock_sm_set_rim_temperature(float temp_c, bool valid) {
    mock_sm_state.rim_temperature = temp_c;
    mock_sm_state.rim_valid = valid;
    mock_sm_state.rim_cold_or_open = false;
}

/* Rim node above the ADC's range: cold (< ~70 C) or open - indistinguishable, reading invalid. */
void mock_sm_set_rim_cold_or_open(void) {
    mock_sm_state.rim_temperature = NAN;
    mock_sm_state.rim_valid = false;
    mock_sm_state.rim_cold_or_open = true;
}

bool mock_sm_get_rim_sensor_fault(void) { return mock_sm_state.rim_sensor_fault; }
bool mock_sm_get_coil_sensor_fault(void) { return mock_sm_state.coil_sensor_fault; }

void mock_sm_set_thermal_cap(uint8_t pct) {
    mock_sm_state.thermal_cap_pct = pct;
}

void mock_sm_set_coil_temperature(float temp_c) {
    mock_sm_state.coil_temperature = temp_c;
    mock_sm_state.coil_cold_or_open = false;
}

void mock_sm_advance_time(uint32_t ms) {
    mock_sm_state.current_time_ms += ms;
}

void mock_sm_set_time(uint32_t ms) {
    mock_sm_state.current_time_ms = ms;
}

void mock_sm_set_pan_sensor_failure(rtd_sensor_fail_t failure) {
    mock_sm_state.pan_sensor_failure = failure;
}

void mock_sm_set_rtd_reset_verified(bool verified) {
    mock_sm_state.rtd_reset_refused = !verified;
}

void mock_sm_set_power_path_killed(bool killed) {
    mock_sm_state.power_path_killed = killed;
}

void mock_sm_set_pan_temperature(float temp_c) {
    mock_sm_state.pan_temperature = temp_c;
}

void mock_sm_set_heatsink_temperature(float temp_c) {
    mock_sm_state.heatsink_temperature = temp_c;
    mock_sm_state.sink_cold_or_open = false;
}

void mock_sm_set_dc_bus_current(float amps) {
    mock_sm_state.dc_bus_current = amps;
}

void mock_sm_set_rtd_resistance(float ohms) {
    mock_sm_state.rtd_resistance = ohms;
}

void mock_sm_set_power_bus_fault(bool tripped) {
    mock_sm_state.power_bus_fault = tripped;
}

void mock_sm_set_power_tank_trip(bool tripped) {
    mock_sm_state.power_tank_trip = tripped;
}

void mock_sm_set_pan_status(pan_status_t status) {
    mock_sm_state.pan_status = status;
}

void mock_sm_set_pan_impedance(float impedance) {
    mock_sm_state.pan_impedance = impedance;
}

void mock_sm_set_fan_running(bool running) {
    mock_sm_state.fan_running = running;
}

static uint32_t s_touches;
uint32_t panel_touches(void) { return s_touches; }
void mock_sm_press_button(button_id_t button) {
    s_touches++;
    switch (button) {
        case BUTTON_START: mock_sm_state.button_start_pressed = true; break;
        case BUTTON_STOP: mock_sm_state.button_stop_pressed = true; break;
        case BUTTON_TEMP_UP: mock_sm_state.button_temp_up_pressed = true; break;
        case BUTTON_TEMP_DOWN: mock_sm_state.button_temp_down_pressed = true; break;
        case BUTTON_BACK: mock_sm_state.button_back_pressed = true; break;
    }
}

void mock_sm_release_button(button_id_t button) {
    switch (button) {
        case BUTTON_START: mock_sm_state.button_start_pressed = false; break;
        case BUTTON_STOP: mock_sm_state.button_stop_pressed = false; break;
        case BUTTON_TEMP_UP: mock_sm_state.button_temp_up_pressed = false; break;
        case BUTTON_TEMP_DOWN: mock_sm_state.button_temp_down_pressed = false; break;
        case BUTTON_BACK: mock_sm_state.button_back_pressed = false; break;
    }
}

void mock_sm_release_all_buttons(void) {
    mock_sm_state.button_start_pressed = false;
    mock_sm_state.button_stop_pressed = false;
    mock_sm_state.button_temp_up_pressed = false;
    mock_sm_state.button_temp_down_pressed = false;
    mock_sm_state.button_back_pressed = false;
}

void mock_sm_set_selftest_results(bool adc, bool pwm, bool fan, bool comp, bool rtd, bool disp, bool eeprom) {
    mock_sm_state.test_adc_pass = adc;
    mock_sm_state.test_pwm_pass = pwm;
    mock_sm_state.test_fan_pass = fan;
    mock_sm_state.test_comparators_pass = comp;
    mock_sm_state.test_rtd_pass = rtd;
    mock_sm_state.test_display_pass = disp;
    mock_sm_state.test_eeprom_pass = eeprom;
}

void mock_sm_fail_selftest_adc(void) { mock_sm_state.test_adc_pass = false; }
void mock_sm_fail_selftest_pwm(void) { mock_sm_state.test_pwm_pass = false; }
void mock_sm_fail_selftest_fan(void) { mock_sm_state.test_fan_pass = false; }

/* Query mock state */
uint32_t mock_sm_get_power_level(void) { return mock_sm_state.power_level; }
uint32_t mock_sm_get_pwm_duty(void) { return mock_sm_state.pwm_duty_cycle; }
bool mock_sm_get_pll_enabled(void) { return mock_sm_state.pll_enabled; }
led_pattern_t mock_sm_get_led_pattern(void) { return mock_sm_state.led_pattern; }
fan_speed_t mock_sm_get_fan_speed(void) { return mock_sm_state.fan_speed; }
fault_code_t mock_sm_get_last_logged_fault(void) { return mock_sm_state.last_logged_fault; }
uint32_t mock_sm_get_buzzer_beeps(void) { return mock_sm_state.buzzer_beep_calls; }
const char* mock_sm_get_last_display_message(void) { return mock_sm_state.last_display_message; }

/* Call counters */
uint32_t mock_sm_get_watchdog_feed_count(void) { return mock_sm_state.watchdog_feed_calls; }
uint32_t mock_sm_get_watchdog_hw_feed_count(void) { return mock_sm_state.watchdog_hw_feed_calls; }
uint32_t mock_sm_get_eeprom_log_count(void) { return mock_sm_state.eeprom_log_fault_calls; }
uint32_t mock_sm_get_trigger_shutdown_count(void) { return mock_sm_state.trigger_shutdown_calls; }
uint32_t mock_sm_get_power_set_count(void) { return mock_sm_state.power_set_level_calls; }
uint32_t mock_sm_get_pwm_disable_count(void) { return mock_sm_state.pwm_disable_calls; }

/* ============================================================================
 * Stub Implementations for state_machine.c extern functions
 * ============================================================================ */

/* Time */
uint32_t get_time_ms(void) {
    return mock_sm_state.current_time_ms;
}

void delay_ms(uint32_t ms) {
    mock_sm_state.current_time_ms += ms;
}

/* Peripherals */
void peripherals_init(void) {
    /* No-op for tests */
}

void peripherals_enter_low_power(void) {
    /* No-op for tests */
}

void peripherals_exit_low_power(void) {
    /* No-op for tests */
}

/* LED */
void led_set_pattern(led_pattern_t pattern) {
    mock_sm_state.led_pattern = pattern;
}

/* Display */
void display_show_message(const char *msg) {
    mock_sm_state.display_message_calls++;
    if (msg) {
        strncpy(mock_sm_state.last_display_message, msg, sizeof(mock_sm_state.last_display_message) - 1);
        mock_sm_state.last_display_message[sizeof(mock_sm_state.last_display_message) - 1] = '\0';
    }
}

float mock_sm_shown_c;
void display_update_temperature(float temp) {
    mock_sm_shown_c = temp;
}

void display_update_countdown(uint16_t seconds) {
    (void)seconds;
}

/* The panel's second line (ui_esp32.c) after a fault. */
static char s_fault_line[32];
const char *mock_sm_get_fault_line(void) { return s_fault_line; }
void display_show_fault_name(const char *name) {
    strncpy(s_fault_line, name, sizeof s_fault_line - 1);
}
void display_show_fault(fault_code_t code) { display_show_fault_name(state_machine_get_fault_string(code)); }

/* Buzzer */
uint32_t mock_sm_last_beep_ms;
void buzzer_beep(uint32_t duration_ms) {
    mock_sm_last_beep_ms = duration_ms;
    mock_sm_state.buzzer_beep_calls++;
    (void)duration_ms;
}

void buzzer_beep_continuous(void) {
    s_alarm = true;
    mock_sm_state.buzzer_beep_calls++;
}

void buzzer_stop(void) {
    s_alarm = false;
}

/* Buttons */
/* Knob steps the UI task has counted and nobody has read yet: one per read, as on the target. */
static int s_queued_up;
void mock_sm_queue_knob_up(int n) { s_queued_up = n; }

bool (*mock_sm_buttons)(button_id_t); /* test_start_gate.c: the real panel logic in place of the levels below */
static const char *s_panel_words;
void mock_sm_set_panel_words(const char *w) { s_panel_words = w; }
const char *(*mock_sm_words)(void);
void (*mock_sm_hold_start)(void);
void panel_hold_start(void) { if (mock_sm_hold_start) mock_sm_hold_start(); }
const char *panel_words(void) { return mock_sm_words ? mock_sm_words() : s_panel_words; }

bool button_is_pressed(button_id_t button) {
    if (mock_sm_buttons) return mock_sm_buttons(button);
    switch (button) {
        case BUTTON_START: return mock_sm_state.button_start_pressed && mock_sm_state.button_start_enabled;
        case BUTTON_STOP: return mock_sm_state.button_stop_pressed;
        case BUTTON_TEMP_UP:
            if (s_queued_up > 0) { s_queued_up--; return true; }
            return mock_sm_state.button_temp_up_pressed;
        case BUTTON_TEMP_DOWN: return mock_sm_state.button_temp_down_pressed;
        case BUTTON_BACK: return mock_sm_state.button_back_pressed;
        default: return false;
    }
}

void (*mock_sm_enable)(button_id_t, bool);
void button_set_enabled(button_id_t button, bool enabled) {
    if (mock_sm_enable) mock_sm_enable(button, enabled);
    if (button == BUTTON_START) {
        mock_sm_state.button_start_enabled = enabled;
    }
}

/* PWM */
void pwm_set_duty_cycle(uint8_t duty) {
    mock_sm_state.pwm_duty_cycle = duty;
}

void pwm_disable_all(void) {
    mock_sm_state.pwm_disable_calls++;
    mock_sm_state.pwm_duty_cycle = 0;
}

/* Power */
void power_set_level(uint8_t level) {
    mock_sm_state.power_set_level_calls++;
    if (level == 0) {
        mock_sm_state.pan_refused = false;
        mock_sm_state.bias_refused = false;  /* request withdrawn (binding set_request(false)) */
    } else if (mock_sm_state.power_level == 0) {
        /* Gate rise: the binding's start sequence (B13 H2 check 2). */
        mock_sm_state.bias_gate_rises++;
        if (!mock_sm_state.bias_good) mock_sm_state.bias_refused = true;
    }
    mock_sm_state.power_level = level;
}

void power_enable(void) {
    /* No-op */
}

/* Fan */
void fan_set_speed(fan_speed_t speed) {
    mock_sm_state.fan_speed = speed;
}

void fan_set_auto_mode(bool enabled) {
    (void)enabled;
}

bool is_fan_running(void) {
    return mock_sm_state.fan_running;
}

/* Sensors */
rtd_sensor_fail_t read_pan_sensor_failure(void) {
    return mock_sm_state.pan_sensor_failure;
}

bool rtd_reset_verified(void) {
    return !mock_sm_state.rtd_reset_refused;
}

bool power_path_rearmable(void) {
    return !mock_sm_state.power_path_killed;
}

float read_pan_temperature(void) {
    return mock_sm_state.pan_temperature;
}

float read_heatsink_temperature(void) {
    return mock_sm_state.heatsink_temperature;
}

#ifdef TEMPER_PAN_CONTROL_C1
/* C1 builds: the heatsink NTC driver's reading for the cold-soak check
 * (main/pan_control.c, DECISIONS D-SOAK; main/board_peripherals.c on the
 * target). VALID at the mock heatsink temperature unless a test forces the
 * driver state (mock_sm_set_heatsink_ntc_state). */
#include <math.h>
#include "hs_ntc.h"
static int s_mock_hs_state = -1;

void mock_sm_set_heatsink_ntc_state(int state) {
    s_mock_hs_state = state;
}

/* NVS for the coil-off token (main/soak_store_nvs.c on the target; D-SOAKNV):
 * one u32 that survives mock_sm_reset() and state_machine_init(), as flash
 * survives a power cycle; tests clear it and inject failures. */
#include "pan_soak_store.h"
static struct {
    bool present;
    uint32_t value;
    bool fail_load, fail_save, fail_clear;
    uint32_t loads, saves, clears;
} s_mock_nvs;

static bool mock_nvs_load(void *ctx, uint32_t *v) {
    (void)ctx;
    s_mock_nvs.loads++;
    if (s_mock_nvs.fail_load || !s_mock_nvs.present) {
        return false;
    }
    *v = s_mock_nvs.value;
    return true;
}
static bool mock_nvs_save(void *ctx, uint32_t v) {
    (void)ctx;
    mock_flash_write();
    s_mock_nvs.saves++;
    if (s_mock_nvs.fail_save) {
        return false;
    }
    s_mock_nvs.present = true;
    s_mock_nvs.value = v;
    return true;
}
static bool mock_nvs_clear(void *ctx) {
    (void)ctx;
    mock_flash_write();
    s_mock_nvs.clears++;
    if (s_mock_nvs.fail_clear) {
        return false;
    }
    s_mock_nvs.present = false;
    return true;
}
static const pss_hal_t s_mock_pss_hal = {.load = mock_nvs_load, .save = mock_nvs_save,
                                         .clear = mock_nvs_clear, .ctx = NULL};
const pss_hal_t *pan_soak_store_hal(void) { return &s_mock_pss_hal; }

void mock_soak_nvs_erase(void) { memset(&s_mock_nvs, 0, sizeof(s_mock_nvs)); }
void mock_soak_nvs_put(uint32_t v) { s_mock_nvs.present = true; s_mock_nvs.value = v; }
bool mock_soak_nvs_get(uint32_t *v) { if (v != NULL) { *v = s_mock_nvs.value; } return s_mock_nvs.present; }
void mock_soak_nvs_fail(bool load, bool save, bool clear) {
    s_mock_nvs.fail_load = load;
    s_mock_nvs.fail_save = save;
    s_mock_nvs.fail_clear = clear;
}
uint32_t mock_soak_nvs_saves(void) { return s_mock_nvs.saves; }
uint32_t mock_soak_nvs_clears(void) { return s_mock_nvs.clears; }

bool read_heatsink_ntc(hs_ntc_reading_t *out) {
    hs_ntc_reading_t rd;
    memset(&rd, 0, sizeof(rd));
    rd.state = s_mock_hs_state >= 0 ? (hs_ntc_state_t)s_mock_hs_state : HS_NTC_VALID;
    rd.t_c = (rd.state == HS_NTC_VALID || rd.state == HS_NTC_SATURATED) ? mock_sm_state.heatsink_temperature
                                                                          : NAN;
    rd.t_raw_c = rd.t_c;
    rd.rail_nominal = true;
    rd.v3v3_mv = 3300.0f;
    if (out != NULL) {
        *out = rd;
    }
    return rd.state == HS_NTC_VALID;
}
#endif


float read_dc_bus_current(void) {
    return mock_sm_state.dc_bus_current;
}

/* Native-21 over-current sources (state_machine.c check_safety_interlocks). */
bool power_bus_fault_tripped(void) {
    return mock_sm_state.power_bus_fault;
}

/* The modelled PERMIT read-back (see the struct). */
bool mock_sm_get_permit(void) {
    return mock_sm_state.power_level > 0 && !mock_sm_state.bias_refused && !mock_sm_state.power_bus_fault;
}

void power_bias_step(bool *stuck, bool *lost) {
    mock_sm_state.bias_step_calls++;
    *stuck = mock_sm_state.bias_stuck;
    *lost = mock_sm_get_permit() && !mock_sm_state.bias_good;
}

/* Interlock latch at start-up (main/power_arm.h). Ready unless a test says otherwise. */
static power_arm_t mock_arm;
static bool mock_arm_grants;
static unsigned mock_arm_requests;
void mock_sm_set_arm(int state, bool grants) { mock_arm = (power_arm_t)state; mock_arm_grants = grants; }
unsigned mock_sm_get_arm_requests(void) { return mock_arm_requests; }
power_arm_t power_arm_state(void) { return mock_arm; }
static const char *mock_arm_reason;
void mock_sm_set_arm_reason(const char *r) { mock_arm_reason = r; }
const char *power_arm_reason(void) { return mock_arm_reason; }
static const char *mock_cause;
void mock_sm_set_fault_cause(const char *w) { mock_cause = w; }
static const char *mock_24v;
void mock_sm_set_24v_word(const char *w) { mock_24v = w; }
const char *power_24v_word(void) { return mock_24v; }
const char *power_fault_cause(int fault_code) { (void)fault_code; return mock_cause; }
static bool mock_stage_tripped;
void mock_sm_set_stage_tripped(bool t) { mock_stage_tripped = t; if (!t) mock_cause = NULL; /* mock_sm_reset */ }
bool power_stage_tripped(void) { return mock_stage_tripped; }
/* The board's stage, armed or at rest. A write to flash with it armed can lock it: counted. */
static bool mock_armed, mock_rest, mock_powered_rest;
static unsigned mock_armed_writes;
void mock_sm_set_armed(bool a) { mock_armed = a; mock_rest = mock_powered_rest = false; mock_armed_writes = 0; }
bool power_stage_armed(void) { return mock_armed && !mock_rest; }
bool power_stage_rest(bool on)
{
    if (on && mock_sm_get_power_level() > 0) { mock_powered_rest = true; return false; }
    mock_rest = on;
    return true;
}
void mock_flash_write(void) { mock_armed_writes += power_stage_armed(); }
unsigned mock_sm_armed_writes(void) { return mock_armed_writes; }
bool mock_sm_rest_with_power(void) { return mock_powered_rest; }
static bool mock_still_on;
void mock_sm_set_still_on(bool s) { mock_still_on = s; }
static bool mock_stuck;
void mock_sm_set_stuck(bool s) { mock_stuck = s; }
bool power_stage_stuck(void) { return mock_stuck; }
bool power_stage_still_on(void) { return mock_still_on; }
static bool mock_alarm;
void mock_sm_set_alarm(bool a) { mock_alarm = a; }
bool power_stage_alarm(void) { return mock_alarm || mock_still_on; }
bool power_arm_request(void) {
    mock_arm_requests++;
    if (mock_arm_grants) mock_arm = POWER_ARM_WAITING;
    return mock_arm_grants;
}

bool power_pan_refused(void) {
    return mock_sm_state.pan_refused;
}
static const char *mock_refusal_word;
void mock_sm_set_refusal_word(const char *w) { mock_refusal_word = w; }
const char *power_refusal_word(void) { return mock_sm_state.pan_refused ? mock_refusal_word : NULL; }

bool power_bias_start_refused(void) {
    return mock_sm_state.bias_refused;
}

bool power_tank_overcurrent_tripped(void) {
    return mock_sm_state.power_tank_trip;
}

bool read_rim_temperature(float *temp_c) {
    *temp_c = mock_sm_state.rim_temperature;
    return mock_sm_state.rim_valid;
}

bool read_rim_temperature_status(float *temp_c, bool *cold_or_open) {
    if (cold_or_open) *cold_or_open = mock_sm_state.rim_cold_or_open;
    return read_rim_temperature(temp_c);
}

void thermal_set_sensor_faults(bool rim_fault, bool coil_fault) {
    mock_sm_state.rim_sensor_fault = rim_fault;
    mock_sm_state.coil_sensor_fault = coil_fault;
}

void mock_sm_set_ntc_range_flags(bool sink, bool coil) {
    mock_sm_state.sink_cold_or_open = sink;
    mock_sm_state.coil_cold_or_open = coil;
}

float read_coil_temperature_status(bool *low) {
    if (low) *low = mock_sm_state.coil_cold_or_open;
    return mock_sm_state.coil_temperature;
}

float read_heatsink_temperature_status(bool *low) {
    if (low) *low = mock_sm_state.sink_cold_or_open;
    return mock_sm_state.heatsink_temperature;
}

float read_coil_temperature(void) {
    return mock_sm_state.coil_temperature;
}

static const char *mock_board_stop, *mock_board_notice;
void mock_sm_set_board(const char *stop, const char *notice) { mock_board_stop = stop; mock_board_notice = notice; }
const char *board_stop(void) { return mock_board_stop; }
const char *board_notice(void) { return mock_board_notice; }

uint8_t thermal_power_cap_pct(void) {
    return mock_sm_state.thermal_cap_pct;
}

const char *thermal_blower_refusal(void) { return mock_sm_state.fan_running ? "NO BLOWER PWR" : "A FAN HAS STOPPED"; }

bool thermal_blower_start_permitted(void) {
    return mock_sm_state.blower_start_permitted;
}

float read_rtd_resistance(void) {
    return mock_sm_state.rtd_resistance;
}

/* Pan detection */
pan_status_t detect_pan_presence(void) {
    return mock_sm_state.pan_status;
}

float get_pan_impedance(void) {
    return mock_sm_state.pan_impedance;
}

/* PLL */
void pll_enable(void) {
    mock_sm_state.pll_enabled = true;
}

void pll_disable(void) {
    mock_sm_state.pll_enabled = false;
}

void pll_update(void) {
    /* No-op */
}

/* Watchdog */
void watchdog_set_timeout(uint32_t timeout_ms) {
    (void)timeout_ms;
}

void watchdog_feed(void) {
    mock_sm_state.watchdog_feed_calls++;
}

void watchdog_hardware_feed(void) {
    mock_sm_state.watchdog_hw_feed_calls++;
}

void trigger_hardware_shutdown(void) {
    mock_sm_state.trigger_shutdown_calls++;
}

/* Self-test stubs */
bool test_adc_calibration(void) { return mock_sm_state.test_adc_pass; }
bool test_pwm_generation(void) { return mock_sm_state.test_pwm_pass; }
bool test_fan_operation(void) { return mock_sm_state.test_fan_pass; }
bool test_hardware_comparators(void) { return mock_sm_state.test_comparators_pass; }
bool test_rtd_sensor(void) { return mock_sm_state.test_rtd_pass; }
bool test_display_communication(void) { return mock_sm_state.test_display_pass; }
bool test_eeprom_read(void) { return mock_sm_state.test_eeprom_pass; }

/* EEPROM */
void eeprom_log_fault(fault_code_t code, uint32_t timestamp) {
    mock_flash_write();
    mock_sm_state.eeprom_log_fault_calls++;
    mock_sm_state.last_logged_fault = code;
    (void)timestamp;
}

/* ============================================================================
 * Global State Stubs (required by state_machine.c and state_handlers.c)
 * ============================================================================ */

config_t g_config = {
    .temperatures = TEMP_LIMITS_DEFAULT,
    .timeouts = TIMEOUTS_DEFAULT,
    .thresholds = THRESHOLDS_DEFAULT,
    .runaway = RUNAWAY_DEFAULT,
};

unsigned mock_sm_flash_writes;
/* Food probe (ui_esp32.c on the target). */
static bool s_food_ok;
static float s_food_c;
void mock_sm_set_food_probe(bool ok, float t_c) { s_food_ok = ok; s_food_c = t_c; }
/* The cook's memories, as main/cook_memory_nvs.c keeps them; they outlive a reset here too. */
static uint32_t s_memory[COOK_MEMORY_SLOTS + 1];
static bool memory_load(unsigned slot, uint32_t *w) { *w = s_memory[slot]; return *w != 0u; }
bool mock_sm_fail_save; /* the flash refuses it */
static bool memory_save(unsigned slot, uint32_t w) { mock_flash_write(); if (mock_sm_fail_save) return false; s_memory[slot] = w; return true; }
static uint32_t prefs_load(void) { return s_prefs; }
static void prefs_save(uint32_t w) { mock_flash_write(); s_prefs = w; mock_sm_flash_writes++; }
static uint64_t cut_load(void) { return s_cut_word; }
static void cut_save(uint64_t w) { mock_flash_write(); s_cut_word = w; mock_sm_flash_writes++; }
const cook_memory_t *cook_memory_store(void)
{
    static const cook_memory_t m = {memory_load, memory_save, cut_load, cut_save, prefs_load, prefs_save};
    return &m;
}
static const char *s_food_fault;
void mock_sm_set_food_fault(const char *w) { s_food_fault = w; }
const char *food_probe_fault(void) { return s_food_fault; }
/* The board's own hold on the wall current (pan_io.c on the target). */
static bool s_wall_fitted;
float mock_sm_wall_a = NAN;
void mock_sm_set_wall_fitted(bool on) { s_wall_fitted = on; }
bool wall_limit_fitted(void) { return s_wall_fitted; }
void wall_limit_set(float a) { mock_sm_wall_a = a; }
bool read_food_probe(float *t_c) { *t_c = s_food_c; return s_food_ok; }
