/**
 * @file state_handlers.c
 * @brief Per-state entry and update handler implementations
 *
 * Contains all 16 state handler functions (entry + update for each of the
 * 8 system states). Extracted from state_machine.c to keep the orchestration
 * shell under the 1000-line cap.
 */

#include "state_handlers.h"
#include "config.h"
#include "../components/control/thermal_mgmt.h"
#include <string.h>
#include <stdio.h>
#include <stddef.h>
#include <math.h>

/* ESP-IDF includes */
#ifdef ESP_PLATFORM
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "sdkconfig.h"
#if CONFIG_TEMPER_POWER_MODE_BENCH
#include "diag_console.h"
#endif
#endif

/* External function stubs - implement in peripherals module */
extern uint32_t get_time_ms(void);
extern void peripherals_init(void);
extern void peripherals_enter_low_power(void);
extern void peripherals_exit_low_power(void);
void state_handlers_notice(const char *msg);
extern void led_set_pattern(led_pattern_t pattern);
extern void display_show_message(const char *msg);
extern void display_update_temperature(float temp);
extern void display_update_countdown(uint16_t seconds);
extern void display_show_fault(fault_code_t code);
extern void display_show_fault_name(const char *name);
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
#ifdef TEMPER_PAN_CONTROL_C1
/* C1 builds: the sensor-r3 loop (main/pan_control.c) controls PREHEAT / HEATING, and every pan
 * temperature is its latest conversion. */
#include "pan_control.h"
#include "../components/control/bench_cooker.h"
#include "../components/control/cook_ask.h"
#if CONFIG_TEMPER_BENCH_PREHEAT_BY_PROGRESS
#include "../components/control/preheat_progress.h"
#define COOK_BY_PROGRESS 1
#endif
#define read_pan_temperature() pan_control_reading_c()
#endif
extern float read_heatsink_temperature(void);
extern float read_rtd_resistance(void);
extern bool is_fan_running(void);
extern void delay_ms(uint32_t ms);
extern void eeprom_log_fault(fault_code_t code, uint32_t timestamp);
/* R36 rim NTC (GPIO9, ADC1_CH8): false while no valid reading (open, short, stale, or below the
 * ADC's range). cold_or_open: the node is above the ADC's range (cold, < ~70 C) or open. */
extern bool read_rim_temperature_status(float *temp_c, bool *cold_or_open);
extern float read_coil_temperature_status(bool *cold_or_open);
/* L3 sensor-plausibility faults to the thermal glue: coil -> tank clamp <= 17.5 A, blower full. */
extern void thermal_set_sensor_faults(bool rim_fault, bool coil_fault);
/* L3 thermal power cap (DECISIONS C28, C32), 0..100: min(coil derate 150-160 C, blower stall
 * derate). Computed by the blower controller tick (thermal_io.c, blower_ctrl_step()). */
extern uint8_t thermal_power_cap_pct(void);
/* Stage 16 start interlock (DECISIONS C33, thermal_io.c): false while the blower supply PS3 is
 * reported absent (BLW_PG low, debounced and plausible). Unknown BLW_PG does not block. */
extern bool thermal_blower_start_permitted(void);
/* Why it is false, for the panel. */
extern const char *thermal_blower_refusal(void);
extern const char *board_notice(void); /* thermal_io.c, board_watch.h: to be shown while cooking, or NULL */
#define MSG_NO_BLOWER_SUPPLY thermal_blower_refusal()
/* Power board BIAS_GOOD read-back on J4.1 (OPEN-ITEMS B13 H2, option P: BIAS_GOOD = bias_ok AND
 * PERMIT). Check 2 is the binding's start sequence (n21_binding.c): it raises RUN_EN with the pads
 * forced low and requires BIAS_GOOD high BIAS_GOOD_PERMIT_RISE_MS later. power_bias_start_refused():
 * it was not, RUN_EN is low again and the request is held refused until power_set_level(0). Not a
 * fault. False with no J4.1 input or no binding. Checks 1 and 3 run every tick in
 * state_machine_update() (check_bias_good). */
extern bool power_bias_start_refused(void);
#define MSG_NO_POWER_BIAS "NO POWER BIAS"
/* The native-21 binding holds the request refused: no pan, or lifted (n21_binding.h). */
extern bool power_pan_refused(void);
#define MSG_PAN_REMOVED "PAN REMOVED"
extern const char *power_refusal_word(void); /* when it is not about the pan: what it is; else NULL */
static const char *refused_word(const char *pan) { const char *w = power_refusal_word(); return w ? w : pan; }


/* Pan temperature cap and glass protection (250 C, R32 / R36): every tank power request in
 * PREHEAT and HEATING passes through here. The pan RTD and the rim NTC each derate from 240 C to
 * 0 at 250 C (thermal_mgmt.h); the coil derate and the blower stall derate can only lower the
 * result further. */
static thermal_plaus_t s_plaus;

void state_handlers_thermal_plaus_reset(void)
{
    thermal_plaus_init(&s_plaus);
    thermal_set_sensor_faults(false, false);
}

bool state_handlers_rim_sensor_fault(void) { return s_plaus.rim_fault; }
bool state_handlers_coil_sensor_fault(void) { return s_plaus.coil_fault; }

static uint8_t thermal_limit(float pan_temp_c, bool *rim_cold_or_open)
{
    float rim_c = NAN;
    bool rim_ok = read_rim_temperature_status(&rim_c, rim_cold_or_open);
    /* A latched rim-sensor fault drops the rim: the pan RTD alone caps at 250 C. */
    pan_cap_t cap = pan_cap_evaluate(pan_temp_c, isfinite(pan_temp_c), rim_c, rim_ok && !s_plaus.rim_fault);
    uint8_t limit = cap.cap_pct;
    uint8_t thermal = thermal_power_cap_pct();
    return thermal < limit ? thermal : limit;
}

uint8_t state_handlers_thermal_limit_pct(float pan_temp_c)
{
    bool ignored;
    return thermal_limit(pan_temp_c, &ignored);
}

uint8_t state_handlers_apply_thermal_caps(uint8_t requested, float pan_temp_c)
{
    bool rim_cold_or_open = false;
    uint8_t limit = thermal_limit(pan_temp_c, &rim_cold_or_open);
    uint8_t out = requested < limit ? requested : limit;

    /* Plausibility of the rim and coil NTCs (cold and open read alike at the ADC's top). */
    bool rim_was = s_plaus.rim_fault, coil_was = s_plaus.coil_fault;
    bool coil_cold_or_open = false;
    float coil_c = read_coil_temperature_status(&coil_cold_or_open);
    thermal_plaus_update(&s_plaus, get_time_ms(), rim_cold_or_open, pan_temp_c, isfinite(pan_temp_c),
                         coil_c, coil_cold_or_open, out);
    if (s_plaus.rim_fault != rim_was || s_plaus.coil_fault != coil_was) {
        thermal_set_sensor_faults(s_plaus.rim_fault, s_plaus.coil_fault);
        state_handlers_notice(s_plaus.coil_fault && !coil_was ? "COIL SENSOR FAULT" : "RIM SENSOR FAULT");
    }
    return out;
}

/* Pan detection stubs */
/* PAN_UNKNOWN: not measurable now (native-21 with the bridge off). Never a reason to start or to stop:
 * on native-21 a lifted pan is reported by power_pan_refused(). */
typedef enum { PAN_ABSENT, PAN_PRESENT, PAN_UNKNOWN } pan_status_t;
extern pan_status_t detect_pan_presence(void);
extern float get_pan_impedance(void);

/* PID stubs */
extern void pid_set_tuning(float kp, float ki, float kd);
extern void pid_reset_integral(void);
extern float pid_update(float setpoint, float measurement);

/* Native-21 owns frequency and phase supervision in the binding. Its
 * MCPWM and capture channels must never be shared with the legacy PLL. */
#if !CONFIG_TEMPER_POWER_HW_BINDING
extern void pll_enable(void);
extern void pll_disable(void);
extern void pll_update(void);
#endif

/* Safety stubs */
extern void watchdog_set_timeout(uint32_t timeout_ms);
extern void watchdog_feed(void);
extern void watchdog_hardware_feed(void);
extern void trigger_hardware_shutdown(void);

/* Self-test stubs */
extern bool test_adc_calibration(void);
extern bool test_pwm_generation(void);
extern bool test_fan_operation(void);
extern bool test_hardware_comparators(void);
extern bool test_rtd_sensor(void);
extern bool test_display_communication(void);
extern bool test_eeprom_read(void);

/* B13 H2 check 2 (EVENT_BIAS_GOOD_LOW_AT_START), in every state that requests power: a refused
 * start withdraws the request and leaves through `next` with "NO POWER BIAS". */
static bool bias_start_refused_exit(system_state_t next) {
    if (!power_bias_start_refused()) return false;
    power_set_level(0);
    show_message_then_transition(MSG_NO_POWER_BIAS, next);
    watchdog_feed();
    return true;
}

/* EVENT_PAN_REFUSED (native-21 no-pan stop): the binding holds the request refused. Withdraw it and
 * leave; the user starts again (UL 858 47.8 manual reset), so a returning pan never resumes heating.
 * Checked before the loop runs: a refused stage draws nothing, which is not a dead current sense. */
static bool pan_refused_exit(void) {
    if (!power_pan_refused()) return false;
    const char *why = refused_word(MSG_PAN_REMOVED); /* before the request is withdrawn: that clears it */
#ifdef TEMPER_PAN_CONTROL_C1
    pan_control_stop();
#else
    power_set_level(0);
#endif
    show_message_then_transition(why, STATE_COOLDOWN);
    watchdog_feed();
    return true;
}

#if CONFIG_TEMPER_BENCH_SPRUNG_MAX_C
/* The supervisor stopped on a rise soon after lost contact: a pan put back over a lowered setting, or a stage that stays on. The readings cannot
 * tell for certain, so the stop is the same, and the words are true of both and right for both. */
static bool s_rose_after_loss;
static const char *look_rose(uint32_t ms) { /* 2 s each */
    static const char *const LOOK[] = {"TAKE THE PAN OFF", "OFF 10 S, THEN ON", "AGAIN? DO NOT USE IT"};
    return LOOK[ms / 2000u % 3u];
}
#endif

