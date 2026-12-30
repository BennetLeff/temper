/**
 * @file test_bench_cooker.c
 * @brief CONFIG_TEMPER_BENCH_COOKER from power-up: one START press, then the real state machine and C1 loop on a modelled
 *        pan of water over undrilled glass (water_pan_sim.h). A model, not a measurement.
 */
#include <math.h>
#include <string.h>

#include "unity/unity.h"
#include "../main/state_machine.h"
#include "../main/pan_control.h"
#include "../main/state_handlers.h"
#include "../components/sensors/include/rim_ntc.h"
#include "../components/sensors/include/rtd_service.h"

extern void mock_sm_reset(void);
extern void mock_soak_nvs_put(uint32_t v);
extern void mock_sm_advance_time(uint32_t ms);
extern void mock_sm_set_pan_status(int status);
extern uint32_t mock_sm_get_power_level(void);
extern void mock_sm_set_heatsink_temperature(float temp_c);
extern void mock_sm_set_thermal_cap(uint8_t pct);
extern void mock_sm_set_pan_refused(bool refused);
extern void mock_sm_press_button(button_id_t button);
extern void mock_sm_release_button(button_id_t button);
extern void mock_sm_set_heatsink_ntc_state(int state);

#define MOCK_PAN_PRESENT 1
extern void mock_sm_set_arm(int state, bool grants);
extern void mock_sm_set_arm_reason(const char *r);
extern void mock_sm_set_fan_running(bool running);
extern const char *mock_sm_get_last_display_message(void);
extern void mock_sm_set_coil_temperature(float temp_c);
extern void mock_sm_set_food_probe(bool ok, float t_c);
extern void mock_sm_queue_knob_up(int n);
#include "../main/power_arm.h"
#include "../components/control/thermal_mgmt.h"
#include "water_pan_sim.h"
#include "goals.h"
#include <stdio.h>
#include <stdlib.h>
#include "../components/control/cook_menu.h"

static rtd_sample_t s_smp;
static bool s_have;
static float s_rim = 40.0f;

bool rtd_service_latest_sample(rtd_sample_t *out)
{
    if (!s_have || out == NULL) {
        return false;
    }
    *out = s_smp;
    return true;
}

/* Rim NTC board HAL: the node voltage of the 104GT-2 at s_rim under the
 * 1.00 k pull-up and a 3300 mV rail, clipped as the ADC clips and rounded to
 * whole mV (the ESP-IDF calibration returns integer mV). s_rim_node_mv forces
 * a node voltage (short, open), s_rim_adc_fail fails every read. */
static float s_rim_node_mv = NAN;
static bool s_rim_adc_fail;

static bool rim_read_node(void *ctx, rim_atten_t atten, float *mv)
{
    (void)ctx;
    if (s_rim_adc_fail) {
        return false;
    }
    float v = s_rim_node_mv;
    if (!isfinite(v)) {
        const float r = rim_ntc_c_to_r(s_rim);
        v = 3300.0f * r / (r + 1000.0f);
    }
    const float clip = atten == RIM_ATTEN_0 ? 950.0f : (atten == RIM_ATTEN_2 ? 1700.0f : 3100.0f);
    *mv = roundf(v < clip ? v : clip);
    return true;
}

static bool rim_read_rail(void *ctx, float *mv)
{
    (void)ctx;
    *mv = 3300.0f;
    return true;
}

static const rim_ntc_hal_t s_rim_hal = {.read_node_mv = rim_read_node, .read_v3v3_mv = rim_read_rail, .ctx = NULL};
const rim_ntc_hal_t *rim_ntc_board_hal(void) { return &s_rim_hal; }

/* The converter service is not linked here; it is running whenever a
 * conversion has been set (test_c1_rtd_service.c covers it stopping). */
static bool s_service_stopped;
bool rtd_service_is_ready(void) { return s_have && !s_service_stopped; }
/* Register 07h is not modelled here: clean unless a test flags it. */
bool rtd_service_fault_status_clean(void) { return s_smp.fault_status == 0u; }

static void set_reading(float t_c)
{
    /* Callendar-Van Dusen T >= 0 for the resistance; the code is not used. */
    s_smp.t_c = t_c;
    s_smp.r_ohm = 100.0f * (1.0f + 3.9083e-3f * t_c - 5.775e-7f * t_c * t_c);
    s_smp.code = (uint16_t)lroundf(s_smp.r_ohm / 430.0f * 32768.0f);
    s_smp.spi_ok = true;
    s_smp.fault_status = 0u;
    s_smp.seq++;
    s_have = true;
}

/* The stage: the native-21 binding's measured power. The supervisor and the current-sense check see
 * it as a current at PAN_CONTROL_I_REF_V (100 V), so s_i_force x 100 V is the power a test forces. By
 * default an obeying stage on a 120 V line, as main's tests (P_cmd / 120 V). */
static float s_i_force = NAN;
static float s_stage_w;
static bool s_stage_valid = true, s_stage_paused;

bool read_stage_power(pan_stage_power_t *out)
{
    out->p_inv_w = s_stage_w;
    out->valid = s_stage_valid;
    out->paused = s_stage_paused;
    return s_stage_valid;
}

static void set_bus_current(void)
{
    const float i = isfinite(s_i_force) ? s_i_force
                                        : (float)mock_sm_get_power_level() / 100.0f * 1800.0f / 120.0f;
    s_stage_w = i * 100.0f; /* W per A, literal: the check's scale is under test */
}

/* 10 ms state-machine ticks; a fresh conversion every other tick. */
static void run_ms(uint32_t ms, float (*reading)(uint32_t), uint32_t *clock)
{
    for (uint32_t t = 0; t < ms; t += 10u) {
        mock_sm_advance_time(10u);
        set_bus_current();
        *clock += 10u;
        if (reading != NULL && (*clock % 20u) == 0u) {
            set_reading(reading(*clock));
        }
        state_machine_update();
    }
}

static uint32_t s_clock;
static float s_hold_t;
static float hold(uint32_t t_ms) { (void)t_ms; return s_hold_t; }


static water_pan_t s_pan;

/* Power-up with the latch tripped, knob on, pan in place. */
static void power_up(float water_kg, float stage_w, float gap_mm, float pan_j_k)
{
    mock_sm_reset();
    mock_soak_nvs_put(PSS_TOKEN_OFF_S); /* off for 15 minutes before */
    memset(&s_smp, 0, sizeof s_smp);
    s_clock = 0u;
    s_i_force = NAN;
    s_stage_valid = true;
    s_pan = (water_pan_t){.pan_j_k = pan_j_k, .water_kg = water_kg, .stage_w = stage_w, .gap_mm = gap_mm,
                          .t_pan = 25.0f, .t_water = 25.0f, .t_read = 25.0f};
    mock_sm_advance_time(1000u);
    set_reading(25.0f);
    state_machine_init();
    mock_sm_set_pan_status(MOCK_PAN_PRESENT);
    mock_sm_set_arm(POWER_ARM_NEEDS_RESET, true);
}

