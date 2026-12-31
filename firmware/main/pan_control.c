/**
 * @file pan_control.c
 * @brief Runtime adapter for the sensor-r3 C1 pan-temperature loop (see header).
 */

#include "pan_control.h"

#include <math.h>
#include <stddef.h>

#include "current_sense_check.h"
#include "hs_ntc.h"
#include "pan_cold_soak.h"
#include "pan_soak_store.h"
#include "pan_leak_check.h"
#include "pan_rim_limit.h"
#include "pan_supervisor.h"
#include "pan_temp_loop.h"
#include "power_arm.h"
#include "rim_ntc.h"
#include "slow_burst.h"
#include "rtd_service.h"
#include "state_machine.h"
#include "state_handlers.h"
#include "../components/control/bench_cooker.h"
#if CONFIG_TEMPER_BENCH_SPRUNG_MAX_C
#include "../components/control/thermal_mgmt.h"
#include "pan_boil_budget.h"
static pan_heat_watch_t s_watch;    /* a reading that does not follow the heat */
static pan_bead_check_t s_bead;     /* the bead warms up, but the reading does not: contact is fading */
static pan_boil_budget_t s_boil;    /* how much water can be left: the reading does not tell */
static uint32_t s_proof_ticks;       /* since it was */
static pan_sensor_proof_t s_proof;  /* is it the fast sensor, touching the pan? Anew in every cook */
#endif

#if COOK_DRY_GUARD
static pan_dry_guard_t s_dry;       /* is anything in the pan? */
const pan_dry_guard_t *pan_control_dry_guard(void) { return &s_dry; }
#endif

#if CONFIG_TEMPER_BENCH_PREHEAT_BY_PROGRESS
static bool s_hold_off;
void pan_control_hold_off(bool off) { s_hold_off = off; }
#endif

#define SOFT_ZERO_K 2.0f /* this near its setting the loop's 0 may wait a few seconds at the least power (slow_burst.h) */

extern uint32_t get_time_ms(void);
extern void power_set_level(uint8_t level);
/* The heatsink NTC driver's reading (main/board_peripherals.c on the target,
 * the test stubs on the host); true when it is VALID. */
extern bool read_heatsink_ntc(hs_ntc_reading_t *out);

static ptl_params_t s_params;
static ptl_t s_loop;
static psup_t s_sup;
static bool s_inited;
static bool s_running;
static uint32_t s_last_ms;
static uint32_t s_last_seq;
static float s_p_applied_w;
static slow_burst_t s_burst;        /* less than the stage can give steadily */
static float s_t_hat = NAN;
static rim_ntc_t s_rim;
static rim_ntc_reading_t s_rim_rd;
static uint32_t s_xcheck_suspects;
static csc_t s_csc;                 /* bus-current sense plausibility (D-ISENSE) */
static plc_t s_plc;                 /* element-parallel Pt100 leakage (D-LEAK) */
static prl_t s_prl;                 /* setpoint-relative rim limit (D-RIMLIM) */
static pcs_t s_pcs;                 /* cold-soak history (D-SOAK) */
static pcs_t s_pcs_begin;           /* ... frozen at pan_control_begin() */
static bool s_soak_pending;         /* evaluate in the session's first period */
static uint32_t s_soak_begin_ms;
static float s_soak_pt_c;
static bool s_soak_hs_valid;
static float s_soak_hs_c;
static bool s_soak_rail_measured;   /* the heatsink reading used a measured rail (D-RAIL) */
static pcs_result_t s_soak_res;
static bool s_soak_latched;
static bool s_soak_have_note;
static pss_t s_pss;                 /* coil-off token in NVS (D-SOAKNV) */

/* The board's NVS binding (main/soak_store_nvs.c; host tests: a mock). */
extern const pss_hal_t *pan_soak_store_hal(void);

/* Read the coil-off token and credit it to a freshly initialised history. */
static void soak_store_boot(uint32_t now_ms)
{
    const uint32_t credit = pss_boot(&s_pss, pan_soak_store_hal());
    pcs_credit_off(&s_pcs, now_ms, credit);
}
static uint32_t s_soak_last_note_ms;

