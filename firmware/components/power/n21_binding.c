#ifdef ESP_PLATFORM
#include "sdkconfig.h"
#endif
#include "n21_binding.h"
#include "controller_pins.h"
#include <math.h>
#include <string.h>

#define REPORT_MIN_US 15000u   /* report every second 10 ms tick: 20 ms, inside 14-22 ms */
#define LINE_FRESH_US 12000u   /* newest half cycle must have ended within ~1.4 halves */
#define REF_REFRESH_SAMPLES 8u /* LM4040 reference channel re-read cadence */
#define RESET_MIN_INTERVAL_US 1000000u
#if CONFIG_TEMPER_POWER_NO_OFF_CHECK && (!CONFIG_TEMPER_BENCH_COOKER || CONFIG_TEMPER_BENCH_SPRUNG_MAX_C > 0)
#error "TEMPER_POWER_NO_OFF_CHECK is for settings of 100 C and below only"
#endif
#if CONFIG_TEMPER_POWER_NO_OFF_CHECK
#define OFF_CHECK_ALWAYS false
#else
#define OFF_CHECK_ALWAYS true
#endif

n21_config_t n21_config_default(void)
{
    n21_config_t c = {
        .mode = N21_MODE_INHIBITED, .calibrated = false,
        .timer_hz = 80000000u, .freq = tank_freq_default(), .input_deadtime_ns = 200u,
        .max_power_w = 1800.0f, .inlet_target_a = 13.5f, .auxiliary_reserve_w = 156.0f,
        .limits = input_limits_native21(),
        .vsw_delay_ns = 100, .ct_zc_delay_ns = 0, .ct_zc_inverted = false, .min_lag_deg = 5.0f,
        .line_zc = {.min_width_us = 120, .max_width_us = 4000, .min_half_us = 7833,
                    .max_half_us = 8834, .cal_offset_us = 0},
        .rectifier_drop_v = 0.0f, .startup_budget_w = 300.0f,
        .cos_phi_min_current_a = 2.0f,
        .acq_period_us = 625u, .sample_max_age_us = 2000u, .ct_zc_max_age_us = 2000u,
        .capture_age_us = 1000u, .half_max_gap_us = 1500u, .bench_max_ms = 60000u,
        /* 0.05 A per half = 6 A/s: a 0.4 A blower-tick step lands over 8 halves, and the
         * frequency loop (one retreat per half) follows the bound up. 5 blower ticks of age. */
        .aux_slew_a = 0.05f, .aux_max_age_us = 500000u,
        /* config.yaml BIAS_GOOD_PERMIT_RISE_MS (test_n21_binding.c pins the two together). */
        .start_check_us = 2000u,
    };
    (void)n21_config_set_tank_ceiling(&c, TANK_CEILING_DEFAULT_A);
    c.off_check = OFF_CHECK_ALWAYS; /* set here, not in n21_hw_esp32.c, so that the host tests notice when it is gone */
    return c;
}

bool n21_config_set_tank_ceiling(n21_config_t *c, float a)
{
    if (!c) return false;
    if (!tank_ceiling_ok(a)) {
        c->limits.tank_limit_a = NAN; /* input_limits_config_ok and config_ok refuse it */
        return false;
    }
    c->limits.tank_limit_a = a;
    c->tank_rms_trip_a = tank_rms_trip_for(a);
    c->tank_crest_guard_a = tank_crest_guard_for(a);
    c->tank_peak_trip_a = tank_peak_trip_for(a);
    return true;
}

void n21_config_power_s59(n21_config_t *c)
{
    c->wall_sensor = true;
    /* The 15 V adapter draws in pulses at the crest. 0.65 A is the most it adds to the cord's rms at up to 55 W from the wall, 108 to
     * 132 V (tank/wall_wave.txt). NOT enough above that: 0.72 A at 62 W, 0.80 A at 69 W, its full 4 A. Measure it: OPEN.md H21. */
    c->wall_outside_a = 0.65f;
    /* 125 Hz as the study (250 can move the wall current 7 %); fine steps and a 1 % band near a limit, because parking up to
     * 0.5 A under 15 A cost H1's 1710 W. */
    c->freq.step_down_hz = 125u;
    c->freq.step_fine_hz = 100u;
    c->freq.hyst = 0.01f;
}

void n21_config_s59_raised(n21_config_t *c)
{
    c->inlet_target_a = 15.0f;
    c->freq.zvs_lag_deg = 30.0f;
    (void)n21_config_set_tank_ceiling(c, TANK_CEILING_MAX_A);
}

static void lock(n21_binding_t *b) { if (b->ops.lock) b->ops.lock(b->ops.ctx); }
static void unlock(n21_binding_t *b) { if (b->ops.unlock) b->ops.unlock(b->ops.ctx); }
static uint64_t now_us(n21_binding_t *b) { return b->ops.now_us(b->ops.ctx); }

static void latch(n21_binding_t *b, n21_fault_t f)
{
    unsigned expected = N21_FAULT_NONE;
    (void)atomic_compare_exchange_strong(&b->fault, &expected, f);
}

/* ATTEN3 shares the ADC with CT_MON. A plausible reading, CALIBRATED, and
 * the chip's calibration coefficients cannot establish the assembly error.
 * A gain below unity must never make a poor raw error bound acceptable. */
bool n21_vbus_qualified(const n21_config_t *c)
{
    if (!c) return false;
    const float gain = c->analog.vbus_gain_trim; /* 0 means unity */
    return c->vbus_trips_verified && c->vbus_error_bound_uv > 0 &&
           isfinite(gain) && (gain == 0 || (gain >= 0.90f && gain <= 1.10f)) &&
           fabsf(c->analog.vbus_offset_mv) <= 50.0f &&
           c->vbus_error_bound_uv * fmaxf(1.0f, gain) <=
               N21_VBUS_ZERO_ERROR_V * N21_VBUS_V_PER_V * 1e6f;
}

/* RUN_EN. Every change is timestamped (telemetry gate_edge_us): the platform's BIAS_GOOD checks
 * date PERMIT_RB's level from it. */
static bool gate_set(n21_binding_t *b, bool on)
{
    if (on && !n21_vbus_qualified(&b->cfg)) return false;
    b->gate_dropping = !on;
    bool ok = b->ops.run_gate(b->ops.ctx, on);
    bool level = ok && on; /* a failed "on" is treated as off; a failed "off" too (the caller latches) */
    if (level != b->gate_on) {
        /* One control owner. Time the physical change before waiting for the
         * acquisition mutex, then publish the 64-bit edge and level together
         * to telemetry. The independent cutoff never takes this mutex. */
        uint64_t edge = now_us(b);
        lock(b);
        b->gate_edge_us = edge;
        b->gate_on = level;
        unlock(b);
    }
    return ok;
}

/* Just before the pads are released into a permitted bridge. The tank then rings at its own frequency:
 * an empty coil (2L/R ~ 1.2 ms) swings the lag over most of 0..180 deg. */
#define PHASE_SETTLE_US 6000u
#define LAG_HIGH_SAMPLES 3u
static void phase_hold(n21_binding_t *b)
{
    uint64_t from = now_us(b) + PHASE_SETTLE_US;
    lock(b);
    b->phase_from_us = from;
    b->lag_high_n = 0;
    unlock(b);
}

/* Gate first, then pads (adapter contract: deassert request BEFORE forcing PWM low). Both are
 * attempted whatever the first returns. */
static void pads_off(n21_binding_t *b)
{
    bool ok = true;
    if (b->ops.run_gate && !gate_set(b, false)) ok = false;
    b->gate_on = false;
    if (!b->ops.pwm_outputs(b->ops.ctx, false)) ok = false;
    b->pads_live = false;
    b->bias_refused = false;
    b->k1_proven = false; /* whatever could let K1 go ends here: it is asked again at the next first start */
    if (!ok) latch(b, N21_FAULT_HW);
}