#ifdef TEMPER_PAN_CONTROL_C1
/* PREHEAT / HEATING: leave the handler unless the loop is holding or ran. */
static bool pan_control_exit(pan_control_status_t pc) {
    switch (pc) {
    case PAN_CONTROL_RUNAWAY: /* supervisor 2a / 2b: the power stage is not obeying */
        watchdog_feed();
#if CONFIG_TEMPER_BENCH_SPRUNG_MAX_C
        s_rose_after_loss = pan_control_rose_after_loss();
#endif
        enter_hardware_latched_fault(FAULT_THERMAL_RUNAWAY);
        return true;
    case PAN_CONTROL_SENSOR_FAULT: /* already reported */
        watchdog_feed();
        return true;
    default:
        return false;
    }
}
#endif

/* ============================================================================
 * STATE_INIT Implementation
 * ============================================================================ */

/* The interlock latch powers up tripped and needs an operator. Each request takes a new press: the button must be seen
 * released first, so one held through power-up or from the fault screen does nothing. BACK arms and never heats. On the
 * bench cooker START arms too, and heats once the self-test has passed, within START_AFTER_ARM_MS; STOP cancels it. */
#define ARM_PROMPT (COOK_START_ARMS ? "PRESS START" : "PRESS BACK TO ARM")
#define POWER_ARM_TIMEOUT_MS 5000u
#define POWER_ARM_RESULT_MS 1000u
static bool s_arm_released;
static bool s_arm_waiting;
#if CONFIG_TEMPER_BENCH_COOKER
static const char *s_arm_why;
#endif
static bool s_arm_granted; /* a reset was sent; its result is due within POWER_ARM_RESULT_MS */
static uint32_t s_arm_granted_ms;
static uint32_t s_arm_wait_since_ms;
extern uint32_t panel_touches(void); /* ui_esp32.c */
extern void display_set_fahrenheit(bool on);
extern float read_glass_rim(void); /* thermal_io.c: the rim bead by U15, NaN: none */
static glass_t s_glass; /* words only, in every state that does not heat */
static bool half_turn(void) { return get_time_ms() / 2000u % 2u != 0u; }
static const char *with_hot_glass(const char *words) { return s_glass.hot && half_turn() ? "HOT GLASS" : words; }
static bool cook_locked(void) { return (sm_get_context()->menu.prefs & COOK_PREF_LOCKED) != 0u; }
static char s_cut[24], s_cut_left[24]; /* the cook a fault cut off and its timer, in words, until something is touched in READY; else empty */
static uint32_t s_cut_touches;
static bool s_start_asked; /* the arming press was START: heat once the self-test has passed */
static uint32_t s_start_asked_ms;
#define START_AFTER_ARM_MS 5000u
static power_arm_t s_arm_shown;
static const char *s_arm_words; /* a control held or wet, or no knob: why START does nothing */
extern const char *panel_words(void); /* ui_esp32.c: those words, or NULL */
extern void panel_hold_start(void); /* START counts after a click of the knob only */
extern uint64_t cook_live(void); /* cook_memory_nvs.c: the cook that runs, in memory that outlives a reset of the processor; 0: none */
extern void cook_live_set(uint64_t word);

/* true: carry on to POST (armed, not used on this build, or it cannot arm: POST then fails and the
 * fault shows). */
/* What was cut off, that nothing heats, hot glass, and the prompt if there is one: 2 s each in turn. */
static const char *cut_words(const char *prompt) {
    const char *say[5] = {s_cut, "NOT HEATING"};
    unsigned n = 2u;
    if (s_cut_left[0] != '\0') say[n++] = s_cut_left;
    if (s_glass.hot) say[n++] = "HOT GLASS";
    if (prompt != NULL) say[n++] = prompt;
    return say[get_time_ms() / 2000u % n];
}
/* The first line while the latch waits for its press. */
static const char *arm_prompt(const char *words) {
    return s_cut[0] != '\0' ? cut_words(words ? words : ARM_PROMPT) : with_hot_glass(ARM_PROMPT);
}
static bool power_arm_ready(void) {
    power_arm_t a = power_arm_state();
    if (a == POWER_ARM_READY || a == POWER_ARM_BLOCKED) return true;
    if (a != s_arm_shown) {
        s_arm_shown = a;
        s_arm_words = a == POWER_ARM_NEEDS_RESET ? arm_prompt(NULL) : NULL;
        display_show_message(s_arm_words ? s_arm_words : "SELF TEST");
    }
    uint32_t now = get_time_ms();
    const char *words = panel_words();
    if (a == POWER_ARM_NEEDS_RESET && (words == NULL || s_cut[0] != '\0')) words = arm_prompt(words);
    if (words != s_arm_words) {
        display_show_message(words ? words : "SELF TEST");
#if CONFIG_TEMPER_BENCH_COOKER
        if (words == NULL) s_arm_why = NULL; /* what is missing is said again below: the words that went had covered it */
#endif
    }
    s_arm_words = words;
    bool stop = COOK_START_ARMS && button_is_pressed(BUTTON_STOP); /* also true while the knob is off */
    if (stop) {
        s_start_asked = false;
    }
    bool start = COOK_START_ARMS && button_is_pressed(BUTTON_START); /* false without a seated knob (knob_gate) */
    bool press = button_is_pressed(BUTTON_BACK) || start;
    bool fresh = press && s_arm_released;
    s_arm_released = !press;
    if (a == POWER_ARM_NEEDS_RESET) {
        s_arm_waiting = false;
        if (fresh && !s_arm_granted && power_arm_request()) {
            s_arm_granted = true;
            s_arm_granted_ms = now;
            s_start_asked = start && !stop && s_cut[0] == '\0'; /* BACK arms only; so does START after a cut-off cook, until READY has shown what is set */
            s_start_asked_ms = now;
        }
        /* The reset did not hold: something the read-backs do not show keeps the latch tripped. */
        return s_arm_granted && (uint32_t)(now - s_arm_granted_ms) > POWER_ARM_RESULT_MS;
    }
    if (!s_arm_waiting) {
        s_arm_waiting = true;
#if CONFIG_TEMPER_BENCH_COOKER
        s_arm_why = NULL;
#endif
        s_arm_wait_since_ms = now;
    }
    if ((uint32_t)(now - s_arm_wait_since_ms) <= POWER_ARM_TIMEOUT_MS) return false;
#if CONFIG_TEMPER_BENCH_COOKER
    /* Say what is missing and keep waiting: mains may be off, or still being turned up. A latched fault still goes on to
     * POST above. No power is possible until the latch is reset. */
    const char *why = with_hot_glass(power_arm_reason());
    if (why != NULL && why != s_arm_why) display_show_message(why);
    s_arm_why = why;
    return false;
#else
    return true;
#endif
}

static void cut_recall(void);
void state_init_entry(void) {
    s_arm_released = false;
    s_start_asked = false;
    if (COOK_START_ARMS) button_set_enabled(BUTTON_START, true);
    s_arm_waiting = false;
    s_arm_words = NULL;
    s_arm_granted = false;
    s_arm_shown = POWER_ARM_READY;
    /* Initialize all peripherals */
    peripherals_init();

    cut_recall(); /* it may write: a fault's rest ends after it */
    (void)power_stage_rest(false);

    /* Initialize thermal mass estimation */
    thermal_mass_init(&sm_get_context()->thermal_mass, NULL);
    sm_get_context()->thermal_mass_estimation_done = false;

    /* Visual feedback */
    led_set_pattern(LED_BLINK_FAST);
    display_show_message("SELF TEST");

    /* Set watchdog - longer timeout for POST */
    watchdog_set_timeout(WDT_TIMEOUT_EXTENDED_MS);
}

void state_init_update(void) {
#if CONFIG_TEMPER_POWER_MODE_BENCH
    /* BENCH is not bound to power_service. No pulses before explicit pad qualification. */
    if (!bench_pwm_qualified()) return;
#endif
    if (!power_arm_ready()) {
        watchdog_feed();
        return;
    }
    /* Run power-on self-test */
    bool post_passed = run_self_test();

    if (!post_passed) {
        sm_get_context()->fault_code = FAULT_SELF_TEST_FAILED;
        transition_to(STATE_FAULT);
        return;
    }

    transition_to(STATE_IDLE);
}

/* ============================================================================
 * Cooking settings: timer, what follows it, heating speed, probe control
 * ============================================================================ */
extern const cook_memory_t *cook_memory_store(void); /* cook_memory_nvs.c */
extern bool read_food_probe(float *t_c); /* ui_esp32.c (panel, U11): true only with a fresh, good reading */
extern const char *food_probe_fault(void); /* a wrong or broken probe, in words; NULL: none, or simply not plugged in */
static char s_screen[32]; /* the first line as cook_screen() last wrote it; empty after another message */

static uint32_t s_steps_timed_ms; /* the timers of the steps done since the probe went on or off */
/* The probe's 4 h are one sum for the whole cook: a step by the pan between two by the probe neither begins them anew nor adds its own time. */
static void cook_use_probe(bool on) {
    sm_context_t *c = sm_get_context();
    if (on != c->use_probe) {
        const uint32_t used = probe_loop_used_ms(&c->probe);
        probe_loop_init(&c->probe);
        c->probe.used_ms = used;
        s_steps_timed_ms = 0u;
    }
    c->use_probe = on;
}

/* The memories as a program needs them (cook_menu.h), read in READY only: nothing reads or writes flash while it cooks. */
static uint32_t s_slots[COOK_MEMORY_SLOTS];
static unsigned s_slots_read;
static void slots_read(unsigned most) {
    for (; most > 0u && s_slots_read < COOK_MEMORY_SLOTS; most--, s_slots_read++) {
        uint32_t w;
        s_slots[s_slots_read] = cook_memory_store()->load(s_slots_read + 1u, &w) ? w : 0u;
    }
}
/* A save by hand: the stage goes down for the write and arms again after it (power_arm.h). */
static bool memory_save_resting(unsigned slot, uint32_t w) {
    const bool ok = power_stage_rest(true) && cook_memory_store()->save(slot, w);
    (void)power_stage_rest(false);
    if (ok && slot >= 1u && slot <= COOK_MEMORY_SLOTS) s_slots[slot - 1u] = w;
    return ok;
}
static void prefs_save_resting(uint32_t w) {
    if (power_stage_rest(true)) cook_memory_store()->prefs_save(w);
    (void)power_stage_rest(false);
}
static const cook_memory_t *memory_by_hand(void) {
    static cook_memory_t m;
    m = *cook_memory_store();
    m.save = memory_save_resting;
    m.prefs_save = prefs_save_resting;
    return &m;
}
static cook_settings_t cook_settings(void);
/* After a start of the program and after a cleared fault everything is set as on any first start. A cook that a fault ended is only told about,
 * once: whoever wants it back dials it. So no single press brings an old high temperature back. Nothing is armed yet, so the write may take
 * its time. */