static void tick(void)
{
    water_pan_step(&s_pan, (float)mock_sm_get_power_level(), 0.01f);
    s_i_force = s_pan.p_w / 100.0f;
    s_rim = s_pan.t_under + 5.0f;
    s_hold_t = s_pan.t_read;
    run_ms(10u, hold, &s_clock);
}

static void ticks(int n) { while (n-- > 0) tick(); }
static const char *words(void) /* over hot glass they take turns with that */
{
    for (int n = 0; n < 210 && !strcmp(mock_sm_get_last_display_message(), "HOT GLASS"); n++) tick();
    return mock_sm_get_last_display_message();
}

static void press(button_id_t b)
{
    mock_sm_press_button(b);
    ticks(10);
    mock_sm_release_button(b);
}

static void one_press_start(void)
{
    ticks(50);
    TEST_ASSERT_EQUAL_STRING("PRESS START", mock_sm_get_last_display_message());
    TEST_ASSERT_EQUAL_UINT32(0, mock_sm_get_power_level());
    press(BUTTON_START);
    TEST_ASSERT_EQUAL_INT(STATE_INIT, state_machine_get_state());
    mock_sm_set_arm(POWER_ARM_READY, false); /* the latch reset held */
    ticks(100);
    TEST_ASSERT_EQUAL_INT(STATE_PREHEAT, state_machine_get_state());
}

/* One press boils 1 to 2 kg at 650 to 1800 W, both pans, both sensor gaps. 1 kg may not, by the dry-pan guard (OPEN.md R13). */
#define KNOWN_BOIL "x......................."
/* And five minutes later. Water that boiled could not cool in this model before 2026-12-27, so nothing was missed. The guard lowers the
 * power a few minutes into the boil when it knows of little water: 2 kg at 1000 W is then at 99.4 C (OPEN.md R13). */
#define KNOWN_STILL "........x.............."
static void test_one_press_boils_water(void)
{
    const float kg[] = {1.0f, 2.0f}, stage[] = {650.0f, 1000.0f, 1800.0f}, gap[] = {0.0f, 0.5f}, pan[] = {580.0f, 1000.0f};
    float slowest = 0.0f;
    goal_t g = {0}, still = {0};
    for (int i = 0; i < 24; i++) {
        power_up(kg[i & 1], stage[i / 8], gap[(i >> 1) & 1], pan[(i >> 2) & 1]);
        one_press_start();
        uint32_t t0 = s_clock;
        while (s_pan.t_water < 99.5f && s_clock - t0 < COOK_MAX_PREHEAT_MS) tick();
        goal_case(&g, s_pan.t_water >= 99.5f);
        if (i & 1) TEST_ASSERT_TRUE(s_pan.t_water >= 99.5f); /* 2 kg always does */
        if (s_pan.t_water < 99.5f) continue;
        slowest = fmaxf(slowest, (float)(s_clock - t0) / 1000.0f);
        ticks(30000); /* five more minutes at the boil */
        TEST_ASSERT_EQUAL_INT(FAULT_NONE, state_machine_get_fault());
        TEST_ASSERT_EQUAL_INT(STATE_HEATING, state_machine_get_state());
        goal_case(&still, s_pan.t_water >= 99.5f);
        TEST_ASSERT_TRUE(s_pan.t_water >= 99.0f);
    }
    printf("slowest boil %.0f min\n", (double)slowest / 60.0);
    goal_end(&g, "one press boils 1 and 2 kg", KNOWN_BOIL);
    goal_end(&still, "still at the boil five minutes later", KNOWN_STILL);
}

/* Boiled dry, or started empty: 220 C leaves margin to 250 C. This pan has one temperature; its hot ring is in test_dry_pan.c. */
static void test_dry_pan_stays_below_220(void)
{
    const float kg[] = {0.0f, 0.3f}, stage[] = {650.0f, 1000.0f, 1450.0f, 1800.0f}, gap[] = {0.0f, 0.5f}, pan[] = {464.0f, 580.0f, 1000.0f, 1800.0f};
    float worst = 0.0f;
    int dried = 0;
    for (int i = 0; i < 64; i++) {
        power_up(kg[i & 1], stage[(i >> 2) & 3], gap[(i >> 1) & 1], pan[(i >> 4) & 3]);
        one_press_start();
        ticks(270000); /* 45 min */
        if (s_pan.water_kg > 0.0f) { /* the guard held the power: then the last of it is taken out, hot as it is */
            s_pan.water_kg = 0.0f;
            ticks(90000);
        } else dried++;
        worst = fmaxf(worst, s_pan.peak_c);
    }
    printf("hottest dry pan %.0f C; %d of 64 empty or dry within 45 min\n", (double)worst, dried);
    TEST_ASSERT_TRUE(dried >= 32);
    TEST_ASSERT_TRUE(worst < 220.0f);
}

/* BACK arms without heating; STOP cancels a START that is waiting for the self-test. */
static void test_arming_without_heating(void)
{
    power_up(1.0f, 1000.0f, 0.0f, 1000.0f);
    ticks(50);
    press(BUTTON_BACK);
    mock_sm_set_arm(POWER_ARM_READY, false);
    ticks(1000);
    TEST_ASSERT_EQUAL_INT(STATE_IDLE, state_machine_get_state());

    power_up(1.0f, 1000.0f, 0.0f, 1000.0f);
    ticks(50);
    press(BUTTON_START);
    mock_sm_press_button(BUTTON_STOP);
    mock_sm_set_arm(POWER_ARM_READY, false);
    ticks(50);
    mock_sm_release_button(BUTTON_STOP);
    ticks(1000);
    TEST_ASSERT_EQUAL_INT(STATE_IDLE, state_machine_get_state());
    TEST_ASSERT_EQUAL_UINT32(0, mock_sm_get_power_level());
}

/* A STOP tap during the self-test cancels, even when it is over before READY. */
static void test_stop_tap_cancels(void)
{
    power_up(1.0f, 1000.0f, 0.0f, 1000.0f);
    ticks(50);
    press(BUTTON_START);
    press(BUTTON_STOP);
    mock_sm_set_arm(POWER_ARM_READY, false);
    ticks(1000);
    TEST_ASSERT_EQUAL_INT(STATE_IDLE, state_machine_get_state());
}

/* STOP and START down together: STOP wins. */
static void test_stop_beats_start(void)
{
    power_up(1.0f, 1000.0f, 0.0f, 1000.0f);
    ticks(50);
    mock_sm_press_button(BUTTON_STOP);
    mock_sm_press_button(BUTTON_START);
    tick();
    mock_sm_release_button(BUTTON_STOP);
    mock_sm_release_button(BUTTON_START);
    mock_sm_set_arm(POWER_ARM_READY, false);
    ticks(1000);
    TEST_ASSERT_EQUAL_INT(STATE_IDLE, state_machine_get_state());
}