static void ensure_init(void)
{
    if (s_inited) {
        return;
    }
    psup_params_t sp;
    psup_default_params(&sp);
    (void)psup_init(&s_sup, &sp);
    csc_params_t cp;
    csc_default_params(&cp);
#if CONFIG_TEMPER_BENCH_SPRUNG_MAX_C
    /* pan_boil_budget.h holds a pot at BOIL_END_W for an hour. The stage runs steadily from 180 W up (slow_burst.h), 113 W in the pan that
     * takes least, and "no current" is 50 W. */
    cp.run_p_min_w = BOIL_END_W - 25.0f;
#endif
    (void)csc_init(&s_csc, &cp);
    plc_params_t lp;
    plc_default_params(&lp);
    (void)plc_init(&s_plc, &lp);
    prl_params_t rl;
    prl_default_params(&rl);
    (void)prl_init(&s_prl, &rl);
    pcs_params_t sp2;
    pcs_default_params(&sp2);
    (void)pcs_init(&s_pcs, &sp2, get_time_ms());
    soak_store_boot(get_time_ms());
    s_soak_res.verdict = PCS_NONE;
    ptl_default_params(&s_params);
#if COOK_DRY_GUARD
    s_params.middle_of_three = true;
#endif
#if CONFIG_TEMPER_BENCH_SPRUNG_MAX_C
    /* C1 as drawn, off the pan, falls to the glass beside it in about 10 s (sensor-c1/study/thermal-axisym.json: 4.9 mW/K); the
     * study's sensor took 50 s. The fit allows both. Any real power starts a probe, not only 720 W and up, and the probe's heat
     * comes 2 s sooner, so that it is over 11 s after the suspicion. */
    s_params.cc.decay_tau_s = 37.0f;
    s_params.cc.decay_tau_tol = 0.87f;
    s_params.cc.decay_steps = CC_DECAY_STEPS_MAX;
    s_params.cc.trig_pmin_frac = 0.08f;
    s_params.cc.probe_off_s = 3.0f;
    s_params.cc.probe_end_s = 7.0f;
    s_params.cc.holdoff_s = 10.0f; /* after a passed probe; was 30, in which a lift went unseen */
    s_params.cc.glass_k = 12.0f;
    s_params.cc.glass_retry_k = 8.0f;
    s_params.cc.glass_cold_k = 15.0f;
    s_params.cc.glass_tau_s = 8.0f;
    s_params.cc.food_s = 120.0f;
    s_params.cc.cool_c = 125.0f;
    s_params.cc.new_pan_part = 0.5f; /* 0.35 also slowed one steak in six on thin steel, and stopped hardly more */
    s_params.cc.retry_cool_c = 130.0f;
    s_params.cc.again_k = 10.0f; /* a touching pan falls 6 K at most */
    s_params.cc.decay_rms_k = 0.8f;
    s_params.cc.decay_min_change_k = 4.0f; /* off the pan it falls 6 K or more in a probe; a heavy pan cooling, less than 4 */
    s_params.pid.stall_s = 30.0f; /* a check empties the integral: an empty thin pan then stood 15 K under its setting for the rest of the cook */
#endif
#if COOK_DRY_GUARD
    pan_dry_guard_init(&s_dry, s_pss.boot_credit_s > 0u);
#endif
    rim_ntc_params_t rp;
    rim_ntc_default_params(&rp);
    (void)rim_ntc_init(&s_rim, &rp);
    s_rim_rd = s_rim.last;
    s_inited = true;
}

/*
 * The loop's rim input (KF leak sink, D1 free-decay asymptote and the
 * cross-check; DECISIONS.md D-RIM):
 *   VALID      the filtered rim temperature;
 *   SATURATED  the rim is below the saturation bound (about 92 degC): use the
 *              smaller of the bound and the Pt100 reading. The bound is an
 *              upper limit, and the glass under a heated pan is not hotter
 *              than the pan, so this is the closer of the two known limits.
 *              Because it never exceeds the reading, the cross-check
 *              (reading < rim - 25 K) cannot fire on a saturated rim: no
 *              information, no suspect;
 *   otherwise  the Pt100 reading (no rim information; a rim FAULT also cuts
 *              the power this period).
 * The value must be finite: a NAN sink would corrupt the KF.
 */
static float loop_rim_input(const rim_ntc_reading_t *rd, float reading_c)
{
    if (rd->state == RIM_NTC_VALID && isfinite(rd->t_c)) {
        return rd->t_c;
    }
    float fallback = reading_c;
    if (!isfinite(fallback)) {
        fallback = isfinite(s_t_hat) ? s_t_hat : s_params.pg.t_amb_c;
    }
    if (rd->state == RIM_NTC_SATURATED && isfinite(rd->t_c) && rd->t_c < fallback) {
        return rd->t_c;
    }
    return fallback;
}

float read_rim_ntc_temperature(void)
{
    return (s_rim_rd.state == RIM_NTC_VALID) ? s_rim_rd.t_c : NAN;
}