static void cut_recall(void) {
    sm_context_t *c = sm_get_context();
    c->target_temperature = COOK_FIRST_TARGET_C;
    state_machine_set_timer(false, 0u);
    c->timer_end = COOK_END_STOP;
    c->intensity_level = 10;
    cook_use_probe(false);
    display_update_temperature(c->target_temperature);
    const cook_memory_t *m = cook_memory_store();
    uint64_t w = m->cut_load();
    const bool kept = w != 0u;
    if (!kept) w = cook_live(); /* no fault, but the program began again in the middle of a cook. The first pass clears it */
    cook_settings_t s;
    uint32_t left;
    c->menu.prefs = m->prefs_load();
    display_set_fahrenheit((c->menu.prefs & COOK_PREF_F) != 0u);
    s_cut[0] = s_cut_left[0] = '\0';
    if (w == 0u) return;
    if (kept) m->cut_save(0u);
    if (!cook_cut_unpack(w, &s, &left)) return;
    panel_hold_start(); /* START may be wet since that cook, and nobody has seen it */
    cook_cut_text(&s, (c->menu.prefs & COOK_PREF_F) != 0u, s_cut, sizeof s_cut);
    cook_cut_left_text(left, s_cut_left, sizeof s_cut_left);
}
/* The cook of that state in one word; 0: none. */
static uint64_t cut_word(system_state_t was) {
    const sm_context_t *c = sm_get_context();
    if ((was != STATE_PREHEAT && was != STATE_HEATING && was != STATE_NO_PAN) || c->profile.active) return 0u;
    const cook_settings_t s = cook_settings();
    return cook_cut_pack(&s, c->cooking_timer_enabled ? c->cooking_time_ms : 0u);
}
/* At the fault itself, with its log entry: the power is off, and the bridge has tripped. */
static void cut_keep(void) {
    const uint64_t w = cut_word(sm_get_context()->previous_state);
    if (w != 0u) cook_memory_store()->cut_save(w);
}
/* The log entry with it. Nothing arms again before INIT, except for a failed self test, which is run again from the fault. */
static void fault_keep(void) {
    (void)power_stage_rest(true);
    eeprom_log_fault(sm_get_context()->fault_code, get_time_ms());
    cut_keep();
    if (sm_get_context()->fault_code == FAULT_SELF_TEST_FAILED) (void)power_stage_rest(false);
}

static chime_t s_chime;
static arrival_t s_arrival;
static alone_t s_alone;
static click_t s_click;
static bool s_person;     /* the knob, then BACK (cook_ask.h), in this pass */
static bool s_asking;     /* a question stands; */
static bool s_menu_first; /* somebody was in the menu when it came, and goes on there first, for 30 s at most */
static uint32_t s_asked_ms;
#define ASK_MENU_MS 30000u
static bool s_set_timer;  /* it asks for a longer timer, not for an answer */
static bool s_nearly;     /* the probe's time was nearly over in the last pass */
#if CONFIG_TEMPER_BENCH_SPRUNG_MAX_C
static ask_t s_ask;
#endif
static lock_t s_lock;
void state_handlers_notes_reset(void) {
    s_chime.on = false;
    arrival_init(&s_arrival);
    glass_init(&s_glass);
    s_lock = (lock_t){0};
}
void state_handlers_notes(void) {
    const system_state_t st = sm_get_context()->current_state;
    cook_live_set(cut_word(st));
    (void)glass_step(&s_glass, get_time_ms(), st == STATE_PREHEAT || st == STATE_HEATING, read_pan_temperature(), read_glass_rim());
    if (st == STATE_FAULT || st == STATE_RUNAWAY_FAULT) s_chime.on = false;
    if (chime_step(&s_chime, get_time_ms(), panel_touches())) buzzer_beep(BEEP_PAN_REMOVED_MS);
}
/* What the loop is after: the food with the probe, else the pan. On the second line, and one beep when it is there. */
static void cook_reading(float pan_c) {
    const sm_context_t *c = sm_get_context();
    float at = pan_c;
    if (c->use_probe) (void)read_food_probe(&at); /* NaN when it fails */
    display_update_temperature(at);
    if (!c->profile.active && !c->keep_warm &&
        arrival_step(&s_arrival, c->target_temperature, c->use_probe ? PROBE_REACHED_C : ARRIVAL_NEAR_C, at)) buzzer_beep(BEEP_ARRIVED_MS);
}

static cook_settings_t cook_settings(void) {
    const sm_context_t *c = sm_get_context();
    return (cook_settings_t){.target_c = c->keep_warm ? c->warm_c : c->target_temperature,
                             .timer_min = c->timer_set_ms / 60000u, .end = c->timer_end, .speed = c->intensity_level,
                             .by_probe = c->use_probe};
}

/* Knob steps counted while nothing read them (cooling down, a message) are dropped, not applied later. */
static void cook_flush_knob(void) {
    for (int i = 0; i < 200 && (button_is_pressed(BUTTON_TEMP_UP) || button_is_pressed(BUTTON_TEMP_DOWN)); i++) {}
}

/* A message that cook_screen() must not cover at once. */
#define NOTICE_MS 5000u
static bool s_notice;
static uint32_t s_notice_ms;
void state_handlers_notice(const char *msg) {
    display_show_message(msg);
    s_notice = true;
    s_notice_ms = get_time_ms();
}

/* Less than the question's 10 minutes left by the probe. No answer adds to that time, only a longer timer does: so it asks for the timer, and BACK is
 * the menu's. */
static bool probe_time_nearly_over(void) {
    const sm_context_t *c = sm_get_context();
    return c->use_probe && probe_loop_used_ms(&c->probe) >= PROBE_COOK_MAX_MS - COOK_ALONE_ASK_MS;
}
/* The panel asks for the knob, then BACK. */
static bool wants_answer(void) {
    const system_state_t st = sm_get_context()->current_state;
    return s_asking && !s_set_timer && !s_menu_first && (st == STATE_HEATING || st == STATE_PREHEAT);
}
/* Every pass, before the menu gets them. True: this click of the knob is half the answer and sets nothing. */
static bool look_for_a_person(bool turned) {
    const click_event_t e = click_step(&s_click, get_time_ms(), button_is_pressed(BUTTON_BACK), turned, wants_answer());
    s_person = e == CLICK_PERSON;
    return e == CLICK_TAKEN;
}
/* A stored profile has no menu: the knob sets nothing there. */
static void look_in_a_profile(void) {
    const bool up = button_is_pressed(BUTTON_TEMP_UP), down = button_is_pressed(BUTTON_TEMP_DOWN);
    (void)look_for_a_person(up || down);
}
/* NOW PRESS BACK stands before the menu; where the knob went on and set something, in turn with it. */
static bool now_back(void) { return wants_answer() && s_click.first && !(cook_menu_showing(&sm_get_context()->menu) && get_time_ms() / 1000u % 2u != 0u); }

/* BACK for the menu. While the panel asks for it, it is the answer and changes nothing. */
static bool cook_back(void) {
    if (wants_answer()) return false;
    return button_is_pressed(BUTTON_BACK);
}

/* BACK and the knob. True when a setting changed. */
static bool cook_controls(void) {
    sm_context_t *c = sm_get_context();
    const cook_settings_t was = cook_settings();
    const uint32_t prefs = c->menu.prefs;
    cook_settings_t s = was;
    cook_menu_memory(&c->menu, c->current_state == STATE_IDLE ? memory_by_hand() : NULL); /* a save writes flash */
    cook_menu_steps(&c->menu, s_slots);
#ifdef TEMPER_PAN_CONTROL_C1
    c->menu.wall = wall_limit_fitted() || (c->menu.prefs & COOK_PREF_WALL) != 0u;
#endif
    bool up = button_is_pressed(BUTTON_TEMP_UP), down = button_is_pressed(BUTTON_TEMP_DOWN);
    if (look_for_a_person(up || down)) up = down = false;
    if (!cook_menu_step(&c->menu, &s, MIN_TEMP, c->keep_warm ? COOK_KEEP_WARM_C : COOK_MAX_TARGET_C, get_time_ms(),
                        cook_back(), up, down)) {
        if (c->menu.prefs == prefs) return false;
        display_set_fahrenheit((c->menu.prefs & COOK_PREF_F) != 0u);
        display_update_temperature(c->target_temperature);
        return false;
    }
    if (c->keep_warm) c->warm_c = s.target_c; /* cooking again takes STOP and START */
    else c->target_temperature = s.target_c;
#if CONFIG_TEMPER_BENCH_SPRUNG_MAX_C
    if (s.target_c > was.target_c && !c->keep_warm) pan_control_turned_up();
#endif
    if (s.timer_min != was.timer_min) state_machine_set_timer(s.timer_min > 0u, s.timer_min * 60000u); /* starts over */
    c->timer_end = s.end;
    c->intensity_level = s.speed;
    cook_use_probe(s.by_probe);
    return true;
}

#if COOK_DRY_GUARD || CONFIG_TEMPER_BENCH_SPRUNG_MAX_C
/* The dry-pan guard cut the power and only a START ends that (pan_dry_guard.h), or the count of boiled-away water limits it (pan_boil_budget.h):
 * say so, once with a beep and then every minute. It asks for a look, not for a press: the water may really be gone. */
#if COOK_DRY_GUARD
static bool low_heat(void) { return pan_dry_guard_low(pan_control_dry_guard(), cook_settings().target_c); }
#else
static bool low_heat(void) { return pan_control_low_heat(); }
#endif
#define LOW_HEAT_EVERY_MS 60000u
static bool s_low_heat;
static uint32_t s_low_heat_ms;
static void say_low_heat(void) {
    if (s_notice && !s_low_heat && (uint32_t)(get_time_ms() - s_notice_ms) < NOTICE_MS) return; /* another message first */
    const system_state_t st = sm_get_context()->current_state;
    const bool now = (st == STATE_PREHEAT || st == STATE_HEATING) && low_heat();
    if (now && (!s_low_heat || (uint32_t)(get_time_ms() - s_low_heat_ms) >= LOW_HEAT_EVERY_MS)) {
        if (!s_low_heat) buzzer_beep(BEEP_PAN_REMOVED_MS);
        s_low_heat_ms = get_time_ms();
        state_handlers_notice("LOW HEAT: SEE WATER");
    }
    s_low_heat = now;
}
#endif