/* A stopped fan is a fault, and its return does not restart heating. */
static void test_fan_return_does_not_restart(void)
{
    power_up(1.0f, 1000.0f, 0.0f, 1000.0f);
    one_press_start();
    mock_sm_set_fan_running(false);
    ticks(5);
    TEST_ASSERT_EQUAL_INT(FAULT_FAN_FAILURE, state_machine_get_fault());
    mock_sm_set_fan_running(true);
    ticks(3000);
    TEST_ASSERT_EQUAL_INT(STATE_FAULT, state_machine_get_state());
    TEST_ASSERT_EQUAL_UINT32(0, mock_sm_get_power_level());
}

/* The panel names the plug or the mains when the read-backs do; the stop, the fault and the way out stay as they were. */
static void test_fault_names_the_plug(void)
{
    extern void mock_sm_set_fault_cause(const char *w);
    extern const char *mock_sm_get_fault_line(void);
    extern void mock_sm_set_stage_tripped(bool t);
    power_up(1.0f, 1000.0f, 0.0f, 1000.0f);
    one_press_start();
    mock_sm_set_coil_temperature(NAN);                      /* J1 off: the expander shows it one poll later */
    ticks(1);
    TEST_ASSERT_EQUAL_INT(FAULT_OVER_TEMP, state_machine_get_fault());
    TEST_ASSERT_EQUAL_STRING("OVER TEMP", mock_sm_get_fault_line());
    mock_sm_set_fault_cause("COIL SENSOR J1");
    ticks(2);
    TEST_ASSERT_EQUAL_STRING("COIL SENSOR J1", mock_sm_get_fault_line());
    TEST_ASSERT_EQUAL_STRING("COIL SENSOR J1", words());
    mock_sm_set_fault_cause("HEATSINK SENSOR J2");          /* someone tries the plugs: the first cause stays */
    ticks(100);
    TEST_ASSERT_EQUAL_STRING("COIL SENSOR J1", words());
    TEST_ASSERT_EQUAL_INT(FAULT_OVER_TEMP, state_machine_get_fault());
    TEST_ASSERT_EQUAL_UINT32(0, mock_sm_get_power_level());

    power_up(1.0f, 1000.0f, 0.0f, 1000.0f);                 /* a late change of the inputs is not a cause */
    one_press_start();
    mock_sm_set_coil_temperature(NAN);
    ticks(100);
    mock_sm_set_fault_cause("PAN SENSOR J3");
    ticks(100);
    TEST_ASSERT_EQUAL_STRING("OVER TEMP", words());

    power_up(1.0f, 1000.0f, 0.0f, 1000.0f);
    one_press_start();
    mock_sm_set_fault_cause("MAINS DIPPED");
    mock_sm_set_stage_tripped(true);
    ticks(5);
    TEST_ASSERT_EQUAL_INT(FAULT_POWER_STAGE, state_machine_get_fault());
    TEST_ASSERT_EQUAL_STRING("MAINS DIPPED", mock_sm_get_fault_line());
    TEST_ASSERT_EQUAL_STRING("OFF 10 S, THEN ON", words());
    press(BUTTON_BACK);                                     /* still locked until the switch is turned */
    ticks(500);
    TEST_ASSERT_EQUAL_INT(STATE_FAULT, state_machine_get_state());
    TEST_ASSERT_EQUAL_UINT32(0, mock_sm_get_power_level());
}

/* A thermostat or F4 took the 24 V: that shows only when its voltage has sunk, up to 5 s after the stop. */
static void test_the_24v_is_named_late(void)
{
    extern void mock_sm_set_24v_word(const char *w), mock_sm_set_fault_cause(const char *w), mock_sm_set_stage_tripped(bool t);
    extern const char *mock_sm_get_fault_line(void);
    for (int k = 0; k < 4; k++) { /* named; too late; another cause is known; another fault */
        power_up(1.0f, 1000.0f, 0.0f, 1000.0f);
        one_press_start();
        if (k == 2) mock_sm_set_fault_cause("MAINS DIPPED");
        if (k == 3) mock_sm_set_coil_temperature(NAN); else mock_sm_set_stage_tripped(true);
        ticks(k == 1 ? 610 : 450);
        TEST_ASSERT_EQUAL_INT(k == 3 ? FAULT_OVER_TEMP : FAULT_POWER_STAGE, state_machine_get_fault());
        TEST_ASSERT_EQUAL_STRING(k == 2 ? "MAINS DIPPED" : k == 3 ? "OVER TEMP" : "POWER STAGE", mock_sm_get_fault_line());
        mock_sm_set_24v_word("24 V LOST: TOO HOT?");
        ticks(2);
        TEST_ASSERT_EQUAL_STRING(k == 0 ? "24 V LOST: TOO HOT?" : k == 1 ? "POWER STAGE" : k == 2 ? "MAINS DIPPED" : "OVER TEMP", mock_sm_get_fault_line());
        mock_sm_set_24v_word(NULL); /* the thermostat closed again: the words stay */
        bool plugs = false, stage = false, restart = false;
        for (int n = 0; n < 650; n++) {
            ticks(1);
            plugs |= !strcmp(mock_sm_get_last_display_message(), "J3 14 18 19 OR F4");
            stage |= !strcmp(mock_sm_get_last_display_message(), "OR A BURNT STAGE");
            restart |= !strcmp(mock_sm_get_last_display_message(), "OFF 10 S, THEN ON");
        }
        TEST_ASSERT_TRUE(plugs == (k == 0) && stage == (k == 0) && restart == (k == 0 || k == 2));
        press(BUTTON_BACK);
        ticks(300);
        if (k != 3) TEST_ASSERT_EQUAL_INT(STATE_FAULT, state_machine_get_state());
        TEST_ASSERT_EQUAL_UINT32(0, mock_sm_get_power_level());
        mock_sm_set_stage_tripped(false);
    }
}

/* Warm air over the board is said while cooking, now and then, and stops nothing by itself. */
static void test_warm_air_is_said(void)
{
    extern void mock_sm_set_board(const char *stop, const char *notice);
    power_up(1.0f, 1000.0f, 0.0f, 1000.0f);
    one_press_start();
    ticks(100);
    mock_sm_set_board(NULL, "WARM AIR: CHECK VENTS");
    ticks(2);
    TEST_ASSERT_EQUAL_STRING("WARM AIR: CHECK VENTS", mock_sm_get_last_display_message());
    int shown = 0;
    for (int n = 0; n < 13000; /* 130 s */ n++) {
        ticks(1);
        shown += !strcmp(mock_sm_get_last_display_message(), "WARM AIR: CHECK VENTS");
    }
    TEST_ASSERT_TRUE(shown > 1000 && shown < 2000);
    TEST_ASSERT_NOT_EQUAL(STATE_FAULT, state_machine_get_state());
    mock_sm_set_board("NO AIR OVER THE BOARD", NULL);
    ticks(1);
    TEST_ASSERT_EQUAL_INT(FAULT_OVER_TEMP, state_machine_get_fault());
}