bool pan_control_rim_reading(rim_ntc_reading_t *out)
{
    ensure_init();
    if (out != NULL) {
        *out = s_rim_rd;
    }
    return s_rim_rd.state == RIM_NTC_VALID;
}

uint32_t pan_control_xcheck_suspects(void)
{
    return s_xcheck_suspects;
}

static bool latest(rtd_sample_t *smp)
{
    return rtd_service_latest_sample(smp);
}

bool pan_control_have_reading(void)
{
    rtd_sample_t smp;
    return latest(&smp);
}

float pan_control_reading_c(void)
{
    rtd_sample_t smp;
    return latest(&smp) ? smp.t_c : NAN;
}

float pan_control_resistance_ohm(void)
{
    rtd_sample_t smp;
    return latest(&smp) ? smp.r_ohm : NAN;
}

bool pan_control_sensor_ready(void)
{
    return rtd_service_is_ready();
}

rtd_sensor_fail_t pan_control_reading_failure(void)
{
    rtd_sample_t smp;
    return latest(&smp) ? rtd_convert_classify_failure(smp.code, smp.fault_status) : RTD_SENSOR_FAIL_OPEN;
}

bool pan_control_sensor_fault_clean(void)
{
    return rtd_service_fault_status_clean();
}

float pan_control_t_hat(void)
{
    return s_t_hat;
}

int pan_control_supervisor_latch(void)
{
    return s_inited ? (int)s_sup.latched : 0;
}

int pan_control_current_sense_latch(void)
{
    return s_inited ? (int)s_csc.latched : 0;
}

bool pan_control_leak_latched(void)
{
    return s_inited && s_plc.latched;
}

bool pan_control_rim_limit_latched(void)
{
    return s_inited && s_prl.latched;
}

/* The Pt100 reading for the cold soak: a conversion that is not a sensor
 * failure (D-OPEN), else NAN. */
static float soak_reading(void)
{
    rtd_sample_t smp;
    if (!latest(&smp) || !isfinite(smp.t_c) ||
        rtd_convert_classify_failure(smp.code, smp.fault_status) != RTD_SENSOR_OK) {
        return NAN;
    }
    return smp.t_c;
}

void pan_control_soak_note(uint32_t now_ms)
{
    ensure_init();
    const bool coil_active = s_running || s_p_applied_w > 0.0f;
    if (!coil_active && s_soak_have_note && (uint32_t)(now_ms - s_soak_last_note_ms) < 1000u) {
        return;
    }
#if COOK_DRY_GUARD
    if (!coil_active && s_soak_have_note) pan_dry_guard_idle(&s_dry, (float)(uint32_t)(now_ms - s_soak_last_note_ms) / 1000.0f, soak_reading());
#endif
    s_soak_have_note = true;
    s_soak_last_note_ms = now_ms;
    hs_ntc_reading_t hs;
    const bool hs_valid = read_heatsink_ntc(&hs);
    pcs_note_rail(&s_pcs, now_ms, coil_active, soak_reading(), hs_valid, hs.t_c, !hs.rail_nominal);
    pss_note(&s_pss, pan_soak_store_hal(), coil_active, power_stage_armed(), pcs_off_s(&s_pcs, now_ms));
}

void pan_control_soak_spend(void)
{
    ensure_init();
    if (!s_pss.token_present || s_pss.disabled) return;
    if (power_stage_rest(true)) (void)pss_revoke(&s_pss, pan_soak_store_hal());
    (void)power_stage_rest(false);
}

void pan_control_soak_restart(void)
{
    ensure_init();
    /* state_machine_init() enters INIT without leaving PREHEAT/HEATING
     * through transition_to(), so the loop is marked stopped here: no
     * session survives a (re)initialisation, and the soak history must not
     * see one as coil activity. */
    s_running = false;
    s_p_applied_w = 0.0f;
    const pcs_params_t p = s_pcs.p;
    (void)pcs_init(&s_pcs, &p, get_time_ms());
    soak_store_boot(get_time_ms());
#if COOK_DRY_GUARD
    pan_dry_guard_init(&s_dry, s_pss.boot_credit_s > 0u); /* else the last cook may have been cut off a moment ago */
#endif
    s_soak_have_note = false;
}

const pss_t *pan_control_soak_store(void)
{
    return &s_pss;
}

pcs_result_t pan_control_cold_soak_result(void)
{
    return s_soak_res;
}

bool pan_control_cold_soak_latched(void)
{
    return s_soak_latched;
}

