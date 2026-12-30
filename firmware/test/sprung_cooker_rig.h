/* The bench cooker with the sprung sensor's limit, on the ring pan: the real state machine and loop, driven every 10 ms. */
#ifndef SPRUNG_COOKER_RIG_H
#define SPRUNG_COOKER_RIG_H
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
#include "ring_pan_sim.h"

extern void mock_sm_reset(void);
extern void mock_soak_nvs_put(uint32_t v);
extern void mock_sm_advance_time(uint32_t ms);
extern void mock_sm_set_pan_status(int status);
extern uint32_t mock_sm_get_power_level(void);
extern void mock_sm_press_button(button_id_t button);
extern void mock_sm_release_button(button_id_t button);
extern void mock_sm_set_arm(int state, bool grants);
extern void mock_sm_set_rim_temperature(float temp_c, bool valid);
extern void mock_sm_set_rim_cold_or_open(void);
extern const char *mock_sm_get_last_display_message(void);

static rtd_sample_t s_smp;
static bool s_have;
static float s_rim, s_stage_w;
static ring_pan_t P;
static uint32_t s_ms;
static float s_meter = 1.0f; /* the stage's measured power, times this */
static bool s_lies;          /* a stage stuck on (P.stuck_w): its reading shows what was asked for */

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
    *mv = roundf(fminf(v, clip) + 1.5f * rp_gauss(&P)); /* whole millivolts, 1.5 mV of noise */
    return true;
}
static bool rim_read_rail(void *ctx, float *mv) { (void)ctx; *mv = 3300.0f; return true; }
static const rim_ntc_hal_t s_rim_hal = {.read_node_mv = rim_read_node, .read_v3v3_mv = rim_read_rail, .ctx = NULL};
const rim_ntc_hal_t *rim_ntc_board_hal(void) { return &s_rim_hal; }
bool read_stage_power(pan_stage_power_t *out) { out->p_inv_w = s_stage_w * s_meter; out->valid = true; return true; }

static void reading(void)
{
    float c;
    if (!ring_pan_read(&P, &c)) return; /* missed: the last one stays, and is not new */
    s_smp.t_c = c;
    s_smp.r_ohm = 100.0f * (1.0f + 3.9083e-3f * c - 5.775e-7f * c * c);
    s_smp.code = (uint16_t)lroundf(s_smp.r_ohm / 430.0f * 32768.0f);
    s_smp.spi_ok = true;
    s_smp.fault_status = 0u;
    s_smp.seq++;
    s_have = true;
}

static void tick(void) /* 10 ms */
{
    mock_sm_advance_time(10u);
    s_ms += 10u;
    if (s_ms % 20u == 0u) {
        ring_pan_step(&P, (float)mock_sm_get_power_level());
        reading();
    }
    s_stage_w = s_lies && P.stuck_w > 0.0f ? 18.0f * (float)mock_sm_get_power_level() : P.p_w;
    s_rim = P.t_bead + P.bead_err_k;
    /* the same bead, as main's cap reads it: nothing below about 70 C */
    if (s_rim > 70.0f) mock_sm_set_rim_temperature(s_rim, true);
    else mock_sm_set_rim_cold_or_open();
    state_machine_update();
}
static void run_s(float s) { for (int n = (int)(s * 100.0f); n > 0; n--) tick(); }
/* One click of the knob, one press of BACK: the answer to the question over 230 C (cook_ask.h). */
static void click_knob(button_id_t b) { mock_sm_press_button(b); tick(); mock_sm_release_button(b); run_s(0.4f); }
static void press_back(void) { mock_sm_press_button(BUTTON_BACK); run_s(0.2f); mock_sm_release_button(BUTTON_BACK); run_s(0.3f); }
static void answer(void) { click_knob(BUTTON_TEMP_DOWN); press_back(); }
static bool it_asks(void)
{
    const char *m = mock_sm_get_last_display_message();
    return !strcmp(m, "ANYBODY THERE?") || !strcmp(m, "TURN KNOB, THEN BACK");
}

/* Power-up with this pan at t0; armed, in READY. The caller has filled in P after ring_pan_init(). */
static void rig_power_up(void)
{
    mock_sm_reset();
    mock_soak_nvs_put(PSS_TOKEN_OFF_S); /* off for 15 minutes before */
    memset(&s_smp, 0, sizeof s_smp);
    s_ms = 0u;
    P.missed = 200.0f;
    P.odd = 100.0f;
    mock_sm_advance_time(1000u);
    s_rim = P.t_bead + P.bead_err_k;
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
}
static void rig_new(int kind, float oil_kg, float water_kg)
{
    ring_pan_init(&P, &RP_KIND[kind], 25.0f);
    P.oil_kg = oil_kg;
    P.water_kg = water_kg;
}
static bool heating_state(void) { return state_machine_get_state() == STATE_PREHEAT || state_machine_get_state() == STATE_HEATING; }
#endif