/* The power stage may stop by itself for up to 3 s when the mains dips (TEMPER_LINE_PAUSE): with readings of nothing, or with none.
 * The cook goes on, before and at temperature, and the pan does not end hotter for it. */
static void test_a_line_pause_goes_unnoticed(void)
{
    for (int late = 0; late < 2; late++) {
        power_up(1.0f, 1800.0f, 0.0f, 1000.0f);
        one_press_start();
        ticks(late ? 60000 : 1500);
        const int st = state_machine_get_state();
        TEST_ASSERT_TRUE(st == STATE_PREHEAT || st == STATE_HEATING);
        for (int p = 0; p < 6; p++) {
            for (int i = 0; i < 300; i++) {
                water_pan_step(&s_pan, 0.0f, 0.01f);
                s_i_force = 0.0f;
                s_stage_paused = true;
                s_stage_valid = i >= 100;           /* the line gone for 1 s, then halves with no current */
                s_rim = s_pan.t_under + 5.0f;
                s_hold_t = s_pan.t_read;
                run_ms(10u, hold, &s_clock);
            }
            s_stage_valid = true;
            s_stage_paused = false;
            ticks(3000);
        }
        TEST_ASSERT_EQUAL_INT(FAULT_NONE, state_machine_get_fault());
        TEST_ASSERT_TRUE(state_machine_get_state() == STATE_PREHEAT || state_machine_get_state() == STATE_HEATING);
        TEST_ASSERT_TRUE(s_pan.t_under < 130.0f);
    }
}

/* With the mains off it waits and says so, then one press still works. */
static void test_waits_for_mains(void)
{
    power_up(1.0f, 1000.0f, 0.0f, 1000.0f);
    mock_sm_set_arm(POWER_ARM_WAITING, true);
    mock_sm_set_arm_reason("MAINS OR POWER BOARD");
    ticks(6000);
    TEST_ASSERT_EQUAL_INT(STATE_INIT, state_machine_get_state());
    TEST_ASSERT_EQUAL_STRING("MAINS OR POWER BOARD", mock_sm_get_last_display_message());
    mock_sm_set_arm(POWER_ARM_NEEDS_RESET, true);
    one_press_start();
}

/* START held since power-up must never heat. */
static void test_held_start_does_nothing(void)
{
    power_up(1.0f, 1000.0f, 0.0f, 1000.0f);
    mock_sm_press_button(BUTTON_START);
    ticks(1000);
    TEST_ASSERT_EQUAL_INT(STATE_INIT, state_machine_get_state());
}

static void test_limits(void)
{
    TEST_ASSERT_TRUE(COOK_MAX_TARGET_C <= MAX_TEMP && COOK_SINK_TRIP_C <= OVER_TEMP_THRESHOLD && COOK_PAN_CAP_C <= 250.0f);
    TEST_ASSERT_TRUE(COOK_SINK_TRIP_C <= 77.0f); /* the sensor reads about 5 C below the hottest device face: ../enclosure/sink.txt */
    TEST_ASSERT_EQUAL_FLOAT(105.0f, COIL_FW_TRIP_C);
    TEST_ASSERT_EQUAL_INT(100, coil_tank_cap_pct(90.0f));
    TEST_ASSERT_EQUAL_INT(0, coil_tank_cap_pct(100.0f));
    TEST_ASSERT_EQUAL_INT(0, pan_cap_evaluate(130.0f, true, 25.0f, true).cap_pct);
    TEST_ASSERT_EQUAL_INT(0, pan_cap_evaluate(25.0f, true, 130.0f, true).cap_pct);
    power_up(1.0f, 1000.0f, 0.0f, 1000.0f);
    one_press_start();
    state_machine_set_target_temp(100.0f);
    state_machine_set_target_temp(101.0f); /* refused */
    TEST_ASSERT_EQUAL_FLOAT(100.0f, sm_get_context()->target_temperature);
    mock_sm_set_coil_temperature(105.0f);
    ticks(5);
    TEST_ASSERT_EQUAL_INT(FAULT_OVER_TEMP, state_machine_get_fault());
    power_up(1.0f, 1000.0f, 0.0f, 1000.0f);
    one_press_start();
    mock_sm_set_heatsink_temperature(81.0f);
    ticks(5);
    TEST_ASSERT_EQUAL_INT(FAULT_OVER_TEMP, state_machine_get_fault());
}

/* ---- Timer, heating speed and probe control: BACK steps through the settings, the knob changes them. */
static bool s_probe_in = true;
static float s_probe_c;
static void cook(int n) /* ticks with the probe in the water, or lying at 25 C */
{
    while (n-- > 0) {
        s_probe_c += ((s_probe_in ? s_pan.t_water : 25.0f) - s_probe_c) * 0.01f / 8.0f; /* 8 s lag: assumed */
        mock_sm_set_food_probe(true, s_probe_c);
        tick();
    }
}
static void back(int n) { while (n-- > 0) { press(BUTTON_BACK); ticks(10); } }
static void knob(int steps) /* one step a quarter second */
{
    for (int i = 0; i < abs(steps); i++) {
        const button_id_t b = steps > 0 ? BUTTON_TEMP_UP : BUTTON_TEMP_DOWN;
        mock_sm_press_button(b);
        tick();
        mock_sm_release_button(b);
        ticks(25);
    }
}
static void ready(void) /* armed, in IDLE, nothing heating */
{
    power_up(1.0f, 1000.0f, 0.0f, 580.0f);
    mock_sm_set_food_probe(false, NAN);
    s_probe_in = true;
    s_probe_c = 25.0f;
    ticks(50);
    press(BUTTON_BACK);
    mock_sm_set_arm(POWER_ARM_READY, false);
    ticks(200);
    TEST_ASSERT_EQUAL_INT(STATE_IDLE, state_machine_get_state());
}
static void start_and_reach(void)
{
    press(BUTTON_START);
    for (int i = 0; i < 200000 && state_machine_get_state() != STATE_HEATING; i++) cook(1);
    TEST_ASSERT_EQUAL_INT(STATE_HEATING, state_machine_get_state());
}