static bool config_ok(const n21_config_t *c)
{
    float ceiling = c->limits.tank_limit_a;
    if (OFF_CHECK_ALWAYS && !c->off_check) return false;
#if CONFIG_TEMPER_BENCH_SPRUNG_MAX_C > 0 /* never over 100 C without the second signal */
    if (!c->wall_sensor) return false;
#endif
    return c->timer_hz && tank_freq_config_ok(&c->freq) && c->input_deadtime_ns &&
           tank_ceiling_ok(ceiling) &&
           /* s59's three raised limits stand or fall with its sensor, and that only after it was compared with a meter */
           ((c->wall_sensor && c->wall_gain_trim > 0) ||
            (ceiling <= TANK_CEILING_S57_MAX_A && c->freq.zvs_lag_deg >= 45.0f && c->inlet_target_a <= 13.5f)) &&
           isfinite(c->wall_outside_a) && c->wall_outside_a >= 0 && c->wall_outside_a <= 1 &&
           isfinite(c->wall_gain_trim) && (c->wall_gain_trim == 0 || (c->wall_gain_trim >= 0.9f && c->wall_gain_trim <= 1.1f)) &&
           isfinite(c->max_power_w) && c->max_power_w > 0 &&
           isfinite(c->inlet_target_a) && c->inlet_target_a > 0 && c->inlet_target_a <= (c->wall_sensor ? 15.0f : 13.5f) &&
           isfinite(c->auxiliary_reserve_w) && c->auxiliary_reserve_w >= 0 &&
           input_limits_config_ok(&c->limits) &&
           c->line_zc.min_width_us && c->line_zc.max_width_us > c->line_zc.min_width_us &&
           c->line_zc.min_half_us >= 7833 && c->line_zc.max_half_us <= 8834 &&
           isfinite(c->min_lag_deg) && c->min_lag_deg >= 0 && c->min_lag_deg < 90 &&
           isfinite(c->rectifier_drop_v) && c->rectifier_drop_v >= 0 && c->rectifier_drop_v < 5 &&
           isfinite(c->startup_budget_w) && c->startup_budget_w >= 0 &&
           isfinite(c->tank_rms_trip_a) && c->tank_rms_trip_a > 0 &&
           /* Never above the derived 1.05 x trip: the B3 board rating (OPEN-ITEMS S17) is computed at it. */
           c->tank_rms_trip_a <= tank_rms_trip_for(ceiling) + 1e-3f &&
           /* The guard sits above the crest of the RMS trip (1.41 x) but never above 1.5 x. */
           isfinite(c->tank_crest_guard_a) && c->tank_crest_guard_a >= c->tank_rms_trip_a &&
           c->tank_crest_guard_a <= tank_crest_guard_for(ceiling) + 1e-3f &&
           /* Peak trip: never above the value derived from the ceiling, never at or above the
            * config cap under the CT band (the hardware trip stays the backstop). */
           isfinite(c->tank_peak_trip_a) && c->tank_peak_trip_a > 0 &&
           c->tank_peak_trip_a <= tank_peak_trip_for(ceiling) + 1e-3f &&
           c->tank_peak_trip_a < TANK_PEAK_TRIP_MAX_A &&
           isfinite(c->cos_phi_min_current_a) && c->cos_phi_min_current_a >= 0 &&
           /* >= 8 samples per half cycle even with one missed period */
           c->acq_period_us >= 100 && c->acq_period_us * 10u <= 7833u &&
           c->half_max_gap_us >= c->acq_period_us && c->half_max_gap_us <= 2000u &&
           c->sample_max_age_us >= c->acq_period_us && c->sample_max_age_us <= 5000u &&
           c->ct_zc_max_age_us && c->ct_zc_max_age_us <= 5000u &&
           c->capture_age_us && c->capture_age_us <= 1000u &&
           c->bench_max_ms && c->bench_max_ms <= 600000u &&
           isfinite(c->aux_slew_a) && c->aux_slew_a > 0 && c->aux_slew_a <= 0.2f &&
           c->aux_max_age_us >= 100000u && c->aux_max_age_us <= 2000000u &&
           c->start_check_us >= 500u && c->start_check_us <= 10000u;
}

static int32_t ns_to_ticks(int32_t ns, uint32_t hz)
{
    return (int32_t)llround((double)ns * hz / 1e9);
}

static bool cycle_equal(const bridge_cycle_t *a, const bridge_cycle_t *b)
{
    if (a->period != b->period || a->dead_ticks != b->dead_ticks) return false;
    for (unsigned n = 0; n < 4; n++)
        if (a->pulse[n].rise != b->pulse[n].rise || a->pulse[n].width != b->pulse[n].width)
            return false;
    return true;
}

static bool status(n21_binding_t *b, n21_status_rb_t *s)
{
    memset(s, 0, sizeof *s);
    if (!b->ops.read_status(b->ops.ctx, s)) {
        /* Unknown is treated as faulted. */
        *s = (n21_status_rb_t){.latch_ok = false, .bus_fault = true, .rail_ok = false,
                               .sup_run_ok = false, .permit_rb = false};
        b->k1_from_us = now_us(b);
        return false;
    }
    if (s->bus_fault) b->k1_from_us = now_us(b);
    return true;
}

/* The soft start's relay K1 hangs on the 24 V and nothing reports it. Heat before it has closed runs through R147 and blows F3,
 * which is soldered. So count from the last moment it may have been open (n21_binding.h "Relay K1"). Asked before arming and at every step
 * of a bench session. Not again at each start of an armed stage: whatever could let K1 go in between, the 24 V or the mains, disarms it. */
static bool k1_shut(const n21_binding_t *b, uint64_t now)
{
    return b->k2.state == RELAY24_ON && now - b->k1_from_us >= K1_AFTER_BUS_FAULT_US && now >= b->k1_line_us;
}

/* Every source healthy, the latch granted, and PERMIT_RB following the run gate (C23: PERMIT =
 * latch AND RUN_EN, so it is low while the gate is off). */
static bool interlock_healthy(const n21_binding_t *b, const n21_status_rb_t *s)
{
    if (b->k2.state != RELAY24_ON) return false; /* a healthy board before the proof is a bridged contact, or 24 V left from before a restart */
    return s->latch_ok && !s->bus_fault && s->rail_ok && s->sup_run_ok && s->permit_rb == b->gate_on;
}

/* ------------------------------------------------------------------ acquisition context */
static bool loop_active(const n21_binding_t *b)
{
    return b->mode == N21_MODE_COMMISSIONED && b->gate_on && b->pads_live && b->fault == N21_FAULT_NONE;
}

/* Once per half line cycle: the auxiliary allowance in force for the closing half. A fresh schedule
 * is followed up by at most aux_slew_a and down at once; no schedule, a stale one or an invalid
 * value ramps towards the worst case. */
static float aux_for_half(n21_binding_t *b, uint64_t now)
{
    const input_limits_cfg_t *l = &b->cfg.limits;
    bool fresh = b->have_aux && now >= b->aux_set_us && now - b->aux_set_us <= b->cfg.aux_max_age_us;
    float target = fresh ? input_limits_aux(l, b->aux_set_a) : l->aux_max_a;
    b->aux_now_a = input_limits_aux_ramp(l, b->aux_now_a, target, b->cfg.aux_slew_a);
    b->tm.aux_a = b->aux_now_a;
    return b->aux_now_a;
}

/* Once per half line cycle. The sensor's current replaces the estimate's bound while the bridge runs; with no reading, or at
 * idle (the filter capacitors' plug-in surge), the estimate's stays, which is the higher of the two. r == NULL: no estimate. */
static void wall_half(n21_binding_t *b, n21_half_result_t *r)
{
    if (!b->cfg.wall_sensor) return;
    const input_limits_cfg_t *l = &b->cfg.limits;
    wall_sum_t sum = {0};
    b->ops.wall_half(b->ops.ctx, &sum);
    if (b->k2_moved_us && now_us(b) - b->k2_moved_us < K2_WALL_US) { /* K2's coil wires share the sensor's cable: says nothing */
        b->tm.wall_a = NAN;
        return;
    }
    float a;
    wall_state_t st = wall_close(&b->wall, &sum, b->cfg.wall_gain_trim, &a);
    b->tm.wall_a = a;
    b->tm.wall_raw_a = b->cfg.wall_gain_trim > 0 ? a / b->cfg.wall_gain_trim : a;
    b->tm.wall_state = st;
    bool bad = st != WALL_OK;
    if (r && loop_active(b)) {
        float est = r->est.inlet_bound_a;
        if (st == WALL_OK) {
            bad = wall_disagrees(a, r->est.i_ps_a, l->aux_min_a, l->est_error, est);
            r->est.inlet_bound_a = wall_bound(a + b->cfg.wall_outside_a, b->cfg.wall_gain_trim > 0, r->est.i_ps_a, l->aux_min_a, l->est_error);
        } else if (st == WALL_CLIPPED) {
            r->est.inlet_bound_a = fmaxf(est, WALL_CLIPPED_A); /* over the trip: the adapter stops on it */
        }
    }
    if (st == WALL_OK) b->wall_seen = true;
    b->wall_bad_n = bad ? b->wall_bad_n + 1u : 0u;
    /* At switch-on the sensor's capacitors charge for about 0.9 s. Until its first good reading nothing can arm
     * (service pre-arm), so wait for it; still nothing after WALL_SETTLE_US is a fault. */
    if (b->wall_bad_n >= WALL_FAULT_HALVES && (b->wall_seen || now_us(b) - b->init_us > WALL_SETTLE_US)) latch(b, N21_FAULT_WALL_SENSOR);
}

/* Once per half line cycle, after wall_half(). A stop takes the pads low as well. If power flows even then, the firmware has
 * nothing left to switch: say so (still_on). At switch-on the supplies fill and the wall sensor settles, so nothing is judged for
 * WALL_SETTLE_US; after that it is, whether START was pressed or not: the latch powers up tripped, and a stage may have failed before. */
static void off_half(n21_binding_t *b)
{
    bool enough = b->bus_n >= 8;
    float lo = enough ? b->bus_lo : NAN, hi = enough ? b->bus_hi : NAN;
    b->bus_n = 0;
    if (isfinite(b->tm.wall_a)) b->quiet_n = b->gate_on || b->tm.wall_a > OFF_WALL_A ? 0 : b->quiet_n < 255 ? b->quiet_n + 1u : 255;
    if (!b->cfg.off_check) return;
    if (off_check_half(&b->off, b->half_live && !b->gate_on, b->tm.wall_a, lo, hi)) latch(b, N21_FAULT_STUCK_ON);
    if (off_check_half(&b->stopped, (b->armed_line || now_us(b) - b->init_us > WALL_SETTLE_US) && !b->pads_live && !b->gate_on, b->tm.wall_a, lo, hi)) b->tm.still_on = true;
}
static void off_bus(n21_binding_t *b, float bus)
{
    b->bus_lo = b->bus_n ? fminf(b->bus_lo, bus) : bus;
    b->bus_hi = b->bus_n ? fmaxf(b->bus_hi, bus) : bus;
    b->bus_n++;
}

