/* The bench cooker with the flat sensor on either of two pan models: ring_pan_sim.h, or the independent plate_pan_sim.h. The real
 * state machine, loop and guard, driven every 10 ms. */
#ifndef DRY_PAN_RIG_H
#define DRY_PAN_RIG_H
#include <math.h>
#include <stdio.h>
#include <string.h>
#include "unity/unity.h"
#include "../main/pan_control.h"
#include "../main/power_arm.h"
#include "../main/state_handlers.h"
#include "../main/state_machine.h"
#include "../components/control/thermal_mgmt.h"
#include "../components/sensors/include/rim_ntc.h"
#include "../components/sensors/include/rtd_service.h"
#include "plate_pan_sim.h"
#include "ring_pan_sim.h"

extern void mock_sm_reset(void);
extern void mock_sm_advance_time(uint32_t ms);
extern void mock_sm_set_pan_status(int status);
extern uint32_t mock_sm_get_power_level(void);
extern void mock_sm_press_button(button_id_t button);
extern void mock_sm_release_button(button_id_t button);
extern void mock_sm_set_arm(int state, bool grants);
extern void mock_sm_set_rim_temperature(float temp_c, bool valid);
extern void mock_sm_set_rim_cold_or_open(void);
extern const char *mock_sm_get_last_display_message(void);
extern uint32_t mock_sm_get_buzzer_beeps(void);
extern void mock_soak_nvs_put(uint32_t v);
extern void mock_soak_nvs_erase(void);

static bool PLATE; /* which model */
static ring_pan_t R;
static ring_pan_kind_t RK;
static plate_pan_t Q;
static rtd_sample_t s_smp;
static bool s_have;
static float s_rim, s_stage_w, s_bead_err;
static float s_read_off;        /* added to every reading, K: rig_pan() clears it */
static bool s_no_power;         /* the stage gives no estimate */
static float s_meter, s_wall;   /* the stage's estimate, and the wall's, times these; s_wall 0: no wall sensor */
static uint32_t s_ms, s_tick_ms;
static int s_sub;

static float pan_mid(void) { return PLATE ? (float)Q.tp[0] : R.t[0]; }
static float pan_ring(void) { return PLATE ? (float)mp_hottest(&Q) : ring_pan_hottest(&R); }
static float peak_mid(void) { return PLATE ? (float)Q.peak_mid : R.peak_mid; }
static float peak_ring(void) { return PLATE ? (float)Q.peak_ring : R.peak_ring; }
static float water_kg(void) { return PLATE ? (float)Q.water_kg : R.water_kg; }
static float bulk_c(void) { return PLATE ? (float)Q.t_bulk : R.t_bulk; }
static float drawn_w(void) { return PLATE ? (float)Q.p_w : R.p_w; }
static void clear_peaks(void) { Q.peak_mid = Q.peak_ring = pan_ring(); R.peak_mid = R.peak_ring = pan_ring(); }
static void set_water(float kg) { Q.water_kg = kg; R.water_kg = kg; }
static void set_bulk(float c) { Q.t_bulk = c; R.t_bulk = c; }
static void set_stage(float w) { Q.stage_w = w; R.stage_w = w; }
static void set_food(bool on)
{
    ring_pan_food(&R);
    Q.food_c = R.food_c;
    Q.t_food = R.t_food;
    if (!on) Q.food_c = R.food_c = 0.0f;
}
static void set_pan_c(float c)
{
    for (int i = 0; i < MP_NR; i++) Q.tp[i] = c;
    for (int i = 0; i < MP_NW; i++) Q.tw[i] = c;
    for (int i = 0; i < RP_N; i++) R.t[i] = c;
}
static void set_glass_c(float c)
{
    for (int z = 0; z < MP_GZ; z++) for (int j = 0; j < MP_GR; j++) Q.tg[z][j] = c;
    Q.ts = Q.tbead = c;
    R.t_bead = R.t_flat = R.t_cap = R.t_el = c;
}

/* gap mm: at the sensor. h_c: the sensor's contact, W/m2K (the ring model has the study's, about 1000). */
static void rig_pan(const plate_kind_t *k, float water, float oil, float gap_mm, float h_c, float eta, float stage_w, uint32_t seed)
{
    RK = (ring_pan_kind_t){k->name, (float)k->R, (float)(k->k * k->th), (float)(k->rhoc * k->th), (float)k->eps, (float)k->wall_h, (float)(k->rhoc * k->wall_th)};
    ring_pan_init(&R, &RK, 25.0f);
    R.sensor = RP_FLAT;
    R.flat_gap_mm = gap_mm;
    R.gap_mm = fminf(gap_mm, 0.5f);
    R.bead_err_k = 0.0f;
    R.coil_tau_s = 300.0f;
    R.eta = eta;
    R.stage_w = stage_w;
    R.water_kg = water;
    R.oil_kg = oil;
    R.missed = 200.0f;
    R.odd = 100.0f;
    R.rng = seed;
    plate_pan_init(&Q, k, 25.0);
    Q.gap_mm = gap_mm;
    Q.h_c = h_c;
    Q.eta = eta;
    Q.stage_w = stage_w;
    Q.water_kg = water;
    Q.oil_kg = oil;
    Q.rng = seed;
    plate_pan_profile(&Q);
    s_read_off = 0.0f;
    s_no_power = false;
    s_meter = 1.0f;
    s_wall = 0.0f;
    s_bead_err = seed & 1u ? 5.0f : -5.0f;
    s_tick_ms = 10u;
    s_sub = 0;
}