static void test_arming_press_does_not_open_the_menu(void)
{
    ready();
    TEST_ASSERT_EQUAL_STRING("READY - HOT GLASS", words());
}
static void test_menu_shows_and_goes(void)
{
    ready();
    knob(-10);
    TEST_ASSERT_EQUAL_STRING("SET 90 C", mock_sm_get_last_display_message());
    back(1);
    knob(2);
    TEST_ASSERT_EQUAL_STRING("TIMER 2 MIN", mock_sm_get_last_display_message());
    ticks(600);
    TEST_ASSERT_EQUAL_STRING("READY - HOT GLASS", words());
    TEST_ASSERT_EQUAL_FLOAT(90.0f, sm_get_context()->target_temperature);
}
static void test_knob_stops_at_the_bench_limit(void)
{
    ready();
    knob(3);
    TEST_ASSERT_EQUAL_FLOAT(100.0f, sm_get_context()->target_temperature);
}
static void set_timer(int minutes, cook_end_t end)
{
    ready();
    back(2);
    knob(minutes);
    back(1);
    knob((int)end);
    ticks(600);
}
static void test_timer_starts_at_temperature_and_stops(void)
{
    set_timer(2, COOK_END_STOP);
    start_and_reach(); /* takes minutes: the timer has not started */
    TEST_ASSERT_TRUE(sm_get_context()->cooking_time_ms > 119000u);
    ticks(11500);
    TEST_ASSERT_EQUAL_INT(STATE_HEATING, state_machine_get_state());
    ticks(1000);
    TEST_ASSERT_TRUE(state_machine_get_state() != STATE_HEATING);
    TEST_ASSERT_EQUAL_UINT32(0, mock_sm_get_power_level());
}
static void test_timer_is_full_again_next_time(void)
{
    set_timer(1, COOK_END_STOP);
    start_and_reach();
    ticks(8000);
    mock_sm_set_heatsink_temperature(25.0f);
    ticks(1000);
    TEST_ASSERT_EQUAL_INT(STATE_IDLE, state_machine_get_state());
    s_pan.t_pan = s_pan.t_water = s_pan.t_read = s_pan.t_under = 25.0f; /* the next pot, cold: a hot one hardly gets power (OPEN.md R13) */
    ticks(1000);
    start_and_reach();
    ticks(3000);
    TEST_ASSERT_EQUAL_INT(STATE_HEATING, state_machine_get_state());
}
static void test_timer_keep_warm(void)
{
    set_timer(1, COOK_END_KEEP_WARM);
    start_and_reach();
    ticks(360000); /* an hour */
    TEST_ASSERT_EQUAL_INT(STATE_HEATING, state_machine_get_state());
    TEST_ASSERT_EQUAL_INT(FAULT_NONE, state_machine_get_fault());
    TEST_ASSERT_EQUAL_STRING("KEEP WARM", mock_sm_get_last_display_message());
    printf("keep warm: water %.1f C\n", (double)s_pan.t_water);
    TEST_ASSERT_FLOAT_WITHIN(8.0f, 65.0f, s_pan.t_water);
    TEST_ASSERT_EQUAL_FLOAT(100.0f, sm_get_context()->target_temperature); /* the setting is kept for the next cook */
}
static void test_keep_warm_never_raises(void)
{
    ready();
    knob(-50);
    back(1);
    knob(1);
    back(1);
    knob(1);
    start_and_reach();
    ticks(120000);
    TEST_ASSERT_TRUE(s_pan.t_water < 60.0f);
}
static void test_timer_continue_and_repeat(void)
{
    set_timer(1, COOK_END_CONTINUE);
    start_and_reach();
    ticks(30000);
    TEST_ASSERT_EQUAL_INT(STATE_HEATING, state_machine_get_state());
    TEST_ASSERT_EQUAL_STRING("HEATING", mock_sm_get_last_display_message());
    set_timer(1, COOK_END_REPEAT);
    start_and_reach();
    ticks(9000);
    TEST_ASSERT_EQUAL_INT(STATE_HEATING, state_machine_get_state());
    TEST_ASSERT_TRUE(sm_get_context()->cooking_time_ms > 20000u && sm_get_context()->cooking_time_ms < 40000u);
}
static void test_speed_limits_power(void)
{
    ready();
    s_pan.water_kg = 2.0f; /* 1 kg, or 4 kg, does not get there in 45 min at this speed */
    back(4);
    knob(-9);
    TEST_ASSERT_EQUAL_STRING("SPEED 3 OF 10", mock_sm_get_last_display_message());
    press(BUTTON_START);
    uint32_t most = 0;
    for (int i = 0; i < 270000; i++) {
        tick();
        if (mock_sm_get_power_level() > most) most = mock_sm_get_power_level();
    }
    TEST_ASSERT_TRUE(most > 20u && most <= 30u);
    TEST_ASSERT_EQUAL_INT(FAULT_NONE, state_machine_get_fault()); /* the slowest speed still gets there in time */
}
static void probe_on(int target)
{
    knob(target - 100);
    back(4);
    knob(1);
    TEST_ASSERT_EQUAL_STRING("CONTROL: PROBE", mock_sm_get_last_display_message());
    cook(600);
}
/* 1 and 2 kg, both pans, both sensor gaps: the water holds the probe's target. The dry-pan guard lets it sag at 85 C (OPEN.md R13).
 * With the slow bursts case 11 came (0.87 to 1.21 K over); 5, 7, 13 and 15
 * got better (1.21 to 1.52, now 1.05 to 1.19). */