/* The food probe's reading went down and stayed down (probe_loop.h): the heat is held at what it was, and the person is asked. */
#define PROBE_ASK_EVERY_MS 60000u
static bool s_asked_probe;
static uint32_t s_asked_probe_ms;
static void ask_probe(void) {
    const sm_context_t *c = sm_get_context();
    const uint32_t now = get_time_ms();
    const bool doubt = c->use_probe && (c->current_state == STATE_PREHEAT || c->current_state == STATE_HEATING) && probe_loop_doubt(&c->probe, now);
    if (doubt && (!s_asked_probe || (uint32_t)(now - s_asked_probe_ms) >= PROBE_ASK_EVERY_MS)) {
        if (!s_asked_probe) buzzer_beep(BEEP_PAN_REMOVED_MS);
        s_asked_probe_ms = now;
        state_handlers_notice("IS THE PROBE IN?");
    }
    s_asked_probe = doubt;
}

/* The air over the board is warm: said at once and then every minute, after any other message. */
#define BOARD_EVERY_MS 60000u
static bool s_board_said;
static uint32_t s_board_ms;
static void say_board(void) {
    const char *w = board_notice();
    if (w == NULL) {
        s_board_said = false;
        return;
    }
    const uint32_t now = get_time_ms();
    if (s_notice && (uint32_t)(now - s_notice_ms) < NOTICE_MS) return;
    if (s_board_said && (uint32_t)(now - s_board_ms) < BOARD_EVERY_MS) return;
    s_board_said = true;
    s_board_ms = now;
    state_handlers_notice(w);
}

/* Without a timer the panel counts up from when the pan was hot. The first minute says HEATING, as before; so does a cook that
 * goes on after its timer. A cook by the probe shows no time. */
#define COOK_UP_FROM_MS 60000u
static bool s_was_hot; /* in this cook: a pan lifted and put back counts on */
static uint32_t s_heating_ms;

/* A program: the timer's ending names a memory, and the cook goes on with it (cook_menu.h). Only in HEATING. */
#define STEP_UP_NEAR_K  10.0f                /* the pan this near a hotter target has reached it, as PREHEAT has it */
#define STEP_UP_MOST_MS COOK_MAX_PREHEAT_MS  /* not even that near by then: the cook ends, as PREHEAT does. A probe that near may read low, and its timer starts */
#define STEP_ASK_MS     1500u                /* longer than a press counts (KNOB_PRESS_MS): START answers what was on the screen */
static bool s_step_wait;                     /* on the way to a step's target: its timer stands still */
static bool s_step_up;
static uint32_t s_step_ms;
static bool s_step_ask;                      /* the screen has asked for START */
static uint32_t s_step_ask_ms;
static bool s_step_due;                      /* the question stands, whatever covers it: from the end of the step's timer until START, another ending or a timer */
static uint32_t s_step_due_ms;
#define STEP_DUE_MOST_MS 600000u             /* nobody answered: keep warm, never hotter than now. The question stays */
#define STEP_TURN_MS     2000u               /* the question, and what else there is to say, in turn: the question first */
static bool s_preheat_too_long;              /* the limit for heating up latches the same fault as a stage that does not obey. The screen says which it was */

static float step_at(void) { /* what cook_reading() shows */
    float t = read_pan_temperature();
    if (sm_get_context()->use_probe) (void)read_food_probe(&t);
    return t;
}
static bool step_next(cook_settings_t *next) {
    const sm_context_t *c = sm_get_context();
    if (c->profile.active || (c->keep_warm && !s_step_due)) return false;
    const cook_settings_t s = cook_settings();
    return cook_step_next(s_slots, &s, MIN_TEMP, COOK_MAX_TARGET_C, next);
}

static void step_take(const cook_settings_t *next) {
    sm_context_t *c = sm_get_context();
    const cook_settings_t was = cook_settings();
    s_steps_timed_ms += c->timer_set_ms;
    c->keep_warm = false;
    c->target_temperature = next->target_c;
    c->timer_end = next->end;
    c->intensity_level = next->speed;
    cook_use_probe(next->by_probe);
    state_machine_set_timer(next->timer_min > 0u, next->timer_min * 60000u);
    s_step_wait = true;
    s_step_up = cook_step_asks(&was, next) && !(step_at() > next->target_c); /* a pan that has sunk under a target no higher is not waited for */
    s_step_ms = get_time_ms();
    s_step_ask = s_step_due = false;
    buzzer_beep(BEEP_STAGE_CHANGE_MS);
}

static void step_ask_due(void) {
    if (!s_step_due) s_step_due_ms = get_time_ms();
    s_step_due = true;
}

/* The question stands: another ending chosen now is due at once, for the timer is over. And nobody may be there. */
static void step_question(void) {
    sm_context_t *c = sm_get_context();
    if (c->cooking_timer_enabled) s_step_due = false; /* set by hand: it counts again */
    if (!s_step_due) return;
    if (c->timer_end < COOK_END_M1 && !cook_menu_showing(&c->menu)) { /* the knob passes others on its way: the one that stays */
        s_step_due = false;
        if (c->timer_end != COOK_END_STOP && (c->keep_warm || (c->timer_end == COOK_END_REPEAT && c->timer_set_ms == 0u))) return; /* goes on as it is */
        c->cooking_timer_enabled = true;
        c->cooking_time_ms = 0u; /* cook_timer_ended() does it */
        return;
    }
    if (c->keep_warm || (uint32_t)(get_time_ms() - s_step_due_ms) < STEP_DUE_MOST_MS) return;
    c->warm_c = fminf(c->target_temperature, COOK_KEEP_WARM_C);
    c->keep_warm = true;
    buzzer_beep(BEEP_PAN_REMOVED_MS);
}

/* Is the step's target reached; and the person's answer when it asks. After STOP was looked at. True when it ended the cook. */
static bool step_update(void) {
    const sm_context_t *c = sm_get_context();
    const uint32_t now = get_time_ms();
    if (s_step_wait) {
        const float at = step_at(), near_k = c->use_probe ? PROBE_REACHED_C : STEP_UP_NEAR_K;
        const bool late = (uint32_t)(now - s_step_ms) >= STEP_UP_MOST_MS;
        const bool hot = !s_step_up || at >= c->target_temperature - (late ? STEP_UP_NEAR_K : near_k);
        if (late && !hot) { /* food that this step was to make safe is not: the timer must not run as if it were */
            s_preheat_too_long = true;
            watchdog_feed();
            enter_hardware_latched_fault(FAULT_THERMAL_RUNAWAY);
            return true;
        }
        if (hot && at <= c->target_temperature + ARRIVAL_NEAR_C) {
            s_step_wait = false;
            s_heating_ms = now;
            if (!s_step_up) buzzer_beep(BEEP_ARRIVED_MS); /* cooled down: the arrival's own beep is only for the way up */
        }
    }
    step_question();
    cook_settings_t next;
    if (s_step_wait || c->cooking_timer_enabled || s_notice || cook_menu_showing(&c->menu) || !step_next(&next)) s_step_ask = false; /* step_words() sets it */
    if (!s_step_ask || (uint32_t)(now - s_step_ask_ms) < STEP_ASK_MS || !button_is_pressed(BUTTON_START)) return false;
    float probe_c;
    if (next.by_probe && !read_food_probe(&probe_c)) {
        const char *bad = food_probe_fault();
        state_handlers_notice(bad ? bad : "PLUG IN THE PROBE");
        return false;
    }
    step_take(&next);
    return false;
}

/* The first line of a program under way. False: no program. */
static bool step_words(char *out, size_t n) {
    const sm_context_t *c = sm_get_context();
    const bool f = (c->menu.prefs & COOK_PREF_F) != 0u;
    cook_settings_t next;
    if (s_step_wait) cook_going_text(s_step_up, c->target_temperature, f, out, n);
    else if (!step_next(&next)) return false;
    else if (c->cooking_timer_enabled) cook_then_text(c->cooking_time_ms, next.target_c, f, out, n);
    else {
        if (!s_step_ask) s_step_ask_ms = get_time_ms();
        s_step_ask = true;
        step_ask_due();
        const uint32_t since = get_time_ms() - s_step_ask_ms;
        const char *stuck = since >= STEP_TURN_MS ? panel_words() : NULL; /* START held or wet: it would do nothing */
        const unsigned turn = since / STEP_TURN_MS % (1u + c->keep_warm + (stuck != NULL));
        if (turn == 0u) cook_ask_text(next.target_c, f, out, n);
        else if (stuck != NULL && turn == 1u) (void)snprintf(out, n, "%s", stuck);
        else cook_low_text(c->warm_c, f, out, n);
    }
    return true;
}

/* Nothing in the program keeps the timer that runs now from ending the cook: it does not go round, nor wait. */
static bool step_ends(void) {
    unsigned gap;
    const cook_settings_t s = cook_settings();
    return !s_step_wait && (s.end < COOK_END_M1 || cook_chain(s_slots, &s, &gap) != COOK_CHAIN_ROUND);
}

/* The setting being changed, else base; without a base, how the cook is going. Written only when it changes. */
static void cook_screen(const char *base) {
    sm_context_t *c = sm_get_context();
    char t[sizeof s_screen];
#if COOK_DRY_GUARD || CONFIG_TEMPER_BENCH_SPRUNG_MAX_C
    say_low_heat();
#endif
    ask_probe();
    say_board();
    if (s_notice) {
        if ((uint32_t)(get_time_ms() - s_notice_ms) < NOTICE_MS && !cook_menu_showing(&c->menu)) return;
        s_notice = false;
        s_screen[0] = '\0';
    }
    if (cook_menu_showing(&c->menu) && !now_back()) {
        const cook_settings_t s = cook_settings();
        if (cook_menu_asks(&c->menu, &s) && (uint32_t)(get_time_ms() - c->menu.touched_ms) >= COOK_ASKS_AFTER_MS) cook_waits_text(&s, t, sizeof t);
        else cook_menu_text(&c->menu, &s, t, sizeof t);
    } else if (base == NULL && step_words(t, sizeof t)) { /* a program */
    } else if (base == NULL && c->cooking_timer_enabled) {
        cook_time_text(c->cooking_time_ms, t, sizeof t);
    } else if (base == NULL && !c->keep_warm && !c->use_probe && c->timer_set_ms == 0u && (uint32_t)(get_time_ms() - s_heating_ms) >= COOK_UP_FROM_MS) {
        cook_up_text(get_time_ms() - s_heating_ms, t, sizeof t);
    } else {
        snprintf(t, sizeof t, "%s", base != NULL ? base : c->keep_warm ? "KEEP WARM" : c->use_probe ? "FOOD, HEATING" : "HEATING");
    }
    if (strcmp(t, s_screen) == 0) return;
    memcpy(s_screen, t, sizeof t);
    display_show_message(t);
}