/* K1 that never closed (n21_binding.h). Once per half line cycle, r == NULL when the half failed to close. */
static void k1_half(n21_binding_t *b, const n21_half_result_t *r)
{
    float line, p;
    if (r) { line = r->line_rms_v; p = r->est.p_in_w; }
    else if (!n21_half_low_line(&b->half, &b->cfg.limits, b->cfg.rectifier_drop_v, &line, &p)) return;
    if (b->half_idle) b->k1_idle_v = line;
    if (!loop_active(b) || (r && !b->half_live) || b->k1_proven || b->pan_refusal != N21_PAN_OK || !(b->k1_idle_v > 0)) { b->k1_low_n = b->k1_fine_n = 0; return; }
    bool low = line < K1_SAG * b->k1_idle_v;
    b->k1_low_n = low && p < K1_MARGIN * line * (b->k1_idle_v - line) / K1_OPEN_OHM ? b->k1_low_n + 1u : 0u;
    /* Proof takes the measured lag alone: where there was none (under 2 A), p was reckoned with cos = 1 and is far too high. */
    float sure_w = r && r->phi_n >= 8u ? 0.900316316f * line * r->est.tank_rms_a * cosf(r->phi_mean_rad) : 0.0f;
    b->k1_fine_n = !low && sure_w >= K1_PROOF_W ? b->k1_fine_n + 1u : 0u;
    if (b->k1_low_n >= (r ? K1_SAG_HALVES : 1u)) { /* the control tick drops RUN_EN either way */
        if (++b->k1_stops >= K1_STOPS) latch(b, N21_FAULT_K1_OPEN);
        else b->pan_refusal = N21_PAN_K1_OPEN;
    }
    if (b->k1_fine_n >= K1_SAG_HALVES) { b->k1_proven = true; b->k1_stops = 0; }
}

/* Once per half line cycle, r == NULL when the half failed to close (stale or broken samples). */
static void half_closed(n21_binding_t *b, const n21_half_result_t *r)
{
    float share = r ? n21_line_share(&b->line_ref, r->line_rms_v) : 1.0f; /* every half, also idle */
    /* Stuck-low plausibility (tank_freq.h): the AD8436 chain reading far below what the raw CT_MON
     * peak allows, with the bridge running through the whole half, for several halves in a row.
     * The fault is the RMS-channel one: the same latch that a failed U15 or reference read
     * takes, which inhibits the bridge. A half that failed to close is no evidence either way. */
    if (r) {
        if (b->half_live && tank_rms_implausible(r->est.tank_rms_a, r->ct_abs_max_a)) {
            if (++b->rms_implaus_n >= TANK_RMS_PLAUS_HALVES) latch(b, N21_FAULT_RMS_CHANNEL);
        } else {
            b->rms_implaus_n = 0;
        }
    }
    /* The envelope trip, on the half-cycle RMS (round 6: per-sample readings are the envelope
     * crest, ~1.41 x the line-cycle RMS). */
    if (r && r->est.tank_rms_a > b->cfg.tank_rms_trip_a) latch(b, N21_FAULT_TANK_RMS);
    if (!loop_active(b)) {
        tank_freq_reset(&b->tf, &b->cfg.freq);
        return;
    }
    tank_freq_obs_t o = {.valid = false};
    if (r) {
        float peak = fmaxf(TANK_PEAK_PER_RMS * r->est.tank_rms_a,
                           fmaxf(TANK_PEAK_PER_CREST_RMS * r->rms_sample_max_a, r->ct_abs_max_a));
        o = (tank_freq_obs_t){
            .valid = true, .phase_valid = r->phi_n >= 4u, .f_hz = r->f_hz,
            /* Frequency moved by at most one approach step within the half: its lag may feed the
             * f_res fit, at the mean frequency. */
            .fit_ok = r->f_lo_hz > 0 && r->f_hi_hz - r->f_lo_hz <= b->cfg.freq.step_down_hz,
            .f_fit_hz = 0.5f * ((float)r->f_lo_hz + (float)r->f_hi_hz),
            .phi_rad = r->phi_mean_rad, .tank_rms_a = r->est.tank_rms_a,
            .inlet_a = r->est.inlet_bound_a, .peak_a = peak, .p_inv_w = r->est.p_inv_w,
            .p_in_w = r->est.p_in_w, .r_lag_ohm = NAN,
        };
        /* Series R from the measured lag (tank_freq.h "No-pan stop"): |Z| = V1 / I with V1 the
         * bridge fundamental of the line (0.9 x line RMS) and I the half's time-weighted RMS. */
        if (o.phase_valid && isfinite(r->line_rms_v) && r->est.tank_rms_a > 0)
            o.r_lag_ohm = 0.900316316f * r->line_rms_v / r->est.tank_rms_a * cosf(r->phi_mean_rad);
    }
    float ceiling = b->cfg.limits.tank_limit_a;
    if (b->thermal_limited && b->thermal_limit_a < ceiling) ceiling = b->thermal_limit_a;
    tank_freq_limits_t lim = {.ceiling_a = ceiling,
                              .inlet_max_a = b->cfg.inlet_target_a,
                              .peak_trip_a = b->cfg.tank_peak_trip_a, .request_w = b->request_w};
    /* In a sag: no more than what stays under the trips when the line jumps back. Never under the loop's own least ceiling,
     * which it would take for a broken half. */
    lim.ceiling_a = fmaxf(n21_line_limit(ceiling, b->cfg.tank_rms_trip_a, share), fminf(ceiling, TANK_CEILING_MIN_A));
    lim.inlet_max_a = fminf(n21_line_limit(b->cfg.inlet_target_a, bridge_inlet_trip_a(b->cfg.inlet_target_a), share), b->wall_cap_a);
    tank_freq_reason_t why = tank_freq_step(&b->tf, &b->cfg.freq, &lim, &o);
    if (why == TF_FAULT_OVERRUN)
        latch(b, N21_FAULT_TANK_RMS); /* no-pan clamp (or ceiling) not held: latch */
    else if (why == TF_STOP_NO_PAN && b->pan_refusal == N21_PAN_OK)
        b->pan_refusal = N21_PAN_NO_PAN_STOP; /* the control tick drops RUN_EN (set_request) */
}

/* One of U15's other inputs, in turn. Under the lock. */
static const uint8_t U15_OTHER[] = {CTRL_U15_CH_AIR, CTRL_U15_CH_V15, CTRL_U15_CH_SINK, CTRL_U15_CH_COIL, CTRL_U15_CH_RIM};
#define U15_OTHERS (sizeof U15_OTHER / sizeof U15_OTHER[0])
static void u15_other(n21_binding_t *b, uint64_t now)
{
    const unsigned ch = U15_OTHER[b->u15_turn++ % U15_OTHERS];
    uint16_t code = 0;
    if (!b->ops.read_ext_adc(b->ops.ctx, ch, &code)) return;
    b->u15_code[ch] = code;
    b->u15_us[ch] = now ? now : 1u;
    if (ch == CTRL_U15_CH_RIM) b->u15_rim[b->u15_rims++ % 16u] = code;
}

