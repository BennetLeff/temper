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
#include "../main/power_arm.h"
#include "../components/control/thermal_mgmt.h"
#include "water_pan_sim.h"
#include <stdio.h>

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
static bool s_stage_valid = true;

bool read_stage_power(pan_stage_power_t *out)
{
    out->p_inv_w = s_stage_w;
    out->valid = s_stage_valid;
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
    s_rim = s_pan.t_read + 5.0f;
    s_hold_t = s_pan.t_read;
    run_ms(10u, hold, &s_clock);
}

static void ticks(int n) { while (n-- > 0) tick(); }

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

/* One press boils 1 to 2 kg at the lowest and highest expected power, both pans, both sensor gaps. */
static void test_one_press_boils_water(void)
{
    const float kg[] = {1.0f, 2.0f}, stage[] = {650.0f, 1000.0f}, gap[] = {0.0f, 0.5f}, pan[] = {580.0f, 1000.0f};
    float slowest = 0.0f;
    for (int i = 0; i < 16; i++) {
        power_up(kg[i & 1], stage[(i >> 1) & 1], gap[(i >> 2) & 1], pan[(i >> 3) & 1]);
        one_press_start();
        uint32_t t0 = s_clock;
        while (s_pan.t_water < 99.5f && s_clock - t0 < COOK_MAX_PREHEAT_MS) tick();
        TEST_ASSERT_TRUE(s_pan.t_water >= 99.5f);
        slowest = fmaxf(slowest, (float)(s_clock - t0) / 1000.0f);
        ticks(30000); /* five more minutes at the boil */
        TEST_ASSERT_EQUAL_INT(FAULT_NONE, state_machine_get_fault());
        TEST_ASSERT_EQUAL_INT(STATE_HEATING, state_machine_get_state());
        TEST_ASSERT_TRUE(s_pan.t_pan > 100.0f);
    }
    printf("slowest boil %.0f min\n", (double)slowest / 60.0);
}

/* Boiled dry, or started empty: the 100 C target holds the pan without help. 220 C leaves margin to 250 C. */
static void test_dry_pan_stays_below_220(void)
{
    const float kg[] = {0.0f, 0.3f}, stage[] = {650.0f, 1000.0f}, gap[] = {0.0f, 0.5f}, pan[] = {580.0f, 1000.0f};
    float worst = 0.0f;
    for (int i = 0; i < 16; i++) {
        power_up(kg[i & 1], stage[(i >> 1) & 1], gap[(i >> 2) & 1], pan[(i >> 3) & 1]);
        one_press_start();
        ticks(270000); /* 45 min */
        TEST_ASSERT_TRUE(s_pan.water_kg <= 0.0f);
        worst = fmaxf(worst, s_pan.peak_c);
    }
    printf("hottest dry pan %.0f C\n", (double)worst);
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

/* With the mains off it waits and says so, then one press still works. */
static void test_waits_for_mains(void)
{
    power_up(1.0f, 1000.0f, 0.0f, 1000.0f);
    mock_sm_set_arm(POWER_ARM_WAITING, true);
    mock_sm_set_arm_reason("MAINS OFF OR POWER BOARD FAULT");
    ticks(6000);
    TEST_ASSERT_EQUAL_INT(STATE_INIT, state_machine_get_state());
    TEST_ASSERT_EQUAL_STRING("MAINS OFF OR POWER BOARD FAULT", mock_sm_get_last_display_message());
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

void setUp(void) {}
void tearDown(void) {}
int main(void)
{
    UnityBegin("test_bench_cooker.c");
    RUN_TEST(test_one_press_boils_water);
    RUN_TEST(test_dry_pan_stays_below_220);
    RUN_TEST(test_arming_without_heating);
    RUN_TEST(test_stop_tap_cancels);
    RUN_TEST(test_stop_beats_start);
    RUN_TEST(test_fan_return_does_not_restart);
    RUN_TEST(test_waits_for_mains);
    RUN_TEST(test_held_start_does_nothing);
    RUN_TEST(test_limits);
    return UnityEnd();
}