bool pan_control_cold_soak_clearable(void)
{
    if (!s_inited || !s_soak_latched || s_plc.latched || s_prl.latched) {
        return false;
    }
    hs_ntc_reading_t hs;
    const bool hs_valid = read_heatsink_ntc(&hs);
    return pcs_agrees_rail(&s_pcs, soak_reading(), hs_valid, hs.t_c, !hs.rail_nominal);
}

bool pan_control_rate_sample(float reading_c, uint32_t now_ms)
{
    ensure_init();
    return psup_rate_sample(&s_sup, reading_c, now_ms);
}

void pan_control_rate_reset(void)
{
    ensure_init();
    psup_rate_reset(&s_sup);
}

static float s_wall_w = INFINITY;
void pan_control_set_wall_w(float w) { s_wall_w = w > 0.0f ? w : 0.01f * PAN_CONTROL_P_MAX_W; }

void pan_control_begin(void)
{
    ensure_init();
    rtd_sample_t smp;
    const float t0 = (latest(&smp) && isfinite(smp.t_c)) ? smp.t_c : s_params.pg.t_amb_c;
    s_running = ptl_init(&s_loop, &s_params, t0);
    psup_r2_reset(&s_sup);
    /* D-ISENSE: fresh plausibility state, and the start-up current pulse
     * before the loop heats (a pan is present: PAN_DET confirmed it). */
    {
        const csc_params_t cp = s_csc.p;
        s_running = csc_init(&s_csc, &cp) && s_running;
        csc_pulse_begin(&s_csc);
        const plc_params_t lp = s_plc.p;
        s_running = plc_init(&s_plc, &lp) && s_running;
        /* D-RIMLIM: the reference restarts with the session; a glass still
         * hot from the last one is falling, which the rule ignores. */
        const prl_params_t rl = s_prl.p;
        s_running = prl_init(&s_prl, &rl) && s_running;
    }
    /* Fresh rim detection per heating session, as ptl_init clears the guard;
     * a persisting rim fault latches again within short_persist periods. */
    const rim_ntc_params_t rp = s_rim.p;
    s_running = rim_ntc_init(&s_rim, &rp) && s_running;
    s_rim_rd = s_rim.last;
    s_xcheck_suspects = 0u;
    /* D-SOAKNV: no coil-off token may outlive this session's first power.
     * A failed revoke is counted and the store disabled; heating goes on
     * (pan_soak_store.h: a stale token can only cause a false, clearable
     * cold-soak latch after a later power cycle). */
    if (!power_stage_armed()) (void)pss_revoke(&s_pss, pan_soak_store_hal()); /* START did it: pan_control_soak_spend() */
    /* D-SOAK: freeze the coil-off history before this session marks the coil
     * active; the first control period evaluates it with the rim's reading. */
    s_pcs_begin = s_pcs;
    s_soak_begin_ms = get_time_ms();
    s_soak_pt_c = soak_reading();
    {
        hs_ntc_reading_t hs;
        s_soak_hs_valid = read_heatsink_ntc(&hs);
        s_soak_hs_c = hs.t_c;
        s_soak_rail_measured = !hs.rail_nominal;
    }
    s_soak_pending = true;
    s_soak_latched = false;
    s_soak_res.verdict = PCS_NONE;
    s_last_ms = get_time_ms();
    s_last_seq = latest(&smp) ? smp.seq : 0u;
    s_p_applied_w = 0.0f;
    slow_burst_init(&s_burst);
    s_t_hat = t0;
#if CONFIG_TEMPER_BENCH_SPRUNG_MAX_C
    pan_heat_watch_init(&s_watch);
    pan_sensor_proof_init(&s_proof);
    pan_bead_check_init(&s_bead);
    pan_boil_budget_start(&s_boil, latest(&smp) ? smp.t_c : NAN);
#ifdef TEMPER_TEST_SENSOR_PROVEN /* test_bench_cooker.c's one-lump pan cannot prove it: that test is about the loop */
#ifdef ESP_PLATFORM
#error "TEMPER_TEST_SENSOR_PROVEN is for the computer's tests only"
#endif
    s_proof.state = PROOF_FAST;
#endif
#endif
#if COOK_DRY_GUARD
    pan_dry_guard_begin(&s_dry, latest(&smp) ? smp.t_c : NAN);
#endif
#if CONFIG_TEMPER_BENCH_PREHEAT_BY_PROGRESS
    s_hold_off = false;
#endif
    power_set_level(0);
}

#if CONFIG_TEMPER_BENCH_SPRUNG_MAX_C
/* Until the sensor is proven, the flat sensor's limits hold: 100 C, and the power falls to 0 at 130 C as read. Only the check
 * itself holds the pan at 106 to 122 C as read, for at most ten minutes. */