/* Every cook, however started, begins with a full timer. A profile has its own stage times. */
static void cook_begin(void) {
    sm_context_t *c = sm_get_context();
    c->cooking_timer_enabled = c->timer_set_ms > 0u && !c->profile.active;
    c->cooking_time_ms = c->timer_set_ms;
    c->keep_warm = false;
    probe_loop_init(&c->probe);
    arrival_init(&s_arrival);
    s_was_hot = false;
    s_step_wait = s_step_ask = s_step_due = false;
    s_steps_timed_ms = 0u;
#ifdef TEMPER_PAN_CONTROL_C1
    wall_limit_set((float)cook_wall_a(c->menu.prefs)); /* for the whole cook: it can be set in READY only */
    pan_control_set_wall_w(cook_wall_w(c->menu.prefs));
#endif
    alone_init(&s_alone, get_time_ms());
    s_person = s_asking = s_menu_first = s_set_timer = s_nearly = false;
#if CONFIG_TEMPER_BENCH_SPRUNG_MAX_C
    s_ask = (ask_t){0};
    s_rose_after_loss = false;
#endif
    s_cut[0] = '\0';
}

bool state_handlers_timer_counts(void) {
    const sm_context_t *c = sm_get_context();
    return c->current_state == STATE_HEATING && !s_step_wait && (!c->use_probe || c->probe.reached);
}

/* The pan loop's target. False when probe control ended the cook. */
static bool cook_pan_target(float pan_c, float *target) {
    sm_context_t *c = sm_get_context();
#if CONFIG_TEMPER_BENCH_SPRUNG_MAX_C
    /* The sensor was not shown to be the fast one in this cook: go on as with the flat one. */
    if (pan_control_proof()->state == PROOF_NOT_FAST && c->target_temperature > COOK_FLAT_TARGET_C) {
        c->target_temperature = COOK_FLAT_TARGET_C;
        static char most[24];
        cook_max_text(COOK_FLAT_TARGET_C, (c->menu.prefs & COOK_PREF_F) != 0u, most, sizeof most);
        state_handlers_notice(most);
        buzzer_beep(BEEP_PAN_REMOVED_MS);
    }
#endif
    const float want = cook_settings().target_c;
    *target = want;
    if (!c->use_probe) return true;
    float probe_c = NAN;
    const bool ok = read_food_probe(&probe_c);
    c->probe.timer_ms = s_steps_timed_ms + c->timer_set_ms; /* it may be set while cooking */
    const probe_loop_status_t st = probe_loop_step(&c->probe, want, ok, probe_c, pan_c, MIN_TEMP, COOK_MAX_TARGET_C,
                                                   get_time_ms(), target);
    if (st == PROBE_LOOP_OK) return true;
    power_set_level(0);
    buzzer_beep(BEEP_PAN_REMOVED_MS);
    watchdog_feed();
    const char *bad = food_probe_fault();
    show_message_then_transition(st == PROBE_LOOP_LOST       ? (bad ? bad : "PROBE UNPLUGGED")
                                 : st == PROBE_LOOP_TOO_HOT  ? "PROBE TOO HOT"
                                 : st == PROBE_LOOP_TIME_OUT ? "PROBE COOK: 4 H OVER"
                                                             : "IS THE PROBE IN?", STATE_COOLDOWN);
    return false;
}

/* No timer will end this cook: the question before its 4 h are over. True once they are.
 * A profile counts as one that ends by itself. The three stored ones do not: before anything starts one, take that out. */
static bool ask_before_the_end(void) {
    const sm_context_t *c = sm_get_context();
    const bool ends = ((c->cooking_timer_enabled && c->timer_end != COOK_END_REPEAT) || c->profile.active) && step_ends();
    const ask_event_t e = ends && c->current_state == STATE_PREHEAT ? ASK_NO : alone_step(&s_alone, get_time_ms(), s_person, ends);
    const bool nearly = probe_time_nearly_over();
    if (e == ASK_BEEP || (e == ASK_NO && nearly && !s_nearly)) buzzer_beep(BEEP_PAN_REMOVED_MS);
    s_set_timer = s_nearly = nearly;
    s_asking = nearly || e != ASK_NO;
    return e == ASK_END;
}
/* Whether the question waits for the menu. */
static void menu_first(void) {
    if (!s_asking) s_asked_ms = get_time_ms();
    s_menu_first = (s_menu_first || !s_asking) && cook_menu_showing(&sm_get_context()->menu) && (uint32_t)(get_time_ms() - s_asked_ms) < ASK_MENU_MS;
}
/* The question, in turn with what a program asks. NULL: no question, or not its turn. */
static const char *ask_words(void) {
    if (!s_asking) return NULL;
    if (now_back()) return "NOW PRESS BACK";
    if (s_step_due && get_time_ms() / 6000u % 2u != 0u) return NULL; /* 6 s: a program says up to three things, 2 s each */
    if (s_set_timer) return "SET TIMER: 4 H NEARLY";
    if (click_wet(&s_click) || (s_click.down && (uint32_t)(get_time_ms() - s_click.edge_ms) >= 5000u)) return "BACK IS WET: WIPE IT";
    return get_time_ms() / 2000u % 2u == 0u ? "TURN KNOB, THEN BACK" : "ANYBODY THERE?"; /* what to do, twice in those 6 s */
}

/* The 4 h are over: it only ends the heat. */
static bool cook_left_alone(void) {
    if (!ask_before_the_end()) return false;
    power_set_level(0);
    watchdog_feed();
    chime_start(&s_chime, get_time_ms(), panel_touches());
    show_message_then_transition("4 H WITHOUT TIMER", STATE_COOLDOWN);
    return true;
}

#if CONFIG_TEMPER_BENCH_SPRUNG_MAX_C
/* Very hot for long (cook_ask.h): beeps and asks; without an answer it ends the heat, and true. */
static bool cook_nobody_there(float target_c) {
    const ask_event_t e = ask_step(&s_ask, get_time_ms(), s_person, target_c);
    if (e != ASK_NO) {
        s_asking = true;
        s_set_timer = false; /* a timer is no answer to this one */
    }
    if (e == ASK_BEEP) buzzer_beep(BEEP_PAN_REMOVED_MS);
    if (e != ASK_END) return false;
    power_set_level(0);
    watchdog_feed();
    chime_start(&s_chime, get_time_ms(), panel_touches());
    show_message_then_transition("NOBODY ANSWERED", STATE_COOLDOWN);
    return true;
}
#endif

/* True when the end of the timer ended the cook. */
static bool cook_timer_ended(void) {
    sm_context_t *c = sm_get_context();
    if (!c->cooking_timer_enabled || c->cooking_time_ms > 0u) return false;
    cook_settings_t next;
    if (step_next(&next)) {
        const cook_settings_t was = cook_settings();
        if (!cook_step_asks(&was, &next)) {
            step_take(&next);
            return false;
        }
        c->cooking_timer_enabled = false; /* the present target goes on for ten minutes, then keep warm, for 4 h at most (cook_left_alone); step_update() asks */
        step_ask_due();
        chime_start(&s_chime, get_time_ms(), panel_touches());
        return false;
    }
    chime_start(&s_chime, get_time_ms(), panel_touches());
    if (c->timer_end == COOK_END_REPEAT && c->timer_set_ms > 0u) {
        c->cooking_time_ms = c->timer_set_ms;
        return false;
    }
    if (c->timer_end == COOK_END_KEEP_WARM || c->timer_end == COOK_END_CONTINUE) {
        c->cooking_timer_enabled = false;
        if (c->timer_end == COOK_END_KEEP_WARM && !c->keep_warm) {
            c->warm_c = fminf(c->target_temperature, COOK_KEEP_WARM_C);
            c->keep_warm = true;
        }
        return false;
    }
    power_set_level(0);
    watchdog_feed();
    show_message_then_transition("COMPLETE", STATE_COOLDOWN);
    return true;
}

/* ============================================================================
 * STATE_IDLE Implementation
 * ============================================================================ */

void state_idle_entry(void) {
    /* Disable power output */
    pwm_set_duty_cycle(0);
    power_set_level(0);

    /* Minimum fan speed */
    fan_set_speed(FAN_SPEED_MIN);

    /* Visual feedback */
    led_set_pattern(LED_STEADY_GREEN);
    display_show_message("READY");
    s_screen[0] = '\0';
    s_slots_read = 0u;
    s_cut_touches = panel_touches();
    display_update_temperature(sm_get_context()->target_temperature); /* not what COOLING last showed */
    sm_get_context()->keep_warm = false; /* the knob sets the next cook's temperature again */
    cook_flush_knob();

    /* Re-enable start button (disabled in cooldown) */
    button_set_enabled(BUTTON_START, true);

    /* Enable sleep mode for power savings */
    peripherals_enter_low_power();

    /* Set watchdog to longer timeout */
    watchdog_set_timeout(WDT_TIMEOUT_IDLE_MS);
}