void n21_acquire_step(n21_binding_t *b)
{
    if (!b || !b->initialized) return;
    uint64_t now = now_us(b);
    lock(b);
    uint64_t t[8];
    bool lv[8];
    size_t edges = b->ops.line_zc_edges ? b->ops.line_zc_edges(b->ops.ctx, t, lv, 8) : 0;
    for (size_t i = 0; i < edges && i < 8; i++) line_zc_edge(&b->zc, t[i], lv[i]);
#if CONFIG_TEMPER_BENCH_EDGE
    if (edges) b->line_edge_us = now ? now : 1u;
#endif

    /* Half-cycle boundaries come from LINE_ZC only (DECISIONS 2026-10-06). */
    uint64_t zero;
    while (line_zc_poll(&b->zc, now, &zero)) {
        if (b->half.open) {
            n21_half_result_t r;
            float aux = aux_for_half(b, now);
            if (n21_half_close_aux(&b->half, &b->cfg.limits, aux, zero, b->cfg.half_max_gap_us,
                                   b->cfg.rectifier_drop_v, &r)) {
                wall_half(b, &r);
                n21_line_agg_add(&b->agg, &r);
                b->tm.last_half = r;
                b->tm.have_half = true;
                b->tm.halves_ok++;
                k1_half(b, &r);
                half_closed(b, &r);
            } else {
                b->tm.halves_bad++;
                k1_half(b, NULL);
                wall_half(b, NULL);
                half_closed(b, NULL);
            }
            off_half(b);
        }
        if (b->ops.shadow_half) {
            /* Bench shadow RMS (telemetry only: nothing below reads tm.shadow_*). */
            float v = NAN;
            uint32_t fs = 0;
            b->tm.shadow_valid = b->ops.shadow_half(b->ops.ctx, b->cycle_hz, &v, &fs);
            b->tm.shadow_rms_a = b->tm.shadow_valid ? v : NAN;
            b->tm.shadow_fs_hz = fs;
        }
        n21_half_begin(&b->half, zero);
        b->half_live = b->pads_live;
        b->half_idle = !b->gate_on;
    }
    b->tm.zc_locked = b->zc.locked;

    bool invalid = false;
    float vbus_mv = NAN, ct_mv = NAN, bus = NAN, ct_a = NAN, rms = NAN, v3 = NAN;
    if (!b->ops.read_adc1(b->ops.ctx, &vbus_mv, &ct_mv)) {
        invalid = true;
    } else {
        n21_sig_t s = n21_vbus_from_mv(&b->cfg.analog, vbus_mv, &bus);
        /* Plugging in near the line crest rings the bus above the limit and it bleeds down over seconds
         * (hardware/cooker-set/inrush.py). Before arming RUN_EN cannot rise, so wait for it to clear: a
         * latch here would only repeat at the next power cycle. BUS_FAULT still trips on its own. */
        if (s == N21_SIG_OVERRANGE && b->mode == N21_MODE_COMMISSIONED && !b->armed_line && !b->gate_on)
            invalid = true;
        else if (s == N21_SIG_OVERRANGE) latch(b, N21_FAULT_VBUS_OVERRANGE); /* D-11 latch */
        else if (s != N21_SIG_OK) invalid = true;                      /* D-20 O13: re-arms */
        if (s == N21_SIG_OK) off_bus(b, bus);
        s = n21_ct_mon_from_mv(&b->cfg.analog, ct_mv, &ct_a);
        if (s == N21_SIG_OVERRANGE) latch(b, N21_FAULT_TANK_PEAK);
        else if (s != N21_SIG_OK) latch(b, N21_FAULT_CT_MON);
        else if (fabsf(ct_a) > b->cfg.tank_peak_trip_a) latch(b, N21_FAULT_TANK_PEAK);
    }
    /* U15: the reference channel is re-read every few samples; v3v3 moves slowly. */
    uint16_t code = 0;
    if (b->ref_code == 0 || b->samples % REF_REFRESH_SAMPLES == 0) {
        if (!b->ops.read_ext_adc(b->ops.ctx, CTRL_U15_CH_REF, &code)) latch(b, N21_FAULT_RMS_CHANNEL);
        else b->ref_code = code;
    }
    if (!b->ops.read_ext_adc(b->ops.ctx, CTRL_U15_CH_RMS, &code)) {
        latch(b, N21_FAULT_RMS_CHANNEL);
    } else if (n21_tank_rms_from_codes(&b->cfg.analog, code, b->ref_code, &rms, &v3) != N21_SIG_OK) {
        latch(b, N21_FAULT_RMS_CHANNEL);
    } else if (rms > b->cfg.tank_crest_guard_a) {
        latch(b, N21_FAULT_TANK_RMS);  /* per-sample crest guard; the trip is on the half RMS */
    }

    /* cos(phi): CT_ZC is undefined without tank current; cos = 1 is the conservative bound. */
    float cos_phi = 1.0f, phi = 0.0f;
    bool phi_valid = false;
    /* With RUN_EN low, or falling, the RMS reading still decays for ms after the last CT_ZC edge. */
    if (isfinite(rms) && rms >= b->cfg.cos_phi_min_current_a && b->pads_live && b->gate_on &&
        !b->gate_dropping && now >= b->phase_from_us) {
        uint32_t zc = 0;
        uint64_t zt = 0;
        bool captured = b->ops.read_ct_zc(b->ops.ctx, &zc, &zt);
        uint64_t observed = now_us(b);
        if (!captured || observed < now || observed - now > b->cfg.ct_zc_max_age_us ||
            zt > observed || observed - zt > b->cfg.ct_zc_max_age_us) {
            if (!b->gate_dropping) latch(b, N21_FAULT_CT_ZC_STALE);
        } else if (n21_cos_phi(&b->phase, zc, &cos_phi, &phi)) {
            phi_valid = true;
            b->lag_high_n = 0;
            b->tm.phase_meas_rad = phi;
            b->tm.phase_meas_us = now;
        } else if (phi > N21_MAX_LAG_RAD) {
            /* Not capacitive: cos(phi) stays 1 (conservative) while it is confirmed. */
            if (++b->lag_high_n >= LAG_HIGH_SAMPLES && !b->gate_dropping) latch(b, N21_FAULT_PHASE);
        } else if (!b->gate_dropping) {
            latch(b, N21_FAULT_PHASE);
        }
    }

    if (b->samples % REF_REFRESH_SAMPLES == REF_REFRESH_SAMPLES / 2) u15_other(b, now); /* never beside a reference read */

    b->half_live = b->half_live && b->pads_live;
    b->half_idle = b->half_idle && !b->gate_on;
    bool good = !invalid && b->fault == N21_FAULT_NONE && isfinite(bus) && isfinite(rms);
    if (good) {
        input_sample_t s = {.bus_v = bus, .tank_rms_a = rms, .cos_phi = cos_phi};
        n21_half_add(&b->half, now, &s);
        n21_half_note(&b->half, b->cycle_hz, phi_valid, phi, fabsf(ct_a));
    } else {
        b->half.broken = true;  /* a half with a bad sample never closes */
    }
    b->invalid = invalid;
    b->invalid_pending |= invalid;
    b->samples++;
#if CONFIG_TEMPER_BENCH_EDGE
    if (!isfinite(bus) || bus < EDGE_BUS_DEAD_V || (b->have_sample && now - b->last_sample_us > EDGE_BUS_GAP_US)) b->edge_bus_was_dead = true;
#endif
    b->last_sample_us = now;
    b->have_sample = true;
    b->tm.bus_v = bus;
    b->tm.ct_mon_a = ct_a;
    b->tm.tank_rms_a = rms;
    b->tm.cos_phi = cos_phi;
    b->tm.phi_rad = phi;
    b->tm.v3v3 = v3;
    b->tm.vbus_mv = vbus_mv;
    b->tm.ct_mon_mv = ct_mv;
    b->tm.sample_us = now;
    b->tm.sample_invalid = invalid;
    unlock(b);
}

/* ------------------------------------------------------------------ control context */
static void capture(n21_binding_t *b, uint64_t now, const n21_status_rb_t *s, bridge_feedback_t *f)
{
    n21_pwm_capture_t cap;
    memset(&cap, 0, sizeof cap);
    cap.t_us = now;
    if (b->pads_live && !b->ops.pwm_capture(b->ops.ctx, &cap)) memset(cap.out, 0, sizeof cap.out);
    n21_feedback_from_capture(&cap, s, ++b->serial, f);
}

static bool line_ready(const n21_binding_t *b, uint64_t now)
{
    return b->agg.halves > 0 && now >= b->agg.last_end_us && now - b->agg.last_end_us <= LINE_FRESH_US;
}

/* Under the lock, once per control tick. A gap in the mains can let K1 go while the 5 V behind BUS_FAULT holds on. The supply may
 * then need its whole set-up time again, so K1 counts as open until K1_AFTER_LINE_US of good line. */
static void k1_line(n21_binding_t *b, uint64_t now)
{
    const n21_half_result_t *h = &b->tm.last_half;
    bool good = b->zc.locked && b->tm.have_half && now >= h->end_us && now - h->end_us <= LINE_FRESH_US &&
                b->tm.halves_bad == b->k1_bad && h->line_rms_v >= K1_LINE_V;
    b->k1_bad = b->tm.halves_bad;
    if (b->k2.state != RELAY24_ON) b->k1_line_us = 0; /* no bus reading without the 24 V: until then K2's proof watches the mains */
    else if (!good) b->k1_line_us = now + K1_AFTER_LINE_US;
}

static bool sample_fresh(const n21_binding_t *b, uint64_t now)
{
    return b->have_sample && now >= b->last_sample_us && now - b->last_sample_us <= b->cfg.sample_max_age_us;
}

/* Under the binding lock. A good 625 us acquisition cannot erase an invalid
 * sample before the 10 ms control tick. A still-invalid sample stays invalid. */
static bool adc_ready(n21_binding_t *b, uint64_t now)
{
    bool ok = !b->invalid && !b->invalid_pending && sample_fresh(b, now);
    b->invalid_pending = false;
    return ok;
}

/* A LINE_ZC pulse that never ends is a dead line, before the estimator drops its lock. */
static n21_line_loss_t line_loss(const n21_binding_t *b, uint64_t now)
{
    bool dead = !b->zc.locked || (b->zc.high && now - b->zc.rise_us > b->cfg.line_zc.max_width_us);
    return dead ? N21_LINE_LOST : N21_LINE_LOW;
}

static bool report(n21_binding_t *b, uint64_t now, bool *line, float *v, float *a, float *w)
{
    if (!n21_line_report(&b->agg, b->pan_model_w, b->cfg.startup_budget_w, v, a, w)) return false;
    memset(&b->agg, 0, sizeof b->agg);
    b->last_report_us = now;
    *line = true;
    return true;
}

#if CONFIG_TEMPER_LINE_PAUSE
/* The line alone is lost: wait for it, unless there were too many. The adapter takes gate and pads down in this same tick. */
static bool pause_begin(n21_binding_t *b, uint64_t now)
{
    uint64_t *slot = &b->pause_us[b->pauses % LINE_PAUSE_TRIES];
    if (b->pauses >= LINE_PAUSE_TRIES && now - *slot < LINE_PAUSE_WINDOW_US) return false;
    *slot = now;
    b->pauses++;
    b->line_paused = true;
    b->armed_line = false;
    b->pause_ok = b->tm.halves_ok;
    b->pause_bad = b->tm.halves_bad;
    /* The next start is a first start: top frequency, whatever the cycle was. */
    tank_freq_reset(&b->tf, &b->cfg.freq);
    b->freq_cmd_hz = b->cfg.freq.f_max_hz;
    b->programmed = false;
    return true;
}
/* false: something else is wrong, or it took too long. *ready: the line has been good for long enough to arm. */
static bool pause_step(n21_binding_t *b, uint64_t now, const n21_status_rb_t *s, bool *ready)
{
    uint64_t since = b->pause_us[(b->pauses - 1u) % LINE_PAUSE_TRIES];
    if (now - since > LINE_PAUSE_MAX_US) return false;
    n21_line_loss_t was = b->tm.line_loss;
    b->tm.line_loss = N21_LINE_OK; /* what stops it from here on is not the line */
    if (!adc_ready(b, now) || !interlock_healthy(b, s) || s->trip_input) return false;
    const n21_half_result_t *h = &b->tm.last_half;
    /* Current with the gates off, once the coil's own has died down: a stage that stays on. */
    if (now - since > LINE_PAUSE_QUIET_US && (b->tm.tank_rms_a > LINE_PAUSE_NO_COIL_A ||
        (h->end_us > since + LINE_PAUSE_QUIET_US + 8834u && h->est.tank_rms_a > LINE_PAUSE_NO_COIL_A))) return false;
    b->tm.line_loss = was;
    if (!b->zc.locked || !line_ready(b, now) || b->tm.halves_bad != b->pause_bad || h->line_rms_v < LINE_PAUSE_BACK_V) {
        b->pause_ok = b->tm.halves_ok;
        b->pause_bad = b->tm.halves_bad;
        memset(&b->agg, 0, sizeof b->agg); /* the line record will hold the good halves only */
    }
    *ready &= b->tm.halves_ok - b->pause_ok >= LINE_PAUSE_GOOD_HALVES;
    return true;
}
static bool line_paused(void *ctx) { return n21_line_paused(ctx); }
#endif
bool n21_line_paused(const n21_binding_t *b)
{
#if CONFIG_TEMPER_LINE_PAUSE
    return b && b->line_paused;
#else
    (void)b;
    return false;
#endif
}