static float proof_setpoint(float setpoint_c, float pan_c, float power_w)
{
    if (s_proof.state == PROOF_FAST) {
        /* The pan may still be on its way down through 118 to 95 C, where the loop takes a still pan for a boil. */
        if (s_proof_ticks < 600u) {
            s_proof_ticks++;
            prp_lpg_restart(&s_loop.pid);
        }
        return setpoint_c;
    }
    s_proof_ticks = 0u;
    if (setpoint_c <= COOK_FLAT_TARGET_C || s_proof.state == PROOF_NOT_FAST) {
        setpoint_c = fminf(setpoint_c, COOK_FLAT_TARGET_C);
        if (s_proof.state == PROOF_CHECKING) pan_sensor_proof_init(&s_proof);
        return setpoint_c;
    }
    const float hold = pan_sensor_proof_step(&s_proof, pan_c, s_rim_rd.state == RIM_NTC_VALID, s_rim_rd.t_c, power_w);
    if (s_proof.state == PROOF_FAST) return setpoint_c;
    return s_proof.state == PROOF_CHECKING ? fminf(hold, setpoint_c) : COOK_FLAT_TARGET_C;
}

/* What the loop aims at. Only the aim: every check and limit goes on with the setting and the reading as they are. */
static float aim_c(float setpoint_c)
{
    return s_proof.state == PROOF_FAST && setpoint_c > COOK_FLAT_TARGET_C ? setpoint_c - COOK_SENSOR_LOW * (setpoint_c - 25.0f) : setpoint_c;
}

static float proof_cap_w(float pan_c)
{
    if (s_proof.state == PROOF_FAST) return PAN_CONTROL_P_MAX_W;
    float hot = isfinite(pan_c) ? pan_c : COOK_FLAT_CAP_C;
    if (s_rim_rd.state == RIM_NTC_VALID) hot = fmaxf(hot, s_rim_rd.t_c);
    const float part = (COOK_FLAT_CAP_C - hot) / PAN_CAP_BAND_C;
    return PAN_CONTROL_P_MAX_W * fmaxf(0.0f, fminf(part, 1.0f));
}

/* The coil heats a ring, the sensor feels the middle: the most power that keeps the hottest ring at COOK_RING_C. Per watt the ring stands over the
 * middle by 0.056 K on 2 mm steel and 0.12 on 1 mm, by less on clad and iron (model, steady). An empty thin pan shows as one: it warms
 * faster per joule (COOK_RING_THIN_K_J). With food in it, it does not. Not after a warning only: by then the ring has mostly been that hot
 * already. Cold food makes the middle read low: then this does not hold. */
static float ring_cap_w(float pan_c)
{
    float g = pg_valid(&s_loop.pg) ? pg_gain(&s_loop.pg) : 0.0f;
    if (s_loop.other_pan) g = fmaxf(g, COOK_RING_OTHER_K_J);
    const float k = fmaxf(COOK_RING_K_PER_W, (g > COOK_RING_THIN_K_J ? COOK_RING_THIN_S : COOK_RING_S) * g);
    return isfinite(pan_c) ? fmaxf(COOK_RING_C - pan_c, 0.0f) / k : 0.0f;
}

const pan_sensor_proof_t *pan_control_proof(void) { return &s_proof; }
const pan_heat_watch_t *pan_control_watch(void) { return &s_watch; }
bool pan_control_rose_after_loss(void) { return s_sup.latched == PSUP_LATCH_RISING && s_sup.since_lost_s < s_sup.p.regood_s; }
const pan_bead_check_t *pan_control_bead(void) { return &s_bead; }
bool pan_control_low_heat(void) { return s_boil.low; }
void pan_control_turned_up(void) { pan_boil_budget_again(&s_boil); }
#endif

/* The reading does not answer the heat. If the bead saw the pan get hotter than the reading says, contact is the likely reason, and the
 * user can do something about it. (Identical codes from the converter are ADC STUCK in any case: rtd_service.c.) */
static void report_no_answer(void)
{
#if CONFIG_TEMPER_BENCH_SPRUNG_MAX_C
    if (s_bead.gentle) {
        state_machine_report_latched_fault(FAULT_PAN_CONTACT);
        return;
    }
#endif
    state_machine_report_rtd_frozen();
}

void pan_control_stop(void)
{
    s_running = false;
    s_p_applied_w = 0.0f;
    power_set_level(0);
}

bool pan_control_is_running(void)
{
    return s_running;
}