bool rtd_service_latest_sample(rtd_sample_t *out)
{
    if (!s_have || out == NULL) return false;
    *out = s_smp;
    return true;
}
bool rtd_service_is_ready(void) { return s_have; }
bool rtd_service_fault_status_clean(void) { return true; }
static bool rim_read_node(void *ctx, rim_atten_t atten, float *mv)
{
    (void)ctx;
    const float r = rim_ntc_c_to_r(s_rim), v = 3300.0f * r / (r + 1000.0f);
    const float clip = atten == RIM_ATTEN_0 ? 950.0f : (atten == RIM_ATTEN_2 ? 1700.0f : 3100.0f);
    *mv = roundf(fminf(v, clip) + 1.5f * rp_gauss(&R));
    return true;
}
static bool rim_read_rail(void *ctx, float *mv) { (void)ctx; *mv = 3300.0f; return true; }
static const rim_ntc_hal_t s_rim_hal = {.read_node_mv = rim_read_node, .read_v3v3_mv = rim_read_rail, .ctx = NULL};
const rim_ntc_hal_t *rim_ntc_board_hal(void) { return &s_rim_hal; }
bool read_stage_power(pan_stage_power_t *out)
{
    if (s_no_power) {
        *out = (pan_stage_power_t){0};
        return false;
    }
    *out = (pan_stage_power_t){.valid = true, .p_inv_w = s_stage_w * s_meter, .wall_w = s_stage_w * s_wall};
    return true;
}

static void reading(void)
{
    float c;
    if (PLATE) {
        c = (float)plate_pan_read(&Q);
        if (mp_rand(&Q) * 300.0 < 1.0) return;
    } else if (!ring_pan_read(&R, &c)) return; /* missed: the last one stays, and is not new */
    c += s_read_off;
    s_smp.t_c = c;
    s_smp.r_ohm = 100.0f * (1.0f + 3.9083e-3f * c - 5.775e-7f * c * c);
    s_smp.code = (uint16_t)lroundf(s_smp.r_ohm / 430.0f * 32768.0f);
    s_smp.spi_ok = true;
    s_smp.fault_status = 0u;
    s_smp.seq++;
    s_have = true;
}
static void pan_step(float pct)
{
    for (uint32_t n = s_tick_ms / 10u; n > 0u; n--) { /* 20 ms each */
        if (PLATE) plate_pan_step(&Q, (double)pct, 0.02);
        else ring_pan_step(&R, pct);
        if (water_kg() > 0.0f && water_kg() < 0.002f) set_water(0.0f); /* the models' step is unstable with less: they never got dry */
    }
    reading();
}
static void tick(void)
{
    mock_sm_advance_time(s_tick_ms);
    s_ms += s_tick_ms;
    if (++s_sub >= 2) {
        s_sub = 0;
        pan_step((float)mock_sm_get_power_level());
    }
    s_stage_w = drawn_w();
    s_rim = (PLATE ? (float)Q.tbead : R.t_bead) + s_bead_err;
    if (s_rim > 70.0f) mock_sm_set_rim_temperature(s_rim, true);
    else mock_sm_set_rim_cold_or_open();
    state_machine_update();
}
static void run_s(float s) { for (int n = (int)(s * 1000.0f / (float)s_tick_ms + 0.5f); n > 0; n--) tick(); }
static bool heating_state(void) { return state_machine_get_state() == STATE_PREHEAT || state_machine_get_state() == STATE_HEATING; }

/* Power-up, armed, in READY. rested: off for 15 minutes before (the memory says so). */
static void rig_power_up(bool rested)
{
    mock_sm_reset();
    if (rested) mock_soak_nvs_put(PSS_TOKEN_OFF_S);
    else mock_soak_nvs_erase();
    memset(&s_smp, 0, sizeof s_smp);
    s_have = false;
    s_ms = 0u;
    mock_sm_advance_time(1000u);
    s_rim = (PLATE ? (float)Q.tbead : R.t_bead) + s_bead_err;
    while (!s_have || s_smp.seq == 0u) reading();
    state_machine_init();
    mock_sm_set_pan_status(1);
    mock_sm_set_arm(POWER_ARM_NEEDS_RESET, true);
    run_s(0.5f);
    mock_sm_press_button(BUTTON_BACK);
    run_s(0.1f);
    mock_sm_release_button(BUTTON_BACK);
    mock_sm_set_arm(POWER_ARM_READY, false);
    run_s(2.0f);
    TEST_ASSERT_EQUAL_INT(STATE_IDLE, state_machine_get_state());
}
static void rig_start(float target)
{
    state_machine_set_target_temp(target);
    TEST_ASSERT_EQUAL_FLOAT(target, sm_get_context()->target_temperature);
    mock_sm_press_button(BUTTON_START);
    run_s(0.1f);
    mock_sm_release_button(BUTTON_START);
    for (int i = 0; i < 20 && !heating_state(); i++) tick(); /* a slow tick needs a few more */
}
static void rig_stop(void)
{
    mock_sm_press_button(BUTTON_STOP);
    run_s(0.3f);
    mock_sm_release_button(BUTTON_STOP);
    for (int s = 0; s < 600 && state_machine_get_state() != STATE_IDLE; s++) run_s(1.0f);
}
#endif