/* power_service_rest(). The latch, K2 and the stuck-stage check stay as they are. */
static bool rest(void *ctx, bool on)
{
    n21_binding_t *b = ctx;
    if (on) {
        pads_off(b);
        lock(b);
        b->armed_line = b->line_paused = false;
        memset(&b->agg, 0, sizeof b->agg);
        tank_freq_reset(&b->tf, &b->cfg.freq); /* the next start is a first start */
        unlock(b);
        b->freq_cmd_hz = b->cfg.freq.f_max_hz;
        b->programmed = false;
    }
    b->resting = on;
    return b->fault != N21_FAULT_HW;
}

static bool sample(void *ctx, uint32_t *now32, bridge_feedback_t *f, bool *line,
                   float *v, float *a, float *w)
{
    n21_binding_t *b = ctx;
    *line = false;
    uint64_t now = now_us(b);
    n21_status_rb_t s;
    if (!status(b, &s)) latch(b, N21_FAULT_HW);
    /* PERMIT high with RUN_EN low: the firmware gate can no longer remove permission (U37 output
     * stuck high, PERMIT shorted high). Latched before the bridge can arm or start. */
    else if (!b->gate_on && s.permit_rb) latch(b, N21_FAULT_HW);
    lock(b);
    k1_line(b, now);
    bool ok = true;
    bool may_arm = k1_shut(b, now);
#if CONFIG_TEMPER_LINE_PAUSE
    if (b->line_paused) ok = pause_step(b, now, &s, &may_arm);
#endif
    if (!ok || b->fault != N21_FAULT_NONE) {
        ok = false;
    } else if (b->resting) {
        (void)adc_ready(b, now); /* what the readings lost meanwhile is over with */
    } else if (!b->armed_line) {
        /* Pre-arm: the adapter has no line record, so power_service never reaches apply and the
         * pads stay low. Readback and invalid-sample conditions only delay arming here. */
        if (adc_ready(b, now) && may_arm && interlock_healthy(b, &s) && line_ready(b, now) && (b->wall_seen || !b->cfg.wall_sensor)) {
            if (!b->pads_live) {
                /* With the run gate low the drivers stay disabled (hardware gap H1 otherwise,
                 * where init has already refused to bind). */
                if (b->ops.run_gate == NULL || b->gate_on || !b->ops.pwm_outputs(b->ops.ctx, true)) {
                    latch(b, N21_FAULT_HW);
                    ok = false;
                } else {
                    b->pads_live = true;
                }
            }
            if (ok && report(b, now, line, v, a, w)) {
                b->armed_line = true;
#if CONFIG_TEMPER_LINE_PAUSE
                b->line_paused = false;
                b->tm.line_loss = N21_LINE_OK;
#endif
            }
        }
    } else if (!adc_ready(b, now) || !interlock_healthy(b, &s)) {
        ok = false;
    } else if (now - b->last_report_us >= REPORT_MIN_US) {
        if (!line_ready(b, now) || !report(b, now, line, v, a, w)) { /* LINE_ZC lost, or under 100 V */
            b->tm.line_loss = line_loss(b, now);
            if (b->pan_refusal == N21_PAN_K1_OPEN) latch(b, N21_FAULT_K1_OPEN); /* locked in any case: then name the part */
#if CONFIG_TEMPER_LINE_PAUSE
            ok = !s.trip_input && pause_begin(b, now);
#else
            ok = false;
#endif
        }
    }
    unlock(b);
    capture(b, now, &s, f);
    /* Timestamps come from the end of the hardware window. Compare against a later clock
     * reading, and reject a stalled window even if its completion timestamp looks fresh. */
    uint64_t observed = now_us(b);
    *now32 = (uint32_t)observed;
    if (observed < now || observed - now > b->cfg.capture_age_us) ok = false;
    return ok;
}

/* Control context, once per tick before fullbridge_apply: the loop target (f_max while the gate is
 * off), approached from the programmed frequency by at most step_up_hz. */
static uint32_t frequency(void *ctx, float requested_w)
{
    n21_binding_t *b = ctx;
    lock(b);
    b->request_w = isfinite(requested_w) && requested_w > 0 ? requested_w : 0.0f;
    /* Full power with a wall sensor: the 15 A decides, not an estimate that may read 10 % high. */
    if (b->cfg.wall_sensor && b->request_w >= b->cfg.max_power_w) b->request_w = 1.3f * b->cfg.max_power_w;
    uint32_t target = loop_active(b) ? b->tf.f_hz : b->cfg.freq.f_max_hz;
    b->freq_cmd_hz = tank_freq_slew(b->cycle_hz, target, b->cfg.freq.step_up_hz);
    uint32_t f = b->freq_cmd_hz;
    unlock(b);
    return f;
}

static bool apply_cycle(void *ctx, const bridge_cycle_t *c)
{
    n21_binding_t *b = ctx;
    const tank_freq_cfg_t *fc = &b->cfg.freq;
    /* Only the 180-degree plan of the frequency last handed out by frequency(), inside
     * [f_min, f_max] and at most one bounded step from the programmed cycle. */
    uint32_t f = b->freq_cmd_hz;
    bridge_cycle_t want;
    if (!c || f < fc->f_min_hz || f > fc->f_max_hz ||
        !bridge_plan_cycle(b->cfg.timer_hz, f, b->cfg.input_deadtime_ns, 1.0f, &want) || !cycle_equal(c, &want))
        return false;
    if (b->programmed && cycle_equal(c, &b->cycle)) return true;
    uint32_t step = f > b->cycle_hz ? f - b->cycle_hz : b->cycle_hz - f;
    if (b->programmed && step > fc->step_up_hz) return false;
    lock(b); /* the period and the CT_ZC phase reference change together */
    bool ok = b->pads_live ? (b->ops.pwm_update && b->ops.pwm_update(b->ops.ctx, c))
                           : b->ops.pwm_program(b->ops.ctx, c);
    if (ok) {
        b->cycle = *c;
        b->cycle_hz = f;
        b->phase.period_ticks = c->period;
        b->programmed = true;
    }
    unlock(b);
    return ok;
}

/* At least us since t0 on the binding's clock, yielding through ops.delay_us. False if the clock
 * does not advance (the wait cannot be proven). */
static bool wait_since(n21_binding_t *b, uint64_t t0, uint32_t us)
{
    for (unsigned k = 0; k < 8u; k++) {
        uint64_t el = now_us(b) - t0;
        if (el >= us) return true;
        b->ops.delay_us(b->ops.ctx, (uint32_t)(us - el));
    }
    return now_us(b) - t0 >= us;
}

/* Gate rise (header "Start sequence"). Entered with the gate off, the pads live (armed idle) and
 * the interlock healthy. true: running, or refused (gate off, pads back to idle, bias_refused).
 * false: a hardware or interlock fault, after which the adapter trips. */
static bool start_sequence(n21_binding_t *b)
{
    b->gate_rises++;
    /* 1. Pads forced low: no turn-off command reaches the CM detector while RUN_EN rises. */
    if (!b->ops.pwm_outputs(b->ops.ctx, false)) { pads_off(b); latch(b, N21_FAULT_HW); return false; }
    b->pads_live = false;
    /* 2. RUN_EN. */
    if (!gate_set(b, true)) { pads_off(b); latch(b, N21_FAULT_HW); return false; }
    /* 3. PERMIT up, the drivers enabled, BIAS_GOOD at J4.1. */
    if (!wait_since(b, b->gate_edge_us, b->cfg.start_check_us)) {
        pads_off(b);
        latch(b, N21_FAULT_HW);
        return false;
    }
    /* 4. The interlock still healthy with the gate on: PERMIT_RB high now. */
    n21_status_rb_t s;
    if (!status(b, &s) || !interlock_healthy(b, &s)) { pads_off(b); return false; }
    /* 5. B13 H2 check 2: BIAS_GOOD high (no input fitted: nothing to check). */
    bool high = true;
    if (b->ops.read_bias_good && !b->ops.read_bias_good(b->ops.ctx, &high)) high = false;
    if (!high) {
        /* Refused: RUN_EN down first, then the pads back to idle qualification. */
        if (!gate_set(b, false)) { pads_off(b); latch(b, N21_FAULT_HW); return false; }
        b->bias_refused = true;
    }
    /* 6. Pads released: only now (C39). */
    phase_hold(b);
    if (!b->ops.pwm_outputs(b->ops.ctx, true)) { pads_off(b); latch(b, N21_FAULT_HW); return false; }
    b->pads_live = true;
    return true;
}