pan_control_status_t pan_control_step(float setpoint_c, uint8_t intensity_level)
{
    ensure_init();
    if (!s_running) {
        /* ptl_init rejected the parameters: never heat without the loop. */
        power_set_level(0);
        return PAN_CONTROL_SENSOR_FAULT;
    }
    const uint32_t now = get_time_ms();
    if ((uint32_t)(now - s_last_ms) < PAN_CONTROL_PERIOD_MS) {
        return PAN_CONTROL_HOLD;
    }
#if COOK_DRY_GUARD
    const float step_s = (float)(uint32_t)(now - s_last_ms) / 1000.0f;
#endif
    s_last_ms = now;

    /* Intensity 1..10 limits the loop's power, as the legacy handlers did. */
    uint8_t level = intensity_level < 1u ? 1u : (intensity_level > 10u ? 10u : intensity_level);
    const float p_max = fminf(PAN_CONTROL_P_MAX_W * (float)level / 10.0f, s_wall_w);
    rtd_sample_t smp;
    const bool have = latest(&smp);
    /* The thermal caps limit the loop itself: no wind-up behind a derate. At a 0 % cap the limit stays
     * 1 % (the loop needs a positive one) and the command is capped to 0 below. */
    const uint8_t cap_pct = state_handlers_thermal_limit_pct(have ? smp.t_c : NAN);
    const float cap_w = PAN_CONTROL_P_MAX_W * (float)(cap_pct > 1u ? cap_pct : 1u) / 100.0f;
    float p_lim = p_max < cap_w ? p_max : cap_w;
#if CONFIG_TEMPER_BENCH_SPRUNG_MAX_C
    const float bead_w = PAN_CONTROL_P_MAX_W * pan_bead_check_step(&s_bead, setpoint_c, have ? smp.t_c : NAN, s_rim_rd.state == RIM_NTC_VALID,
                                                                   s_rim_rd.t_c, s_p_applied_w / PAN_CONTROL_P_MAX_W);
    float proof_w = fminf(fminf(proof_cap_w(have ? smp.t_c : NAN), ring_cap_w(have ? smp.t_c : NAN)), bead_w);
    p_lim = fminf(p_lim, fmaxf(proof_w, 0.01f * PAN_CONTROL_P_MAX_W)); /* 1 %, as above */
#endif
    /* The stage over the period that just ended, under s_p_applied_w. */
    pan_stage_power_t stage = {0};
    const bool stage_ok = read_stage_power(&stage);
    if (stage.paused) s_p_applied_w = 0.0f; /* nothing is on by our own doing: no current is then no dead current sense */
#if CONFIG_TEMPER_BENCH_SPRUNG_MAX_C
    const float boil_w = pan_boil_budget_step(&s_boil, 0.001f * PAN_CONTROL_PERIOD_MS, setpoint_c, have ? smp.t_c : NAN,
                                              stage_ok ? stage.p_inv_w : s_p_applied_w, PAN_CONTROL_P_MAX_W);
    if (s_boil.dry) s_loop.other_pan = true; /* the gain it has learned was the water's: this may be a light pan */
    proof_w = fminf(proof_w, boil_w);
    p_lim = fminf(p_lim, boil_w);
#endif
#if COOK_DRY_GUARD
    /* Two measurements: the most of them for the hottest pan, the least for the coolest. Without one: what was asked for. */
    const float drew_w = stage_ok ? stage.p_inv_w : s_p_applied_w;
    const bool wall_ok = isfinite(stage.wall_w) && stage.wall_w > 0.0f && s_p_applied_w > 0.0f;
    const float dry_w = pan_dry_guard_step(&s_dry, step_s, have ? smp.t_c : NAN, s_rim_rd.state == RIM_NTC_VALID, s_rim_rd.t_c,
                                           wall_ok ? fminf(drew_w, stage.wall_w) : drew_w, wall_ok ? fmaxf(drew_w, stage.wall_w) : drew_w,
                                           s_p_applied_w);
    p_lim = fminf(p_lim, fmaxf(dry_w, 0.01f * PAN_CONTROL_P_MAX_W)); /* 1 %, as above */
#endif
    ptl_set_power_limit(&s_loop, p_lim);
    float most_w = cap_pct == 0u ? 0.0f : p_lim; /* 0: no heat now */
    const float i_bus = stage_ok ? stage.p_inv_w / PAN_CONTROL_I_REF_V : NAN;
    /* Rim NTC: one driver period; the open rule uses the last estimate. */
    rim_ntc_step(&s_rim, rim_ntc_board_hal(), s_t_hat, &s_rim_rd);
    const bool rim_fault = s_rim_rd.state == RIM_NTC_FAULT;
#if CONFIG_TEMPER_BENCH_SPRUNG_MAX_C
    const float drawn_w = stage_ok ? stage.p_inv_w : s_p_applied_w;
    setpoint_c = proof_setpoint(setpoint_c, have ? smp.t_c : NAN, drawn_w);
#endif
    /* D-SOAK: the session's first period, before any power is commanded. */
    if (s_soak_pending) {
        s_soak_pending = false;
        s_soak_res = pcs_evaluate_rail(&s_pcs_begin, s_soak_begin_ms, s_soak_pt_c, s_soak_hs_valid,
                                       s_soak_hs_c, s_rim_rd.state == RIM_NTC_SATURATED, s_soak_rail_measured);
        if (s_soak_res.verdict == PCS_LEAK) {
            s_soak_latched = true;
            s_p_applied_w = 0.0f;
            power_set_level(0);
            state_machine_report_latched_fault(FAULT_PROBE_LEAKAGE);
            return PAN_CONTROL_SENSOR_FAULT;
        }
    }
    const ptl_input_t in = {
        .t_pt100_c = have ? smp.t_c : NAN,
        .t_rim_c = loop_rim_input(&s_rim_rd, have ? smp.t_c : NAN),
        .fresh = have && smp.seq != s_last_seq,
        .spi_ok = have && smp.spi_ok,
        .fault_status = have ? smp.fault_status : 0u,
#if CONFIG_TEMPER_BENCH_SPRUNG_MAX_C
        .setpoint_c = aim_c(setpoint_c),
#else
        .setpoint_c = setpoint_c,
#endif
        .power_applied_w = s_p_applied_w,
        .power_source = PG_POWER_ESTIMATED,
#if CONFIG_TEMPER_BENCH_SPRUNG_MAX_C
        .sensor_unproven = s_proof.state != PROOF_FAST && have && smp.t_c < 95.0f,
#endif
    };
    if (have) {
        s_last_seq = smp.seq;
    }
#if CONFIG_TEMPER_BENCH_SPRUNG_MAX_C
    if (s_bead.reads_glass) cc_report_lost(&s_loop.cc);
    if (s_bead.doubt) pan_heat_watch_doubt(&s_watch);
    /* No contact window (contact_shift.h) once the pan is warm. It takes any fall of the reading that the power does not explain for worse
     * contact. The checks here take the heat off for up to 45 s, and the middle of steel or iron goes on falling for a while when it is back:
     * each pause started a probe, that is one more pause (at 230 C 10 in half an hour), and the pan held up to 25 K low. The bead check
     * watches the contact. */
    s_loop.csw.p.enable = false;
#endif
    ptl_output_t out;
    ptl_step(&s_loop, &in, &out);
    s_t_hat = out.t_hat_c;
    if (out.xcheck_suspect) {
        s_xcheck_suspects++;
    }
    /* D-LEAK: repeated cross-check suspects on intact contact. */
    bool leak_fault = plc_step(&s_plc, out.xcheck_suspect, (int)out.cc_event, in.t_pt100_c,
                               s_rim_rd.state == RIM_NTC_VALID ? s_rim_rd.t_c : NAN);
    /* D-RIMLIM: a rim hotter than any pan at the loop's temperature can make it. */
    leak_fault = prl_step(&s_prl, setpoint_c, out.t_hat_c, s_rim_rd.state == RIM_NTC_VALID, s_rim_rd.t_c) ||
                 leak_fault;

    float p_cmd = out.p_cmd_w;
    /* D-ISENSE (b): the start-up pulse replaces the loop's command until it
     * has shown current; the limits below still apply to it. */
    if (csc_pulse_active(&s_csc)) {
        float pulse_w = 0.0f;
        const csc_pulse_state_t ps = csc_pulse_step(&s_csc, s_p_applied_w, i_bus, p_lim, &pulse_w);
        if (ps == CSC_PULSE_PENDING || ps == CSC_PULSE_RUNNING) {
            p_cmd = pulse_w;
        }
    }
#if CONFIG_TEMPER_BENCH_SPRUNG_MAX_C
    if (out.cc_state == CC_LOST || out.cc_state == CC_RETRY) pan_heat_watch_no_contact(&s_watch);
    if (pan_heat_watch_step(&s_watch, in.fresh, in.t_pt100_c, s_rim_rd.state == RIM_NTC_VALID, s_rim_rd.t_c, drawn_w,
                            out.cc_state == CC_NORMAL && !csc_pulse_active(&s_csc))) {
        p_cmd = most_w = 0.0f;
    }
    p_cmd = fminf(p_cmd, proof_w);
    most_w = fminf(most_w, proof_w);
#endif
#if COOK_DRY_GUARD
    p_cmd = fminf(p_cmd, dry_w);
    most_w = fminf(most_w, dry_w);
#endif
#if CONFIG_TEMPER_BENCH_PREHEAT_BY_PROGRESS
    if (s_hold_off) p_cmd = most_w = 0.0f;
#endif
    /* The contact check's own 0 is a measurement, and over the setting there is nothing to pay back: these are obeyed at once too. */
    if (p_cmd <= 0.0f && (out.cc_state != CC_NORMAL || !(out.t_hat_c < setpoint_c + SOFT_ZERO_K))) most_w = 0.0f;
#if COOK_DRY_GUARD
    s_dry.want_w = p_cmd;
#endif
    bool check = out.cc_state != CC_NORMAL || csc_pulse_active(&s_csc); /* a check times its own heat */
#if CONFIG_TEMPER_BENCH_SPRUNG_MAX_C
    check = check || pan_heat_watch_soon(&s_watch) || (s_proof.state == PROOF_CHECKING && setpoint_c > COOK_FLAT_TARGET_C); /* 10 min at most: its statistics are made on this */
#endif
    if (check) slow_burst_follow(&s_burst, p_cmd);
    else p_cmd = slow_burst_step(&s_burst, 0.001f * PAN_CONTROL_PERIOD_MS, p_cmd, most_w, stage_ok ? stage.p_inv_w : NAN);
    const psup_input_t si = { /* it judges what the stage was really asked for */
        .t_hat_c = out.t_hat_c,
        .t_raw_c = in.t_pt100_c,
        .setpoint_c = setpoint_c,
        .p_cmd_w = p_cmd,
        .bus_current_a = i_bus,
        /* A sense stuck at 0 is the double fault stage 2b covers. */
        .current_valid = isfinite(i_bus),
#if CONFIG_TEMPER_BENCH_SPRUNG_MAX_C
        .contact_lost = out.cc_state == CC_LOST || out.cc_state == CC_RETRY,
#endif
    };
    psup_output_t so;
    psup_step(&s_sup, &si, &so);
    if (so.force_zero) {
        p_cmd = 0.0f;
    }

    /* D-ISENSE (a). The input-current cross-check (c) needs a sense this board does not have. */
    const bool isense_fault = csc_run_step(&s_csc, s_p_applied_w, i_bus);

    if (out.fault != PSG_OK || so.latch != PSUP_OK || rim_fault || isense_fault || leak_fault) {
        p_cmd = 0.0f;
    }
    long pct = lroundf(p_cmd / PAN_CONTROL_P_MAX_W * 100.0f);
    pct = pct < 0 ? 0 : (pct > 100 ? 100 : pct);
    pct = state_handlers_apply_thermal_caps((uint8_t)pct, in.t_pt100_c);
    power_set_level((uint8_t)pct);
    if (pct == 0) slow_burst_cut(&s_burst); /* whoever took the power away */
    s_p_applied_w = (float)pct / 100.0f * PAN_CONTROL_P_MAX_W;

    if (so.latch != PSUP_OK) {
        return PAN_CONTROL_RUNAWAY;
    }
    if (out.fault != PSG_OK) {
        state_machine_report_rtd_device_fault(out.fault == PSG_FAULT_SHORT, out.fault == PSG_FAULT_OPEN, NULL);
        return PAN_CONTROL_SENSOR_FAULT;
    }
    if (rim_fault) {
        /* D-RIM: a rim fault latches through the same RTD sink. */
        rim_ntc_report(&s_rim_rd, state_machine_report_rtd_device_fault, NULL);
        return PAN_CONTROL_SENSOR_FAULT;
    }
    if (isense_fault) {
        state_machine_report_latched_fault(FAULT_CURRENT_SENSE);
        return PAN_CONTROL_SENSOR_FAULT;
    }
    if (leak_fault) {
        state_machine_report_latched_fault(FAULT_PROBE_LEAKAGE);
        return PAN_CONTROL_SENSOR_FAULT;
    }
#if COOK_DRY_GUARD
    if (s_dry.dead) {
        report_no_answer(); /* power off, latched: the sensor does not feel the pan */
        return PAN_CONTROL_SENSOR_FAULT;
    }
#endif
#if CONFIG_TEMPER_BENCH_SPRUNG_MAX_C
    if (s_watch.state == PHW_STUCK) {
        report_no_answer(); /* power off, latched */
        return PAN_CONTROL_SENSOR_FAULT;
    }
#endif
    if (out.cc_event == CC_EVT_LOST) {
        state_machine_report_pan_contact_lost();
    }
    return PAN_CONTROL_RAN;
}