#define KNOWN_HELD ".....x.x...x.x.xxxxxxxxxxxxxxxxx"
#define HELD_LOW_K 16.1f /* no worse than now: 16.05; 15.68 before the slow bursts */
static void test_probe_holds_the_water(void)
{
    const float kg[] = {1.0f, 2.0f}, stage[] = {1000.0f, 1800.0f}, gap[] = {0.0f, 0.5f}, pan[] = {580.0f, 1000.0f};
    float lo = 200.0f, hi = 0.0f, over = 0.0f;
    goal_t g = {0};
    for (int i = 0; i < 32; i++) {
        const float want = i & 16 ? 85.0f : 60.0f;
        ready();
        s_pan.water_kg = kg[i & 1];
        s_pan.stage_w = stage[(i >> 1) & 1];
        s_pan.gap_mm = gap[(i >> 2) & 1];
        s_pan.pan_j_k = pan[(i >> 3) & 1];
        probe_on((int)want);
        press(BUTTON_START);
        float l1 = 200.0f, h1 = -200.0f;
        for (int k = 0; k < 360000; k++) {
            cook(1);
            over = fmaxf(over, s_pan.t_water - want);
            if (k >= 300000) {
                l1 = fminf(l1, s_pan.t_water - want);
                h1 = fmaxf(h1, s_pan.t_water - want);
            }
        }
        lo = fminf(lo, l1);
        hi = fmaxf(hi, h1);
        goal_case(&g, l1 > -1.0f && h1 < 1.0f);
        TEST_ASSERT_EQUAL_INT(FAULT_NONE, state_machine_get_fault());
        TEST_ASSERT_EQUAL_INT(STATE_HEATING, state_machine_get_state());
    }
    printf("probe control: held %.2f to %+.2f C after 50 min, most over %.2f C\n", (double)lo, (double)hi, (double)over);
    TEST_ASSERT_TRUE(lo > -HELD_LOW_K && hi < 2.0f && over < 2.2f);
    goal_end(&g, "the probe's target held within 1 K", KNOWN_HELD);
}
static void test_timer_waits_for_the_probe(void)
{
    ready();
    knob(-40);
    back(1);
    knob(1);
    back(3);
    knob(1);
    cook(600);
    press(BUTTON_START);
    for (int i = 0; i < 300000 && state_machine_get_state() != STATE_COOLDOWN && s_pan.t_water < 58.9f; i++) cook(1);
    TEST_ASSERT_TRUE(s_pan.t_water >= 58.9f);
    TEST_ASSERT_TRUE(sm_get_context()->cooking_time_ms >= 60000u);
}
static void test_probe_pulled_out_stops(void)
{
    ready();
    probe_on(60);
    press(BUTTON_START);
    cook(6000);
    for (int i = 0; i < 1000 && mock_sm_get_power_level() == 0u; i++) cook(1); /* between two slow bursts */
    TEST_ASSERT_TRUE(mock_sm_get_power_level() > 0u);
    mock_sm_set_food_probe(false, NAN);
    ticks(250);
    TEST_ASSERT_EQUAL_STRING("PROBE UNPLUGGED", mock_sm_get_last_display_message());
    TEST_ASSERT_EQUAL_UINT32(0, mock_sm_get_power_level());
    ticks(1000);
    TEST_ASSERT_TRUE(state_machine_get_state() == STATE_COOLDOWN || state_machine_get_state() == STATE_IDLE);
}
static void test_no_probe_refuses_to_start(void)
{
    ready();
    probe_on(60);
    mock_sm_set_food_probe(false, NAN);
    press(BUTTON_START);
    ticks(50);
    TEST_ASSERT_EQUAL_INT(STATE_IDLE, state_machine_get_state());
    TEST_ASSERT_EQUAL_STRING("PLUG IN THE PROBE", mock_sm_get_last_display_message());
}
static void test_wrong_or_too_hot_probe(void)
{
    extern void mock_sm_set_food_fault(const char *w);
    ready();
    probe_on(60);
    mock_sm_set_food_probe(false, NAN);
    mock_sm_set_food_fault("WRONG OR BROKEN PROBE");
    press(BUTTON_START);
    ticks(50);
    TEST_ASSERT_EQUAL_INT(STATE_IDLE, state_machine_get_state());
    TEST_ASSERT_EQUAL_STRING("WRONG OR BROKEN PROBE", mock_sm_get_last_display_message());
    mock_sm_set_food_fault(NULL);
    ready();
    probe_on(60);
    press(BUTTON_START);
    cook(6000);
    for (int i = 0; i < 1000 && mock_sm_get_power_level() == 0u; i++) cook(1); /* between two slow bursts */
    TEST_ASSERT_TRUE(mock_sm_get_power_level() > 0u);
    mock_sm_set_food_probe(true, 251.0f);
    ticks(5);
    TEST_ASSERT_EQUAL_STRING("PROBE TOO HOT", mock_sm_get_last_display_message());
    TEST_ASSERT_EQUAL_UINT32(0, mock_sm_get_power_level());
}
/* The probe reads 2 C low, or water boils below the target: the timer must still start and end the cook. */
static void test_timer_ends_though_target_is_never_reached(void)
{
    ready();
    back(2);
    knob(1);
    back(3);
    knob(1);
    TEST_ASSERT_EQUAL_STRING("CONTROL: PROBE", mock_sm_get_last_display_message());
    mock_sm_set_food_probe(true, 23.0f);
    press(BUTTON_START);
    int k = 0;
    while (k < 360000 && state_machine_get_state() != STATE_COOLDOWN && state_machine_get_state() != STATE_IDLE) {
        mock_sm_set_food_probe(true, s_pan.t_water - 2.0f);
        tick();
        k++;
    }
    printf("probe 2 C low, 1 min timer: ended after %.0f min\n", k / 6000.0);
    TEST_ASSERT_TRUE(k > 6000 && k < 180000);
    TEST_ASSERT_EQUAL_INT(FAULT_NONE, state_machine_get_fault());
}
/* In KEEP WARM the knob sets the keep-warm temperature; going back to cooking takes STOP and START. */
static void test_knob_in_keep_warm_does_not_reheat(void)
{
    set_timer(1, COOK_END_KEEP_WARM);
    start_and_reach();
    ticks(120000);
    knob(2);
    TEST_ASSERT_EQUAL_STRING("SET 65 C", mock_sm_get_last_display_message());
    knob(-5);
    TEST_ASSERT_EQUAL_STRING("SET 60 C", mock_sm_get_last_display_message());
    ticks(60000);
    TEST_ASSERT_TRUE(s_pan.t_water < 72.0f);
    TEST_ASSERT_EQUAL_STRING("KEEP WARM", mock_sm_get_last_display_message());
    TEST_ASSERT_EQUAL_FLOAT(100.0f, sm_get_context()->target_temperature);
}
/* Back in READY after a cook that ended in KEEP WARM, the knob sets the next cook's temperature again. */
static void test_knob_after_keep_warm_sets_the_next_cook(void)
{
    set_timer(1, COOK_END_KEEP_WARM);
    start_and_reach();
    ticks(120000);
    mock_sm_set_heatsink_temperature(25.0f);
    press(BUTTON_STOP);
    ticks(1000);
    TEST_ASSERT_EQUAL_INT(STATE_IDLE, state_machine_get_state());
    knob(-10);
    TEST_ASSERT_EQUAL_STRING("SET 90 C", mock_sm_get_last_display_message());
    TEST_ASSERT_EQUAL_FLOAT(90.0f, sm_get_context()->target_temperature);
}
/* Memories: kept in READY, loaded in READY, out of reach while heating. */
static void test_memory_in_the_cooker(void)
{
    ready();
    knob(-15);
    back(1);
    knob(3);
    back(4);
    knob(1);
    TEST_ASSERT_EQUAL_STRING("M1 EMPTY: HOLD BACK", mock_sm_get_last_display_message());
    mock_sm_press_button(BUTTON_BACK);
    ticks(200);
    mock_sm_release_button(BUTTON_BACK);
    ticks(5);
    TEST_ASSERT_EQUAL_STRING("M1 SAVED, TIMER ON", mock_sm_get_last_display_message());
    ready();
    knob(-1);
    back(5);
    knob(1);
    TEST_ASSERT_EQUAL_STRING("M1 85C 3 MIN", mock_sm_get_last_display_message());
    back(1);
    TEST_ASSERT_EQUAL_FLOAT(85.0f, sm_get_context()->target_temperature);
    TEST_ASSERT_EQUAL_UINT32(180000u, sm_get_context()->timer_set_ms);
    TEST_ASSERT_EQUAL_INT(STATE_IDLE, state_machine_get_state()); /* loading never starts heating */
    TEST_ASSERT_EQUAL_UINT32(0, mock_sm_get_power_level());
    start_and_reach();
    back(6);
    TEST_ASSERT_EQUAL_STRING("SET 85 C", mock_sm_get_last_display_message());
}
/* Clicks made while nobody reads the knob are dropped, not applied later. */
static void test_clicks_during_cooldown_are_dropped(void)
{
    ready();
    knob(-50);
    press(BUTTON_START);
    ticks(500);
    mock_sm_set_heatsink_temperature(60.0f);
    press(BUTTON_STOP);
    ticks(100);
    TEST_ASSERT_EQUAL_INT(STATE_COOLDOWN, state_machine_get_state());
    mock_sm_queue_knob_up(10);
    mock_sm_set_heatsink_temperature(25.0f);
    ticks(300);
    TEST_ASSERT_EQUAL_INT(STATE_IDLE, state_machine_get_state());
    TEST_ASSERT_EQUAL_FLOAT(50.0f, sm_get_context()->target_temperature);
}
/* Preheating ends at the same pan temperature whether the pan or the probe is in charge. */
static void test_probe_does_not_stretch_preheat(void)
{
    int took[2];
    for (int probe = 0; probe < 2; probe++) {
        ready();
        s_pan.water_kg = 4.0f;
        s_pan.stage_w = 650.0f;
        if (probe) probe_on(60);
        else knob(-40);
        press(BUTTON_START);
        int k = 0;
        while (k < 100000 && state_machine_get_state() != STATE_HEATING) { cook(1); k++; }
        took[probe] = k;
    }
    printf("4 kg at 650 W, 60 C: at temperature after %d s by the pan, %d s by the probe\n", took[0] / 100, took[1] / 100);
    TEST_ASSERT_TRUE(took[1] < 60000 && took[1] < took[0] + 6000);
}
static void test_probe_lifted_out_is_caught_before_boiling(void)
{
    ready();
    s_pan.water_kg = 2.0f;
    probe_on(60);
    press(BUTTON_START);
    cook(180000);
    TEST_ASSERT_EQUAL_INT(STATE_HEATING, state_machine_get_state());
    s_probe_in = false;
    int k = 0;
    while (k < 60000 && state_machine_get_state() == STATE_HEATING) { cook(1); k++; }
    ticks(300);
    printf("probe lifted out: stopped after %.1f min, water %.0f C\n", k / 6000.0, (double)s_pan.t_water);
    TEST_ASSERT_TRUE(k < 20000 && s_pan.t_water < 65.0f);
}
/* It falls out while holding, or on the way up, and reads the air from then on: cold, warm over the pot, or just under the target. This
 * sensor reads the pan up to 17 C low, so the water still gets warmer; before 2026-12-29 it went to 100. */