void state_idle_update(void) {
#if CONFIG_TEMPER_POWER_MODE_BENCH
    return; /* Physical cooking controls cannot transition the diagnostic image. */
#endif
    if (s_start_asked && (button_is_pressed(BUTTON_STOP) ||
                          (uint32_t)(get_time_ms() - s_start_asked_ms) > START_AFTER_ARM_MS)) {
        s_start_asked = false;
    }
    /* Locked: START and the knob do nothing. BACK held for 3 s and let go, outside the memories, locks and unlocks. */
    const cook_menu_t *menu = &sm_get_context()->menu;
    const lock_event_t lock = lock_step(&s_lock, get_time_ms(), button_is_pressed(BUTTON_BACK) && !(cook_menu_showing(menu) && menu->field == COOK_FIELD_MEMORY));
    if (lock == LOCK_LET_GO) {
        sm_get_context()->menu.showing = false; /* that press had opened it */
        cook_screen(cook_locked() ? "LET GO TO UNLOCK" : "LET GO TO LOCK");
        watchdog_feed();
        return;
    }
    if (lock == LOCK_CHANGE) {
        sm_get_context()->menu.prefs ^= COOK_PREF_LOCKED;
        prefs_save_resting(sm_get_context()->menu.prefs);
        state_handlers_notice(cook_locked() ? "LOCKED" : "UNLOCKED");
    }
    if (cook_locked()) {
        (void)button_is_pressed(BUTTON_START); /* used up */
        s_start_asked = false;
        cook_flush_knob();
        const char *stuck = panel_words();
        cook_screen(with_hot_glass(stuck ? stuck : "LOCKED: HOLD BACK 3 S"));
        watchdog_feed();
        return;
    }
    slots_read(1u);
    /* Check for start button */
    if ((button_is_pressed(BUTTON_START) || s_start_asked) && sm_get_context()->target_temperature > 0) {
        s_start_asked = false;
        /* No cooling without PS3: refuse the start and say why (C33). */
        if (!thermal_blower_start_permitted()) {
            display_show_message(MSG_NO_BLOWER_SUPPLY);
            watchdog_feed();
            return;
        }
        float probe_c;
        if (sm_get_context()->use_probe && !read_food_probe(&probe_c)) {
            const char *bad = food_probe_fault();
            display_show_message(bad ? bad : "PLUG IN THE PROBE");
            watchdog_feed();
            return;
        }
        slots_read(COOK_MEMORY_SLOTS);
        const cook_settings_t first = cook_settings();
        unsigned gap = 0u;
        const cook_chain_t chain = cook_chain(s_slots, &first, &gap);
        if (chain == COOK_CHAIN_GAP || chain == COOK_CHAIN_LONG) {
            char why[24];
            snprintf(why, sizeof why, chain == COOK_CHAIN_GAP ? "M%u IS EMPTY" : "OVER 72 H IN ALL", gap);
            state_handlers_notice(why);
            watchdog_feed();
            return;
        }
        transition_to(STATE_PAN_DET);
        return;
    }

    /* Temperature, timer, speed and probe settings */
    if (cook_controls()) display_update_temperature(sm_get_context()->target_temperature);
    if (panel_touches() != s_cut_touches) s_cut[0] = '\0';
    const char *words = panel_words();
    cook_screen(s_cut[0] != '\0' ? cut_words(words) : words ? with_hot_glass(words) : s_glass.hot ? "READY - HOT GLASS" : "READY");

    /* Background monitoring */
    (void)read_heatsink_temperature();
    (void)is_fan_running();

    /* Feed watchdog */
    watchdog_feed();
}

/* ============================================================================
 * STATE_PAN_DET Implementation
 * ============================================================================ */

void state_pan_det_entry(void) {
    /* Wake up from low power */
    peripherals_exit_low_power();
    cook_begin();

    /* Every start path (start button, profile, UI) enters here. Without PS3 there is no cooling
     * (C33): no detection power; state_pan_det_update() returns to IDLE. */
    if (!thermal_blower_start_permitted()) {
        power_set_level(0);
        display_show_message(MSG_NO_BLOWER_SUPPLY);
        watchdog_set_timeout(WDT_TIMEOUT_MONITOR_MS);
        return;
    }

    /* Enable low-power detection mode. The request is held at 5 % through the whole detection:
     * RUN_EN rises once, so BIAS_GOOD check 2 runs once per start (the binding's start sequence),
     * not per detection sample. The legacy ping (power_service_pan_pulse) is disabled; a ping
     * design must pulse the PWM with PERMIT held high, never pulse PERMIT. */
#ifdef TEMPER_PAN_CONTROL_C1
    pan_control_soak_spend();
#endif
    power_set_level(5);

    /* Visual feedback */
    display_show_message("PLACE PAN");
    led_set_pattern(LED_BLINK_SLOW);

    /* Reset detection state */
    sm_get_context()->pan_detect_confidence = 0;
    sm_get_context()->countdown_timer_ms = PAN_DETECT_TIMEOUT_MS;
    sm_get_context()->thermal_mass_estimation_done = false;

    /* Start thermal mass estimation */
    float initial_temp = read_pan_temperature();
    thermal_mass_start_estimation(&sm_get_context()->thermal_mass, initial_temp);

    /* Set watchdog */
    watchdog_set_timeout(WDT_TIMEOUT_MONITOR_MS);
}

void state_pan_det_update(void) {
    /* Start interlock (C33): PS3 absent before heating starts -> back to IDLE, no heating. */
    if (!thermal_blower_start_permitted()) {
        power_set_level(0);
        show_message_then_transition(MSG_NO_BLOWER_SUPPLY, STATE_IDLE);
        watchdog_feed();
        return;
    }

    /* B13 H2 check 2: the start was refused (BIAS_GOOD not high after RUN_EN) -> back to IDLE. */
    if (bias_start_refused_exit(STATE_IDLE)) return;

    /* The binding found an empty coil and stopped: a pan placed now cannot be seen, so say so and let the
     * user start again. */
    if (power_pan_refused()) {
        const char *why = refused_word("NO PAN");
        power_set_level(0);
        show_message_then_transition(why, STATE_IDLE);
        watchdog_feed();
        return;
    }

    /* Run pan detection */
    pan_status_t result = detect_pan_presence();

    /* Update thermal mass estimation */
    float current_temp = read_pan_temperature();
    uint32_t current_time = get_time_ms();
    (void)thermal_mass_update(&sm_get_context()->thermal_mass, current_temp, current_time);

    if (result == PAN_PRESENT) {
        sm_get_context()->pan_detect_confidence++;
        if (sm_get_context()->pan_detect_confidence >= PAN_CONFIDENCE_REQUIRED) {
            /* Record initial pan impedance for tracking */
            sm_get_context()->initial_pan_impedance = get_pan_impedance();
            
            /* Apply thermal mass estimated PID gains if available */
            if (thermal_mass_is_classified(&sm_get_context()->thermal_mass)) {
                pid_gains_t gains = thermal_mass_get_pid_gains(&sm_get_context()->thermal_mass);
                pid_set_tuning(gains.kp, gains.ki, gains.kd);
                sm_get_context()->thermal_mass_estimation_done = true;
            }
            
            transition_to(STATE_PREHEAT);
            return;
        }
    } else {
        sm_get_context()->pan_detect_confidence = 0;
    }

    /* Check for timeout */
    if (sm_get_context()->state_duration > sm_get_context()->countdown_timer_ms) {
        show_message_then_transition("NO PAN", STATE_IDLE);
        return;
    }

    /* Check for cancel */
    if (button_is_pressed(BUTTON_STOP)) {
        transition_to(STATE_IDLE);
        return;
    }

    /* Feed watchdog */
    watchdog_feed();
}

/* ============================================================================
 * STATE_PREHEAT Implementation
 * ============================================================================ */

#if COOK_BY_PROGRESS
static preheat_progress_t s_progress;
static uint32_t s_progress_ms;
/* false: the pan did not answer the heat at the preheat limit. */
static bool preheat_goes_on(float pan_c, bool due) {
    const uint32_t now = get_time_ms();
    if ((uint32_t)(now - s_progress_ms) < 100u) return !s_progress.stopped;
    s_progress_ms = now;
    const pp_result_t r = preheat_progress_step(&s_progress, due, pan_c);
    pan_control_hold_off(r != PP_GO);
    return r != PP_STOP;
}
#endif

void state_preheat_entry(void) {
    s_preheat_too_long = false;
    s_step_ask = false;
#if COOK_BY_PROGRESS
    preheat_progress_init(&s_progress);
#endif
    /* Enable full power */
    power_enable();

#ifdef TEMPER_PAN_CONTROL_C1
    /* The C1 loop restarts from the latest reading at every PREHEAT entry
     * and runs on through HEATING. */
    pan_control_begin();
#else
    /* Initialize PID with aggressive tuning */
    pid_set_tuning(2.0f, 0.1f, 0.5f);
#endif

#if !CONFIG_TEMPER_POWER_HW_BINDING
    pll_enable();
#endif

    /* Visual feedback */
    display_show_message("PREHEATING");
    s_screen[0] = '\0';
    cook_flush_knob();
    led_set_pattern(LED_STEADY_ORANGE);

    /* Fan to moderate speed */
    fan_set_speed(FAN_SPEED_MEDIUM);

    /* Set watchdog */
    watchdog_set_timeout(WDT_TIMEOUT_ACTIVE_MS);
}