static bool set_request(void *ctx, bool on)
{
    n21_binding_t *b = ctx;
    if (!on) {
        bool ok = !b->ops.run_gate || gate_set(b, false);
        b->gate_on = false;
        b->bias_refused = false; /* the request is withdrawn: the next one is a new start */
        /* A pan refusal needs the request itself withdrawn, not just the drive paused (header
         * "Pan refusals"): frequency() hands over the adapter's requested power every tick. */
        lock(b);
        if (b->request_w <= 0) b->pan_refusal = N21_PAN_OK;
        unlock(b);
        return ok;
    }
    lock(b);
    n21_pan_refusal_t refused = b->pan_refusal;
    unlock(b);
    if (refused != N21_PAN_OK) {
        /* Held refused, no fault: RUN_EN low, the pads stay in idle qualification. */
        bool ok = !b->gate_on || gate_set(b, false);
        b->gate_on = false;
        return ok;
    }
    n21_status_rb_t s;
    if (b->mode != N21_MODE_COMMISSIONED || !b->ops.run_gate || !b->pads_live || !b->armed_line ||
        b->fault != N21_FAULT_NONE || !status(b, &s) || !interlock_healthy(b, &s))
        return false;
    /* Refused start: RUN_EN stays low until the request is withdrawn (no retry per tick). */
    if (b->bias_refused) return true;
    if (b->gate_on) return gate_set(b, true);
    return start_sequence(b);
}

static void inhibit(void *ctx)
{
    pads_off((n21_binding_t *)ctx);
}

/* ------------------------------------------------------------------ init / API */
n21_init_t n21_binding_init(n21_binding_t *b, const n21_config_t *c, const n21_hw_ops_t *ops,
                            power_binding_t *out)
{
    if (out) memset(out, 0, sizeof *out);
    if (!b) return N21_INIT_ERROR;
    memset(b, 0, sizeof *b);
    atomic_init(&b->fault, N21_FAULT_NONE);
    atomic_init(&b->pads_live, false);
    atomic_init(&b->gate_on, false);
    atomic_init(&b->bias_refused, false);
    atomic_init(&b->bench_active, false);
    atomic_init(&b->gate_rises, 0);
    if (!ops || !ops->pwm_outputs) return N21_INIT_ERROR;
    b->ops = *ops;
    /* Safe state first, unconditionally. */
    if (ops->run_gate) (void)ops->run_gate(ops->ctx, false);
    if (!ops->pwm_outputs(ops->ctx, false)) return N21_INIT_ERROR;
    if (!c || !ops->now_us || !ops->pwm_program || !ops->pwm_capture || !ops->read_status ||
        !ops->interlock_reset_pulse || !ops->read_adc1 || !ops->read_ext_adc || !ops->read_ct_zc ||
        !ops->line_zc_edges || (c->wall_sensor && !ops->wall_half))
        return N21_INIT_ERROR;
    if (!ops->relay_24v || !ops->stage_record_read || !ops->stage_record_write || !ops->relay_24v(ops->ctx, false) ||
        !ops->read_status) return N21_INIT_ERROR;
    uint32_t verdict = 0;
    if (!ops->stage_record_read(ops->ctx, &verdict)) verdict = 0;
    b->stuck_on_record = verdict == N21_STAGE_STUCK;
    if (verdict != N21_STAGE_SOUND) latch(b, verdict == N21_STAGE_STUCK ? N21_FAULT_STAGE_FAILED : N21_FAULT_STAGE_UNKNOWN);
    b->cfg = *c;
    b->mode = c->mode;
    b->pan_model_w = c->max_power_w;
    b->init_us = ops->now_us(ops->ctx);
    b->aux_now_a = c->limits.aux_max_a; /* worst case until the blower schedule reports */
    b->tm.aux_a = b->aux_now_a;
    b->wall_cap_a = INFINITY;
    b->tm.wall_a = NAN;
    b->tm.wall_raw_a = NAN;
    line_zc_init(&b->zc, &c->line_zc);
    if (c->mode == N21_MODE_INHIBITED) {
        /* Telemetry only. Phase/limits still need a sane config to evaluate. */
        b->initialized = input_limits_config_ok(&c->limits) && c->acq_period_us > 0;
        return b->initialized ? N21_INIT_INHIBITED : N21_INIT_ERROR;
    }
    if (c->mode != N21_MODE_BENCH && c->mode != N21_MODE_COMMISSIONED) return N21_INIT_ERROR;
    if (!ops->delay_us) return N21_INIT_ERROR; /* the start sequence waits */
    if (!config_ok(c) || !bridge_plan_cycle(c->timer_hz, c->freq.f_max_hz, c->input_deadtime_ns, 1.0f, &b->cycle))
        return N21_INIT_ERROR;
    b->cycle_hz = b->freq_cmd_hz = c->freq.f_max_hz;
    tank_freq_reset(&b->tf, &c->freq);
    b->phase = (n21_phase_cfg_t){
        .period_ticks = b->cycle.period,
        .vsw_delay_ticks = ns_to_ticks(c->vsw_delay_ns, c->timer_hz),
        .ct_zc_delay_ticks = ns_to_ticks(c->ct_zc_delay_ns, c->timer_hz),
        .ct_zc_inverted = c->ct_zc_inverted,
        .min_lag_rad = c->min_lag_deg * 0.0174532925f,
    };
    if (c->mode == N21_MODE_COMMISSIONED) {
        if (!ops->run_gate) return N21_INIT_NO_RUN_GATE;
        if (!c->calibrated || !n21_vbus_qualified(c)) return N21_INIT_NOT_CALIBRATED;
        if (!ops->pwm_update) return N21_INIT_ERROR; /* the frequency loop needs live retiming */
    }
    if (!ops->pwm_program(ops->ctx, &b->cycle)) return N21_INIT_ERROR;
    b->programmed = true;
    b->initialized = true;
    if (c->mode == N21_MODE_BENCH) return N21_INIT_BENCH;
    if (!out) return N21_INIT_ERROR;
    out->config = (bridge_config_t){
        .timer_hz = c->timer_hz, .frequency_hz = c->freq.f_max_hz, .frequency_min_hz = c->freq.f_min_hz,
        .input_deadtime_ns = c->input_deadtime_ns, .capture_age_us = c->capture_age_us,
        .max_power_w = c->max_power_w, .inlet_target_a = c->inlet_target_a,
        .inlet_measured = c->wall_sensor,
        .auxiliary_reserve_w = c->auxiliary_reserve_w,
        .commissioned = true, /* reached only via MODE_COMMISSIONED + calibrated + run gate */
    };
    out->backend = (bridge_backend_t){apply_cycle, set_request, inhibit, b};
    out->sample = sample;
    out->frequency = frequency;
    out->rest = rest;
#if CONFIG_TEMPER_LINE_PAUSE
    out->line_paused = line_paused;
#endif
    out->context = b;
    /* burst stays zero-initialised: burst_enabled = false */
    return N21_INIT_BIND;
}

bool n21_set_pan_model(n21_binding_t *b, float w)
{
    if (!b || !isfinite(w) || w < 0) return false;
    lock(b);
    b->pan_model_w = fminf(w, b->cfg.max_power_w);
    unlock(b);
    return true;
}

bool n21_set_thermal_tank_limit(n21_binding_t *b, bool limited, float a)
{
    if (!b || (limited && !tank_ceiling_ok(a))) return false;
    lock(b);
    b->thermal_limited = limited;
    b->thermal_limit_a = limited ? a : 0.0f;
    unlock(b);
    return true;
}

void n21_set_wall_cap(n21_binding_t *b, float a)
{
    lock(b);
    b->wall_cap_a = a >= N21_WALL_CAP_MIN_A ? a : N21_WALL_CAP_MIN_A; /* a NAN too */
    unlock(b);
}

bool n21_set_aux_allowance(n21_binding_t *b, float a)
{
    if (!b) return false;
    uint64_t now = b->ops.now_us ? now_us(b) : 0;
    lock(b);
    b->aux_set_a = a;
    b->aux_set_us = now;
    b->have_aux = b->ops.now_us != NULL;
    unlock(b);
    return true;
}

bool n21_request_interlock_reset(n21_binding_t *b, bool confirmed)
{
    if (!b || !b->initialized || b->mode == N21_MODE_INHIBITED || !n21_vbus_qualified(&b->cfg) ||
        !confirmed || b->pads_live || b->gate_on || b->bench_active)
        return false;
    n21_status_rb_t s;
    if (!status(b, &s) || s.latch_ok || s.bus_fault || !s.rail_ok || !s.sup_run_ok) return false;
    if (b->k2.state != RELAY24_ON) return false;
    if (s.permit_rb) { latch(b, N21_FAULT_HW); return false; }
    if (b->mode == N21_MODE_BENCH) {
        bool bias = false;
        if (!b->ops.read_bias_good || !b->ops.read_bias_good(b->ops.ctx, &bias) || bias ||
            !b->ops.bench_permit || !b->ops.bench_permit()) return false;
    }
    lock(b);
    uint64_t now = now_us(b);
    bool valid = b->fault == N21_FAULT_NONE && adc_ready(b, now);
    unlock(b);
    if (!valid) return false;
    if (b->have_reset && now - b->last_reset_us < RESET_MIN_INTERVAL_US) return false;
    b->have_reset = true;
    b->last_reset_us = now;
    return b->ops.interlock_reset_pulse(b->ops.ctx);
}