static void test_a_fallen_probe_never_boils_the_food(void)
{
    static const float AIR[] = {25.0f, 45.0f, 55.0f, 59.4f}, LAG[] = {8.0f, 200.0f};
    float worst[2] = {0.0f, 0.0f};
    for (int k = 0; k < 16; k++) {
        const bool up = k & 8;
        ready();
        s_pan.stage_w = 1800.0f;
        probe_on(60);
        press(BUTTON_START);
        if (up) while (s_pan.t_water < 45.0f) cook(1);
        else cook(120000);
        const float air = fminf(AIR[k & 3], up ? 44.4f - 2.0f * (float)(k & 3) : 60.0f);
        for (int n = 0; n < 90000; n++) {
            s_probe_c += (air - s_probe_c) * 0.01f / LAG[k >> 2 & 1];
            mock_sm_set_food_probe(true, s_probe_c);
            tick();
            worst[up] = fmaxf(worst[up], s_pan.t_water);
        }
    }
    printf("fallen probe, target 60 C: water at most %.1f C from a hold, %.1f on the way up\n", (double)worst[0], (double)worst[1]);
    TEST_ASSERT_TRUE(worst[0] < 73.0f && worst[1] < 76.0f);
}
/* Down for two minutes and near enough not to stop: asked once with a beep, then every minute. */
static void test_the_probe_is_asked_about(void)
{
    extern uint32_t mock_sm_get_buzzer_beeps(void);
    ready();
    probe_on(60);
    press(BUTTON_START);
    cook(120000);
    const int beeps = (int)mock_sm_get_buzzer_beeps();
    int n = 0;
    for (; n < 20000 && strcmp(mock_sm_get_last_display_message(), "IS THE PROBE IN?"); n++) {
        s_probe_c = 54.0f;
        mock_sm_set_food_probe(true, s_probe_c);
        tick();
    }
    TEST_ASSERT_TRUE(n > 11000 && n < 13000 && (int)mock_sm_get_buzzer_beeps() == beeps + 1);
    TEST_ASSERT_EQUAL_INT(STATE_HEATING, state_machine_get_state());
    for (n = 0; n < 1000; n++) { mock_sm_set_food_probe(true, 54.0f); tick(); }
    TEST_ASSERT_EQUAL_STRING("FOOD, HEATING", mock_sm_get_last_display_message()); /* it goes again, and comes back */
    for (n = 0; n < 6000 && strcmp(mock_sm_get_last_display_message(), "IS THE PROBE IN?"); n++) { mock_sm_set_food_probe(true, 54.0f); tick(); }
    TEST_ASSERT_TRUE(n < 6000 && (int)mock_sm_get_buzzer_beeps() == beeps + 1);
}
static void test_probe_left_on_the_counter_stops(void)
{
    ready();
    s_probe_in = false;
    probe_on(60);
    press(BUTTON_START);
    int k = 0;
    while (k < 120000 && state_machine_get_state() != STATE_COOLDOWN && state_machine_get_state() != STATE_IDLE) { cook(1); k++; }
    printf("probe on the counter: stopped after %.0f min, water %.0f C\n", k / 6000.0, (double)s_pan.t_water);
    TEST_ASSERT_TRUE(k > 100 && k < 90000);
}

void setUp(void) {}
void tearDown(void) {}
#if CONFIG_TEMPER_BENCH_SPRUNG_MAX_C
/* The sprung sensor C1 fitted: hotter than boiling water. The pan's own temperature is judged, not the reading. */
static void hot_start(float target, float oil_kg, float stage_w, float tau_s, float pan_j_k)
{
    power_up(0.0f, stage_w, 0.0f, pan_j_k);
    s_pan.oil_kg = oil_kg;
    s_pan.t_oil = s_pan.t_under = 25.0f;
    s_pan.sprung_tau_s = tau_s;
    ticks(50);
    press(BUTTON_BACK);
    mock_sm_set_arm(POWER_ARM_READY, false);
    ticks(200);
    state_machine_set_target_temp(target);
    TEST_ASSERT_EQUAL_FLOAT(target, sm_get_context()->target_temperature);
    press(BUTTON_START);
}