void state_preheat_update(void) {
    /* B13 H2 check 2: a (re)start refused by the binding -> COOLDOWN (the coil may be hot). */
    if (bias_start_refused_exit(STATE_COOLDOWN)) return;
    if (pan_refused_exit()) return;

    /* Read current temperature */
    float current_temp = read_pan_temperature();
    if (sm_get_context()->profile.active) look_in_a_profile();
    else (void)cook_controls();
    float target;
    if (!cook_pan_target(current_temp, &target)) return;
    float temp_error = fminf(target, cook_settings().target_c) - current_temp;

    /* Check for preheat timeout - safety limit */
#if COOK_BY_PROGRESS
    if (!preheat_goes_on(current_temp, sm_get_context()->state_duration > COOK_MAX_PREHEAT_MS)) {
#else
    if (sm_get_context()->state_duration > COOK_MAX_PREHEAT_MS) {
#endif
        s_preheat_too_long = true;
        enter_hardware_latched_fault(FAULT_THERMAL_RUNAWAY);
        return;
    }
    
#ifdef TEMPER_PAN_CONTROL_C1
    {
        const pan_control_status_t pc = pan_control_step(target, sm_get_context()->intensity_level);
        if (pan_control_exit(pc)) return;
        /* Hand over to HEATING on the pan-temperature estimate; the loop
         * keeps running there (same threshold as the legacy temp_error). */
        const float t_hat = pan_control_t_hat();
        if (isfinite(t_hat) && t_hat >= fminf(target, cook_settings().target_c) - 10.0f) {
            transition_to(STATE_HEATING);
            return;
        }
        (void)temp_error;
    }
#else
    /* Aggressive power control with intensity limiting */
    uint8_t requested_power = 0;
    if (temp_error > 50.0f) {
        requested_power = 100;
    } else if (temp_error > 10.0f) {
        requested_power = 50;
    } else {
        /* Close to target: switch to precision control */
        transition_to(STATE_HEATING);
        return;
    }

    float intensity_max[] = {0.1f, 0.2f, 0.3f, 0.4f, 0.5f, 0.6f, 0.7f, 0.8f, 0.9f, 1.0f};
    uint8_t clamped_power = (uint8_t)fminf((float)requested_power, intensity_max[sm_get_context()->intensity_level - 1] * 100.0f);
    power_set_level(state_handlers_apply_thermal_caps(clamped_power, current_temp));
#endif

    /* Safety checks */
    if (check_safety_interlocks()) {
        return;
    }

    /* Check for pan removal */
    if (detect_pan_presence() == PAN_ABSENT) {
        transition_to(STATE_NO_PAN);
        return;
    }

    /* Check for stop button */
    if (button_is_pressed(BUTTON_STOP)) {
        transition_to(STATE_COOLDOWN);
        return;
    }

    /* Update display */
    char wall[24];
    snprintf(wall, sizeof wall, "WALL LIMIT %u A", cook_wall_a(sm_get_context()->menu.prefs));
    const bool limited = (sm_get_context()->menu.prefs & COOK_PREF_WALL) != 0u; /* why it takes longer, in turn with the rest */
    (void)ask_before_the_end(); /* a pan put back cold; the heat ends once it is hot again */
    menu_first();
    const char *ask = ask_words();
    cook_screen(ask != NULL ? ask : limited && get_time_ms() / 2000u % 2u ? wall : sm_get_context()->use_probe ? "FOOD, PREHEATING" : "PREHEATING");
    cook_reading(current_temp);

    /* Feed watchdog */
    watchdog_feed();
}

/* ============================================================================
 * STATE_HEATING Implementation
 * ============================================================================ */

void state_heating_entry(void) {
    s_preheat_too_long = false;
    if (!s_was_hot) s_heating_ms = get_time_ms();
    s_was_hot = true;
#ifdef TEMPER_PAN_CONTROL_C1
    /* PREHEAT started the loop; it continues here. Any other way in starts it. */
    if (sm_get_context()->previous_state != STATE_PREHEAT || !pan_control_is_running()) {
        pan_control_begin();
    }
#else
    if (sm_get_context()->target_temperature < 50.0f) {
        /* low_temp_start(sm_get_context()->target_temperature); */
        /* Switch to precision PID tuning for low temp */
        pid_set_tuning(0.5f, 0.01f, 0.1f);
        pid_reset_integral();
    } else {
        /* Switch to precision PID tuning */
        pid_set_tuning(1.0f, 0.05f, 0.2f);
        pid_reset_integral();
    }
#endif

    /* Visual feedback */
    if (!s_notice || (uint32_t)(get_time_ms() - s_notice_ms) >= NOTICE_MS) display_show_message("HEATING"); /* else what PREHEAT just said stays its 5 s */
    s_screen[0] = '\0';
    led_set_pattern(LED_STEADY_GREEN);

    /* Fan to automatic control */
    fan_set_auto_mode(true);

    /* Set watchdog */
    watchdog_set_timeout(WDT_TIMEOUT_ACTIVE_MS);
    
    /* Reset pan absent counter */
    sm_get_context()->pan_absent_count = 0;
}

void state_heating_update(void) {
    /* B13 H2 check 2: a restart refused by the binding (the request went to zero, e.g. the PID at
     * target, and RUN_EN rose again into a low BIAS_GOOD) -> COOLDOWN. */
    if (bias_start_refused_exit(STATE_COOLDOWN)) return;
    if (pan_refused_exit()) return;

    /* Read current temperature */
    float current_temp = read_pan_temperature();
    uint32_t now = get_time_ms();

    /* 1. Update Profile if active */
    if (sm_get_context()->profile.active) {
        bool stage_changed = profile_update(&sm_get_context()->profile, current_temp, now);
        
        if (sm_get_context()->profile.completed) {
            watchdog_feed();
            chime_start(&s_chime, get_time_ms(), panel_touches());
            show_message_then_transition("COMPLETE", STATE_COOLDOWN);
            return;
        }

        if (stage_changed) {
            buzzer_beep(BEEP_STAGE_CHANGE_MS);
            /* Optional: display new stage name/info */
        }

        /* Override user settings with profile settings */
        float p_target;
        uint8_t p_intensity;
        bool p_use_probe;
        profile_get_current_settings(&sm_get_context()->profile, &p_target, &p_intensity, &p_use_probe);
        
        sm_get_context()->target_temperature = fminf(p_target, COOK_MAX_TARGET_C);
        sm_get_context()->intensity_level = p_intensity;
        cook_use_probe(p_use_probe);
    } else {
        (void)cook_controls();
    }
    if (sm_get_context()->profile.active) look_in_a_profile();
    float target;
    if (!cook_pan_target(current_temp, &target)) return;

#ifdef TEMPER_PAN_CONTROL_C1
    if (pan_control_exit(pan_control_step(target, sm_get_context()->intensity_level))) {
        return;
    }
#else
    if (target < 50.0f) {
        /* Run low-temperature burst control */
        /* low_temp_update(current_temp); */
        /* Use standard PID for now */
        float pid_output = pid_update(target, current_temp);
        power_set_level(state_handlers_apply_thermal_caps((uint8_t)(pid_output * 10), current_temp));
    } else {
        /* Run standard PID controller */
        float pid_output = pid_update(target, current_temp);
        
        /* Apply intensity limiting */
        float intensity_max[] = {0.1f, 0.2f, 0.3f, 0.4f, 0.5f, 0.6f, 0.7f, 0.8f, 0.9f, 1.0f};
        float clamped_output = fminf(pid_output, intensity_max[sm_get_context()->intensity_level - 1] * 100.0f);
        power_set_level(state_handlers_apply_thermal_caps((uint8_t)clamped_output, current_temp));
    }
#endif

#if !CONFIG_TEMPER_POWER_HW_BINDING
    pll_update();
#endif

    /* Safety checks */
    if (check_safety_interlocks()) {
        watchdog_feed();
        return;
    }

#ifndef TEMPER_PAN_CONTROL_C1
    /* Thermal runaway detection. C1 builds: the supervisor in pan_control_step() replaces this latch
     * (stage 1 holds power 0 above target + 10 K; 2a / 2b latch when the pan still heats). A hot pan
     * placed above target or a lowered target tripped it falsely (sensor-r3 D-RUN). */
    if (current_temp > (target + 10.0f)) {
        watchdog_feed();
        enter_hardware_latched_fault(FAULT_THERMAL_RUNAWAY);
        return;
    }
#endif

    /* Pan removal detection (with debouncing) */
    if (detect_pan_presence() == PAN_ABSENT) {
        sm_get_context()->pan_absent_count++;
        if (sm_get_context()->pan_absent_count > PAN_DEBOUNCE_COUNT) {
            watchdog_feed();
            transition_to(STATE_NO_PAN);
            return;
        }
    } else {
        sm_get_context()->pan_absent_count = 0;
    }

    /* User input */
    if (button_is_pressed(BUTTON_STOP)) {
        watchdog_feed();
        transition_to(STATE_COOLDOWN);
        return;
    }

    if (step_update()) return;
    if (cook_timer_ended() || cook_left_alone()) return;
#if CONFIG_TEMPER_BENCH_SPRUNG_MAX_C
    if (cook_nobody_there(target)) return;
#endif
    menu_first();
    cook_screen(ask_words());

    cook_reading(current_temp);

    /* Feed watchdog */
    watchdog_feed();
}

/* ============================================================================
 * STATE_NO_PAN Implementation
 * ============================================================================ */

void state_no_pan_entry(void) {
    /* Immediately cut power */
    power_set_level(0);

    /* Alert user */
    display_show_message("PAN REMOVED");
    led_set_pattern(LED_BLINK_FAST);
    buzzer_beep(BEEP_PAN_REMOVED_MS);

    /* Start countdown */
    sm_get_context()->countdown_timer_ms = NO_PAN_TIMEOUT_MS;

    /* Reset thermal mass estimation for new pan */
    thermal_mass_reset(&sm_get_context()->thermal_mass);
    sm_get_context()->thermal_mass_estimation_done = false;

    /* Set watchdog */
    watchdog_set_timeout(WDT_TIMEOUT_EXTENDED_MS);
}

void state_no_pan_update(void) {
    /* Check if pan replaced */
    if (detect_pan_presence() == PAN_PRESENT) {
        /* Verify impedance matches (within 10%) */
        float current_impedance = get_pan_impedance();
        
        /* Guard against division by zero */
        if (sm_get_context()->initial_pan_impedance <= 0.0f) {
            /* No valid initial impedance - accept any pan */
            transition_to(STATE_PREHEAT);
            return;
        }
        
        float impedance_error = fabsf(current_impedance - sm_get_context()->initial_pan_impedance) /
                               sm_get_context()->initial_pan_impedance;

        if (impedance_error < 0.10f) {
            /* Same pan: resume heating */
            transition_to(STATE_PREHEAT);
            return;
        } else {
            /* Different pan detected */
            show_message_then_transition("DIFFERENT PAN", STATE_COOLDOWN);
            return;
        }
    }

    /* Check timeout */
    if (sm_get_context()->state_duration > sm_get_context()->countdown_timer_ms) {
        transition_to(STATE_COOLDOWN);
        return;
    }

    /* Update countdown display */
    uint16_t seconds_remaining = (uint16_t)((sm_get_context()->countdown_timer_ms - sm_get_context()->state_duration) / 1000);
    display_update_countdown(seconds_remaining);

    /* Check for immediate cancel */
    if (button_is_pressed(BUTTON_STOP)) {
        transition_to(STATE_COOLDOWN);
        return;
    }

    /* Feed watchdog */
    watchdog_feed();
}

/* ============================================================================
 * STATE_COOLDOWN Implementation
 * ============================================================================ */

#define COOL_BLIND_MS 5000u
static uint32_t s_cool_read_ms;
static const char *s_cool_said;
void state_cooldown_entry(void) {
    s_cool_read_ms = get_time_ms();
    s_cool_said = NULL;
    /* Disable all power */
    power_set_level(0);
    pwm_set_duty_cycle(0);

#if !CONFIG_TEMPER_POWER_HW_BINDING
    pll_disable();
#endif

    /* Maximum fan speed */
    fan_set_speed(FAN_SPEED_MAX);

    /* Record starting temperature */
    sm_get_context()->cooldown_start_temp = read_heatsink_temperature();

    /* Visual feedback */
    display_show_message("COOLING");
    led_set_pattern(LED_BLINK_SLOW);

    /* Disable start button */
    button_set_enabled(BUTTON_START, false);

    /* Set watchdog */
    watchdog_set_timeout(WDT_TIMEOUT_MONITOR_MS);
}

void state_cooldown_update(void) {
    /* Read temperature */
    float current_temp = read_heatsink_temperature();

    /* Check if cool enough */
    if (current_temp < SAFE_IDLE_TEMP) {
        watchdog_feed();
        transition_to(STATE_IDLE);
        return;
    }

    /* Safety check: temperature should NOT rise during cooldown */
    if (current_temp > (sm_get_context()->cooldown_start_temp + 5.0f)) {
        watchdog_feed();
        enter_hardware_latched_fault(FAULT_COOLDOWN_OVERHEAT);
        return;
    }

    /* A bead that reads nothing never gets under 50 C: say which, or COOLING stays for ever without a word. No heat until it reads. */
    if (isfinite(current_temp)) s_cool_read_ms = get_time_ms();
    const bool blind = (uint32_t)(get_time_ms() - s_cool_read_ms) >= COOL_BLIND_MS;
    const char *said = blind ? with_hot_glass("HEATSINK SENSOR J2") : s_glass.hot ? "COOLING - HOT GLASS" : "COOLING";
    if (said != s_cool_said) display_show_message(said);
    s_cool_said = said;

    /* The pan's reading, or none. The heatsink's own is no news for a hand near the glass: it may be 45 beside COOLING - HOT GLASS. */
    display_update_temperature(read_pan_temperature());

    /* Feed watchdog */
    watchdog_feed();
}

/* ============================================================================
 * STATE_FAULT Implementation
 * ============================================================================ */

/* A probe-fault reset is verified by a manual MAX31865 fault cycle (sensor-r3 D-RESET), about 0.1 s:
 * longer than a short press, so a press stays armed this long with the coil off. Other faults still
 * need the button held. */
#define RESET_PROBE_ARM_MS 1000u
static uint32_t s_reset_armed_at_ms;
static bool s_reset_armed;

extern bool power_path_rearmable(void);

static bool is_probe_fault(fault_code_t f) {
    return f == FAULT_PROBE_OPEN || f == FAULT_PROBE_SHORT;
}

static void accept_fault_reset(void) {
    s_reset_armed = false;
    sm_get_context()->fault_code = FAULT_NONE;
    buzzer_stop();
    transition_to(STATE_INIT);
}

/* A plug or the mains instead of the fault's name (power_fault_cause). The read-backs trail the stop by a poll or two, so it is
 * looked for during CAUSE_MS after it, never later: by then someone may have touched the plugs. */
#define CAUSE_MS 300u
static const char *s_cause;

/* The 24 V supply's loss (a thermostat, F4) shows only when its voltage has sunk: up to 4.5 s after the stop, and 0.2 s to be sure. */
#define CAUSE_24V_MS 6000u
static bool s_cause_24v;
static bool takes_24v_word(fault_code_t f) { return f == FAULT_POWER_STAGE || f == FAULT_IGBT_SHORT || f == FAULT_BIAS_GOOD_LOST; }
static const char *look_24v(uint32_t ms) { /* all that it can be, 2 s each */
    static const char *const LOOK[] = {"J3 14 18 19 OR F4", "OR A BURNT STAGE", "OFF 10 S, THEN ON"};
    return LOOK[ms / 2000u % 3u];
}

static const char *fault_name(void) {
    const fault_code_t f = sm_get_context()->fault_code;
    if (s_cause != NULL) return s_cause;
#if CONFIG_TEMPER_BENCH_SPRUNG_MAX_C
    if (f == FAULT_THERMAL_RUNAWAY && s_rose_after_loss) return "READING WENT UP";
#endif
    return f == FAULT_THERMAL_RUNAWAY && s_preheat_too_long ? "TARGET NOT REACHED" : state_machine_get_fault_string(f);
}

void state_handlers_unplug(void) {
    static uint32_t s_said_for = UINT32_MAX; /* once for each fault state entered: the call writes the first line too */
    const uint32_t entry = sm_get_context()->state_entry_time;
    if (s_said_for != entry) display_show_fault_name("POWER IS STILL ON");
    s_said_for = entry;
    display_show_message("UNPLUG THE COOKER NOW"); /* 21 characters is all the panel shows */
    buzzer_beep_continuous();
    power_set_level(0);
    watchdog_feed();
}

void state_fault_entry(void) {
    s_reset_armed = false;
    s_cause = power_fault_cause(sm_get_context()->fault_code);
    s_cause_24v = false;
    /* EMERGENCY SHUTDOWN */
    power_set_level(0);
    pwm_disable_all();
#if !CONFIG_TEMPER_POWER_HW_BINDING
    pll_disable();
#endif

    /* Maximum cooling */
    fan_set_speed(FAN_SPEED_MAX);

    /* Alert user */
    led_set_pattern(LED_FAULT);
    display_show_fault_name(fault_name()); /* the panel's second line keeps it as long as the fault lasts */
    if (state_machine_sounder()) buzzer_beep_continuous();

    /* Log to EEPROM */
    fault_keep();

    /* Set watchdog */
    watchdog_set_timeout(WDT_TIMEOUT_EXTENDED_MS);
}

void state_fault_update(void) {
    /* Ensure power stays off */
    power_set_level(0);

    /* Display fault info */
    if (s_cause == NULL && sm_get_context()->state_duration <= CAUSE_MS &&
        (s_cause = power_fault_cause(sm_get_context()->fault_code)) != NULL) display_show_fault_name(s_cause);
    if (s_cause == NULL && takes_24v_word(sm_get_context()->fault_code) && sm_get_context()->state_duration <= CAUSE_24V_MS &&
        (s_cause = power_24v_word()) != NULL) {
        s_cause_24v = true;
        display_show_fault_name(s_cause);
    }
    const char *why = sm_get_context()->fault_code == FAULT_SELF_TEST_FAILED ? power_arm_reason() : NULL;
    if (sm_get_context()->fault_code == FAULT_POWER_STAGE && s_cause != NULL) why = "OFF 10 S, THEN ON"; /* it was the mains, or relay K1 */
    if (s_cause_24v) why = look_24v(sm_get_context()->state_duration);
#if CONFIG_TEMPER_BENCH_SPRUNG_MAX_C
    if (sm_get_context()->fault_code == FAULT_THERMAL_RUNAWAY && s_rose_after_loss) why = look_rose(sm_get_context()->state_duration);
#endif
    if (sm_get_context()->fault_code == FAULT_SELF_TEST_FAILED && (why == NULL || !strcmp(why, "SELF TEST"))) why = self_test_failure();
    display_show_message(with_hot_glass(why ? why : fault_name()));

    /* Check for user reset */
    if (button_is_pressed(BUTTON_BACK)) {
        if (fault_cleared()) {
            /* Fault condition has cleared: reinitialize */
            accept_fault_reset();
            return;
        }
        display_show_message(sm_get_context()->fault_code == FAULT_POWER_STAGE ||
#if CONFIG_TEMPER_BENCH_SPRUNG_MAX_C
                             sm_get_context()->fault_code == FAULT_PAN_CONTACT ||
#endif
                             (is_probe_fault(sm_get_context()->fault_code) && !power_path_rearmable())
                                 ? "POWER CYCLE TO RESET" : "FAULT PERSISTS");
        buzzer_beep(BEEP_FAULT_PERSISTS_MS);
        s_reset_armed = true;
        s_reset_armed_at_ms = get_time_ms();
    } else if (s_reset_armed) {
        if (!is_probe_fault(sm_get_context()->fault_code) ||
            (uint32_t)(get_time_ms() - s_reset_armed_at_ms) > RESET_PROBE_ARM_MS) {
            s_reset_armed = false;
        } else if (fault_cleared()) {
            accept_fault_reset();
            return;
        }
    }

    /* Monitor critical temperature even in fault — threshold from
     * config.yaml (interlocks: FAULT_STATE_MAX_TEMP_C) */
    if (read_heatsink_temperature() > FAULT_STATE_MAX_TEMP_C) {
        trigger_hardware_shutdown();
    }

    /* Feed watchdog */
    watchdog_feed();
}

/* ============================================================================
 * STATE_RUNAWAY_FAULT Implementation
 * ============================================================================ */

void state_runaway_fault_entry(void) {
    /* EMERGENCY SHUTDOWN */
    power_set_level(0);
    pwm_disable_all();
#if !CONFIG_TEMPER_POWER_HW_BINDING
    pll_disable();
#endif

    /* Maximum cooling */
    fan_set_speed(FAN_SPEED_MAX);

    /* Alert user */
    led_set_pattern(LED_FAULT);
    display_show_fault(sm_get_context()->fault_code);
    buzzer_beep_continuous();

    /* Log to EEPROM */
    (void)power_stage_rest(true);
    eeprom_log_fault(sm_get_context()->fault_code, get_time_ms());

    /* Set watchdog */
    watchdog_set_timeout(WDT_TIMEOUT_EXTENDED_MS);
}

void state_runaway_fault_update(void) {
    /* Dead-end state: power stays off.  Only a hardware reset
     * (power-cycle) clears the latch, but software can check
     * whether the fault condition has cleared and attempt
     * re-initialization. */
    watchdog_feed();

    /* Check for user reset attempt */
    if (button_is_pressed(BUTTON_BACK)) {
        if (fault_cleared()) {
            sm_get_context()->fault_code = FAULT_NONE;
            sm_get_context()->runaway_latched = false;
            buzzer_stop();
            transition_to(STATE_INIT);
            return;
        } else {
            display_show_message("FAULT PERSISTS");
            buzzer_beep(BEEP_FAULT_PERSISTS_MS);
        }
    }
}