n21_arm_t n21_arm_state(n21_binding_t *b)
{
    if (!b || !b->initialized || b->mode != N21_MODE_COMMISSIONED) return N21_ARM_NOT_USED;
    if (b->fault != N21_FAULT_NONE) return N21_ARM_BLOCKED;
    if (b->armed_line) return N21_ARM_ARMED;
    if (b->k2.state != RELAY24_ON) return N21_ARM_SOURCE_BAD;
    n21_status_rb_t s;
    lock(b);
    bool readings = !b->invalid && sample_fresh(b, now_us(b)); /* a reset would be refused without them */
    unlock(b);
    if (!readings || !status(b, &s) || s.bus_fault || !s.rail_ok || !s.sup_run_ok ||
        (!s.latch_ok && s.trip_input))
        return N21_ARM_SOURCE_BAD;
    return s.latch_ok ? N21_ARM_SETTLING : N21_ARM_NEEDS_RESET;
}

const char *n21_fault_name(n21_fault_t f)
{
    static const char *const NAME[] = {"none", "hardware", "bus over-range", "CT_MON", "tank peak", "RMS channel",
                                       "tank RMS", "phase", "CT_ZC stale", "PWM", "wall sensor",
                                       "power on while off",
                                       "RELAY K2 STUCK CLOSED", "POWER STAGE FAILED", "STAGE NOT RELEASED",
                                       N21_K1_OPEN_WORDS,
    };
    return (unsigned)f < sizeof NAME / sizeof NAME[0] ? NAME[f] : "?";
}

bool n21_u15(n21_binding_t *b, n21_u15_t *out)
{
    if (!b || !out) return false;
    lock(b);
    memcpy(out->code, b->u15_code, sizeof out->code);
    out->code[CTRL_U15_CH_REF] = b->ref_code;
    out->oldest_us = UINT64_MAX;
    for (unsigned k = 0; k < U15_OTHERS; k++)
        if (b->u15_us[U15_OTHER[k]] < out->oldest_us) out->oldest_us = b->u15_us[U15_OTHER[k]];
    uint32_t sum = 0;
    for (unsigned k = 0; k < 16u; k++) sum += b->u15_rim[k];
    out->rim_mean = b->u15_rims >= 16u ? (float)sum / 16.0f : NAN;
    unlock(b);
    return true;
}

void n21_telemetry(n21_binding_t *b, n21_telemetry_t *t)
{
    if (!b || !t) return;
    lock(b);
    *t = b->tm;
    t->fault = b->fault;
    t->pads_live = b->pads_live;
    t->gate_on = b->gate_on;
    t->armed_line = b->armed_line;
    t->bench_active = b->bench_active;
    t->bias_refused = b->bias_refused;
    t->pan_refusal = b->pan_refusal;
    t->gate_edge_us = b->gate_edge_us;
    t->gate_rises = b->gate_rises;
    t->freq_hz = b->cycle_hz;
    t->freq_target_hz = b->tf.f_hz;
    t->floor_hz = b->tf.floor_hz;
    t->f_res_hz = b->tf.f_res_hz;
    t->q = b->tf.q;
    t->ceiling_eff_a = b->tf.ceiling_eff_a;
    t->pan_present = b->tf.pan_present;
    uint64_t now = now_us(b), end = b->tm.last_half.end_us;
    t->pan_seen = b->tf.pan_seen && loop_active(b) && !b->invalid && b->tm.have_half && now >= end &&
                  now - end <= LINE_FRESH_US;
    t->pan_r_ohm = b->tf.r_ohm;
    t->freq_reason = b->tf.reason;
    unlock(b);
}

#define STORE_TRIES 5u
void n21_relay_tick(n21_binding_t *b)
{
    if (!b || !b->initialized) return;
    n21_status_rb_t s;
    bool read = status(b, &s);
    uint64_t now = now_us(b);
    lock(b);
    bool fresh = sample_fresh(b, now) && isfinite(b->tm.vbus_mv);
    /* The bench steps feed the 24 V supply from a DC source, without mains: no line pulses, and no halves to judge. These two
     * modes never bind the adapter. So K2 is tried without a line, again every RELAY24_RETRY_US. */
    bool bench = b->mode != N21_MODE_COMMISSIONED, no_line = bench && !b->zc.locked;
    relay24_in_t in = {
        .now_us = now, .mains = b->zc.locked || bench, .bench = bench,
        .checks = read && s.rail_ok && s.sup_run_ok && !s.trip_input && b->fault == N21_FAULT_NONE && (b->wall_seen || no_line) &&
                  now - b->init_us > WALL_SETTLE_US && (b->quiet_n >= OFF_FAULT_HALVES || no_line),
        .bus_fault = s.bus_fault,
        .bus_seen = fresh && b->tm.vbus_mv >= N21_VBUS_INVALID_MV, .surge = fresh && b->tm.vbus_mv >= N21_VBUS_OVERRANGE_MV,
        .stuck = b->fault == N21_FAULT_STUCK_ON, .still_on = b->tm.still_on,
    };
    unlock(b);
    bool was = b->k2_closed, close = relay24_step(&b->k2, &in);
    /* K2 never opens under a running bridge: RUN_EN low, pads off, then the pin. relay24.c opens it only for a stuck stage, 0.3 s
     * after that stop, or before anything could arm. This is the net under it. */
    if (!close && (b->gate_on || b->pads_live)) { pads_off(b); latch(b, N21_FAULT_HW); }
    if (!b->ops.relay_24v(b->ops.ctx, close)) {
        pads_off(b);
        latch(b, N21_FAULT_HW);
        (void)b->ops.relay_24v(b->ops.ctx, false);
        close = false;
    }
    if (close != was) {
        b->k2_closed = close;
        lock(b);
        b->k2_moved_us = now;
        unlock(b);
    }
    if (b->k2.why == RELAY24_WELDED) latch(b, N21_FAULT_K2_WELDED);
    /* Once per fault, with RUN_EN and the PWM low. A failed write is repeated a few times: K2 is open or opens without it. */
    if ((in.stuck || in.still_on) && !b->stuck_stored && b->store_tries < STORE_TRIES &&
        (!b->store_tries || now - b->store_us >= 1000000u)) {
        b->store_tries++;
        b->store_us = now;
        b->stuck_stored = b->ops.stage_record_write(b->ops.ctx, N21_STAGE_STUCK);
    }
    lock(b);
    b->tm.k2 = b->k2.state;
    b->tm.k2_why = b->k2.why;
    b->tm.k2_closings = b->k2.closings;
    b->tm.stage_writes = b->store_tries;
    unlock(b);
}

bool n21_stage_repaired(n21_binding_t *b, bool replaced)
{
    if (!b || !b->initialized) return false;
    lock(b);
    bool seen = b->fault == N21_FAULT_STUCK_ON || b->tm.still_on;
    unlock(b);
    if (b->stuck_on_record && !replaced) return false;
    return !seen && b->ops.stage_record_write(b->ops.ctx, N21_STAGE_SOUND);
}

/* BENCH has no bound adapter. POST must still measure real pad timing. Only the control
 * task calls this, and only after the operator requests the diagnostic with RUN_EN down. */
bool n21_bench_qualify(n21_binding_t *b, bool confirmed)
{
    if (!b || !confirmed || !b->initialized || !b->programmed || b->mode != N21_MODE_BENCH ||
        b->bench_active || b->gate_on || b->pads_live || b->fault || !b->ops.run_gate ||
        !b->ops.bench_guard) return false;
    n21_status_rb_t s;
    if (!gate_set(b, false) || !status(b, &s) || s.permit_rb) return false;
    uint64_t start = now_us(b);
    if (!b->ops.bench_guard(b->ops.ctx, 10)) return false;
    if (now_us(b) - start > b->cfg.capture_age_us) { n21_bench_stop(b); return false; }
    b->pads_live = b->ops.pwm_outputs(b->ops.ctx, true);
    bridge_feedback_t f;
    capture(b, start, &s, &f);
    pads_off(b);
    bool ok = b->ops.bench_guard(b->ops.ctx, 0) && now_us(b) - start <= b->cfg.capture_age_us &&
              status(b, &s) && !s.permit_rb && n21_capture_matches(&b->cycle, &f);
    if (!ok) latch(b, N21_FAULT_PWM);
    return ok && !b->fault;
}

static bool bench_ready(n21_binding_t *b)
{
    if (!b->ops.bench_permit || !b->ops.bench_permit()) return false;
    n21_status_rb_t s;
    if (!status(b, &s) || !interlock_healthy(b, &s) || !k1_shut(b, now_us(b))) return false;
    bool bias = false;
    if (!b->ops.read_bias_good || !b->ops.read_bias_good(b->ops.ctx, &bias) || bias != b->gate_on)
        return false;
    lock(b);
    bool ok = !b->fault && adc_ready(b, now_us(b));
    unlock(b);
    return ok;
}

bool n21_bench_cutoff(const n21_hw_ops_t *ops)
{
    bool gate = ops->run_gate(ops->ctx, false);
    bool pads = ops->pwm_outputs(ops->ctx, false);
    return gate && pads;
}