static void test_hot_oil_and_empty_pans(void)
{
    const float target[] = {150.0f, 200.0f, 230.0f, 240.0f, 250.0f};
    for (int k = 0; k < 5 && target[k] <= (float)CONFIG_TEMPER_BENCH_SPRUNG_MAX_C; k++) {
        float over = -99.0f, lo = 999.0f, hi = -999.0f;
        for (int i = 0; i < 16; i++) {
            hot_start(target[k], (i & 1) ? 1.0f : 0.0f, (i & 2) ? 1750.0f : 650.0f, (i & 4) ? 1.1f : 0.4f, (i & 8) ? 1600.0f : 800.0f);
            for (uint32_t t0 = s_clock; state_machine_get_state() != STATE_HEATING && s_clock - t0 < COOK_MAX_PREHEAT_MS;) tick();
            if (state_machine_get_state() != STATE_HEATING) printf("target %.0f, case %d: state %d, pan %.1f, read %.1f\n", (double)target[k], i, (int)state_machine_get_state(), (double)s_pan.t_pan, (double)s_pan.t_read);
            ticks(60000); /* ten more minutes */
            TEST_ASSERT_EQUAL_INT(FAULT_NONE, state_machine_get_fault());
            TEST_ASSERT_EQUAL_INT(STATE_HEATING, state_machine_get_state());
            over = fmaxf(over, s_pan.peak_c - target[k]);
            for (int n = 0; n < 30000; n++) { /* five minutes of holding */
                tick();
                lo = fminf(lo, s_pan.t_pan - target[k]);
                hi = fmaxf(hi, s_pan.t_pan - target[k]);
            }
        }
        printf("target %.0f C: pan at most %+.1f K on the way, held %+.1f to %+.1f K\n", (double)target[k], (double)over, (double)lo, (double)hi);
        TEST_ASSERT_TRUE(over <= 10.0f);
        TEST_ASSERT_TRUE(target[k] > 230.0f || (lo >= -5.0f && hi <= 5.0f));
    }
}

/* The probe falls out of 60 C food into 50 C air, and the target is turned down to 50 and up again: it is still down, and the food may not be
 * cooked on the air's reading. Before 2026-12-29: 82 C (1 kg). */
static void test_target_down_and_up_with_the_probe_out(void)
{
    float most = 0.0f;
    for (int k = 0; k < 2; k++) {
        ready();
        s_pan.water_kg = 1.0f + (float)k;
        s_pan.stage_w = 1800.0f;
        s_pan.sprung_tau_s = 1.1f;
        probe_on(60);
        press(BUTTON_START);
        for (int i = 0; i < 720000 && !sm_get_context()->probe.reached; i++) cook(1);
        cook(30000);
        for (int n = 0; n < 99000; n++) {
            s_probe_c += (50.0f - s_probe_c) * 0.01f / 8.0f;
            mock_sm_set_food_probe(true, s_probe_c);
            if (n == 6000) sm_get_context()->target_temperature = 50.0f;
            if (n == 9000) sm_get_context()->target_temperature = 60.0f;
            tick();
            most = fmaxf(most, s_pan.t_water);
        }
    }
    printf("probe out, target 60, 50, 60: water at most %.1f C\n", (double)most);
    TEST_ASSERT_TRUE(most < 63.0f);
}

/* Rim bead or sensor at the cap still ends the power, 10 K wide, and nothing above 250 C is ever allowed. */
static void test_hot_limits(void)
{
    TEST_ASSERT_TRUE(COOK_MAX_TARGET_C <= MAX_TEMP && COOK_PAN_CAP_C <= 250.0f);
    TEST_ASSERT_EQUAL_FLOAT(fminf((float)CONFIG_TEMPER_BENCH_SPRUNG_MAX_C + 30.0f, 250.0f), COOK_PAN_CAP_C);
    TEST_ASSERT_EQUAL_INT(0, pan_cap_evaluate(COOK_PAN_CAP_C, true, 25.0f, true).cap_pct);
    TEST_ASSERT_EQUAL_INT(0, pan_cap_evaluate(25.0f, true, COOK_PAN_CAP_C, true).cap_pct);
    TEST_ASSERT_EQUAL_FLOAT(105.0f, COIL_FW_TRIP_C);
}

int main(void)
{
    UnityBegin("test_bench_cooker.c, hot");
    RUN_TEST(test_a_line_pause_goes_unnoticed);
    RUN_TEST(test_fault_names_the_plug);
    RUN_TEST(test_the_24v_is_named_late);
    RUN_TEST(test_warm_air_is_said);
    RUN_TEST(test_target_down_and_up_with_the_probe_out);
    RUN_TEST(test_hot_limits);
    RUN_TEST(test_hot_oil_and_empty_pans);
    RUN_TEST(test_stop_beats_start);
    RUN_TEST(test_fan_return_does_not_restart);
    return UnityEnd();
}
#else
int main(void)
{
    UnityBegin("test_bench_cooker.c");
    RUN_TEST(test_a_line_pause_goes_unnoticed);
    RUN_TEST(test_fault_names_the_plug);
    RUN_TEST(test_the_24v_is_named_late);
    RUN_TEST(test_warm_air_is_said);
    RUN_TEST(test_one_press_boils_water);
    RUN_TEST(test_dry_pan_stays_below_220);
    RUN_TEST(test_arming_without_heating);
    RUN_TEST(test_stop_tap_cancels);
    RUN_TEST(test_stop_beats_start);
    RUN_TEST(test_fan_return_does_not_restart);
    RUN_TEST(test_waits_for_mains);
    RUN_TEST(test_held_start_does_nothing);
    RUN_TEST(test_limits);
    RUN_TEST(test_arming_press_does_not_open_the_menu);
    RUN_TEST(test_menu_shows_and_goes);
    RUN_TEST(test_knob_stops_at_the_bench_limit);
    RUN_TEST(test_timer_starts_at_temperature_and_stops);
    RUN_TEST(test_timer_is_full_again_next_time);
    RUN_TEST(test_timer_keep_warm);
    RUN_TEST(test_keep_warm_never_raises);
    RUN_TEST(test_timer_continue_and_repeat);
    RUN_TEST(test_speed_limits_power);
    RUN_TEST(test_probe_holds_the_water);
    RUN_TEST(test_timer_waits_for_the_probe);
    RUN_TEST(test_probe_pulled_out_stops);
    RUN_TEST(test_no_probe_refuses_to_start);
    RUN_TEST(test_wrong_or_too_hot_probe);
    RUN_TEST(test_probe_left_on_the_counter_stops);
    RUN_TEST(test_timer_ends_though_target_is_never_reached);
    RUN_TEST(test_knob_in_keep_warm_does_not_reheat);
    RUN_TEST(test_knob_after_keep_warm_sets_the_next_cook);
    RUN_TEST(test_memory_in_the_cooker);
    RUN_TEST(test_clicks_during_cooldown_are_dropped);
    RUN_TEST(test_probe_does_not_stretch_preheat);
    RUN_TEST(test_probe_lifted_out_is_caught_before_boiling);
    RUN_TEST(test_a_fallen_probe_never_boils_the_food);
    RUN_TEST(test_the_probe_is_asked_about);
    return UnityEnd();
}
#endif