bool n21_bench_start(n21_binding_t *b, uint32_t ms, bool confirmed)
{
#if CONFIG_TEMPER_BENCH_EDGE
    (void)b; (void)ms; (void)confirmed;
    return false; /* this image has no running bridge */
#endif
    if (!b || !b->initialized || b->mode != N21_MODE_BENCH || !confirmed || b->bench_active ||
        b->gate_on || b->pads_live || !b->ops.run_gate || !b->ops.bench_guard ||
        !n21_vbus_qualified(&b->cfg) ||
        b->fault != N21_FAULT_NONE || !b->programmed || ms == 0 || ms > b->cfg.bench_max_ms)
        return false;
    n21_status_rb_t s;
    if (!status(b, &s)) return false;
    if (s.permit_rb) { latch(b, N21_FAULT_HW); return false; }
    if (!bench_ready(b)) return false;
    /* Guard the gate rise itself as well as the pulse. No unbounded start wait or
     * re-dating the deadline after an interrupted start. */
    b->bench_until_us = now_us(b) + (uint64_t)ms * 1000u;
    if (!b->ops.bench_guard(b->ops.ctx, ms) || !bench_ready(b) || now_us(b) >= b->bench_until_us ||
        !gate_set(b, true) || !wait_since(b, b->gate_edge_us, b->cfg.start_check_us) ||
        !bench_ready(b) || now_us(b) >= b->bench_until_us || (phase_hold(b), false) ||
        !b->ops.pwm_outputs(b->ops.ctx, true) || !bench_ready(b) ||
        now_us(b) >= b->bench_until_us) {
        n21_bench_stop(b);
        latch(b, N21_FAULT_HW);
        return false;
    }
    b->pads_live = true;
    b->bench_active = true;
    return true;
}

void n21_bench_stop(n21_binding_t *b)
{
    if (!b) return;
    pads_off(b);
    if (b->ops.bench_guard && !b->ops.bench_guard(b->ops.ctx, 0)) latch(b, N21_FAULT_HW);
    b->bench_active = false;
}

bool n21_bench_poll(n21_binding_t *b)
{
    if (!b || !b->bench_active) return false;
    uint64_t now = now_us(b);
    n21_status_rb_t s;
    if (now >= b->bench_until_us) { n21_bench_stop(b); return false; }
    bool ok = status(b, &s) && interlock_healthy(b, &s);
    bridge_feedback_t f;
    capture(b, now, &s, &f);
    if (now_us(b) >= b->bench_until_us) { n21_bench_stop(b); return false; }
    if (!ok) latch(b, N21_FAULT_HW);
    else if (!n21_capture_matches(&b->cycle, &f)) latch(b, N21_FAULT_PWM);
    if (now_us(b) - now > b->cfg.capture_age_us || !bench_ready(b)) {
        latch(b, N21_FAULT_HW);
        n21_bench_stop(b);
        return false;
    }
    return true;
}

#if CONFIG_TEMPER_BENCH_EDGE
#if CONFIG_TEMPER_POWER_MODE_COMMISSIONED
#error "TEMPER_BENCH_EDGE is for the bench-edge image only"
#endif
/* The trial: the shot itself, with RUN_EN low, so the drivers are disabled. */
static bool edge_trial(n21_binding_t *b, const edge_plan_t *p)
{
    n21_status_rb_t s;
    if (b->gate_on || !gate_set(b, false) || !status(b, &s) || s.permit_rb) return false;
    for (unsigned k = 0; k < 3u; k++) { /* a look that began too late says nothing: again */
        edge_seen_t seen = {0};
        uint32_t cut;
        const bool fired = b->ops.edge_fire(b->ops.ctx, p, false, &seen);
        const edge_verdict_t v = edge_judge(p, false, &seen, &cut);
        if (seen.slowest_ns > b->edge_look_ns) b->edge_look_ns = seen.slowest_ns;
        if (!fired) return false;
        if (v == EDGE_AS_ORDERED) return true;
        if (v == EDGE_WRONG) { pads_off(b); latch(b, N21_FAULT_PWM); return false; }
    }
    return false;
}

static bool edge_ready(const n21_binding_t *b, bool confirmed)
{
    return b && confirmed && b->initialized && b->mode == N21_MODE_BENCH && !b->bench_active && !b->gate_on && !b->pads_live &&
           b->ops.run_gate && b->ops.bench_guard && b->ops.edge_fire && b->ops.line_dark;
}

bool n21_edge_qualify(n21_binding_t *b, bool confirmed, edge_result_t *why)
{
    *why = EDGE_NO_IMAGE_STATE;
    if (!edge_ready(b, confirmed)) return false;
    *why = EDGE_NO_FAULT;
    if (b->fault != N21_FAULT_NONE) return false;
    /* A dead bus proves that the mains are off, whatever their zero detector says: with K1 shut they hold the bus near 170 V. Through R147,
     * with K1 open, they would too, but not with F3 blown. */
    *why = EDGE_NO_DEAD_BUS;
    lock(b);
    const bool dead = n21_vbus_qualified(&b->cfg) && adc_ready(b, now_us(b)) && isfinite(b->tm.bus_v) && fabsf(b->tm.bus_v) < EDGE_BUS_DEAD_V;
    unlock(b);
    if (!dead || !k1_shut(b, now_us(b))) return false;
    *why = EDGE_NO_TRIAL;
    for (uint8_t q = 0; q < EDGE_PADS; q++) {
        edge_plan_t p;
        const edge_order_t o = {.pad = q, .volt = 0, .amp = EDGE_AMPS - 1u}; /* the longest there is */
        if (!edge_plan(&o, &p) || !edge_trial(b, &p)) return false;
    }
    return b->fault == N21_FAULT_NONE;
}

/* The mains by their zero detector: pulses for as long as they are there. The other sign of them is a bus over EDGE_BUS_MAX_V. */
static edge_result_t edge_no_mains(n21_binding_t *b)
{
    lock(b);
    const uint64_t now = now_us(b), last = b->line_edge_us;
    const bool seen = b->zc.locked || (last && now - last < EDGE_LINE_QUIET_US);
    unlock(b);
    if (seen) return EDGE_NO_MAINS;
    return b->ops.line_dark(b->ops.ctx) ? EDGE_FIRED : EDGE_NO_LINE_SENSE;
}

static bool edge_bus_ok(n21_binding_t *b, const edge_order_t *o)
{
    lock(b);
    const float bus = b->tm.bus_v, want = EDGE_VOLT[o->volt];
    const bool ok = adc_ready(b, now_us(b)) && isfinite(bus) && bus <= EDGE_BUS_MAX_V && fabsf(bus - want) <= EDGE_BUS_TOL * want;
    unlock(b);
    return ok;
}

edge_result_t n21_edge_fire(n21_binding_t *b, const edge_order_t *o, bool confirmed, uint32_t *cut_ns)
{
    edge_plan_t p;
    *cut_ns = 0;
    if (!edge_ready(b, confirmed) || !n21_vbus_qualified(&b->cfg) || !edge_plan(o, &p)) return EDGE_NO_IMAGE_STATE;
    if (b->fault != N21_FAULT_NONE) return EDGE_NO_FAULT;
    if (now_us(b) - (b->edge_last_us ? b->edge_last_us : b->init_us) < EDGE_WAIT_US) return EDGE_NO_WAIT;
    lock(b);
    const bool high = isfinite(b->tm.bus_v) && b->tm.bus_v > EDGE_BUS_MAX_V, was_dead = b->edge_bus_was_dead;
    b->edge_bus_was_dead = false;
    unlock(b);
    if (was_dead) b->edge_ladder = (edge_ladder_t){0};
    if (high) return EDGE_NO_HIGH_BUS;
    if (!edge_ladder_allows(&b->edge_ladder, o)) return EDGE_NO_LADDER;
    edge_result_t r = edge_no_mains(b);
    if (r != EDGE_FIRED) return r;
    if (!edge_bus_ok(b, o)) return EDGE_NO_BUS;
    n21_status_rb_t s;
    if (!status(b, &s)) return EDGE_NO_INTERLOCK;
    if (s.permit_rb) { latch(b, N21_FAULT_HW); return EDGE_NO_INTERLOCK; }
    if (!bench_ready(b)) return EDGE_NO_INTERLOCK;
    if (!edge_trial(b, &p)) return EDGE_NO_TRIAL;
    /* From here on a try counts as a shot, whatever comes of it. The timer task takes RUN_EN and the pads down after EDGE_GUARD_MS. */
    b->edge_last_us = now_us(b);
    const uint64_t until = b->edge_last_us + EDGE_GUARD_MS * 1000u;
    edge_seen_t seen = {0};
    bool up = b->ops.bench_guard(b->ops.ctx, EDGE_GUARD_MS) && gate_set(b, true) && wait_since(b, b->gate_edge_us, b->cfg.start_check_us) &&
              bench_ready(b) && edge_no_mains(b) == EDGE_FIRED && edge_bus_ok(b, o) && now_us(b) + 1000u < until;
    const bool fired = up && b->ops.edge_fire(b->ops.ctx, &p, true, &seen);
    n21_bench_stop(b); /* RUN_EN, then the pads, then the timer */
    if (seen.slowest_ns > b->edge_look_ns) b->edge_look_ns = seen.slowest_ns;
    if (!fired) { latch(b, N21_FAULT_HW); return EDGE_NO_START; }
    switch (edge_judge(&p, true, &seen, cut_ns)) {
    case EDGE_AS_ORDERED: break;
    case EDGE_NOT_SEEN: return b->fault == N21_FAULT_NONE ? EDGE_FIRED_UNSEEN : EDGE_FIRED_CUT;
    case EDGE_CUT: latch(b, N21_FAULT_HW); return EDGE_FIRED_CUT;
    case EDGE_WRONG:
    default: latch(b, N21_FAULT_PWM); return EDGE_FIRED_WRONG;
    }
    if (b->fault != N21_FAULT_NONE) return EDGE_FIRED_CUT; /* the measuring task stopped it: `diag power` names the fault */
    edge_ladder_done(&b->edge_ladder, o);
    return EDGE_FIRED;
}
#endif
