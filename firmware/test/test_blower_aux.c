/* Stage-16 blower supply PS3: the inlet allowance scheduled from the blower drive (blower_aux.c),
 * power-stage DECISIONS 16 and stage-16 PLAN section 5 (budget16.py). Assertions are the oracle
 * (built with -UNDEBUG).
 *  - the model against its sources: the C28 drive map (recomputed over its corners), Delta's
 *    32.4 W maximum, MPM-65 efficiency, and the temper-aux-load-r1 worst-corner inlet-RMS
 *    increments (aux-load.json) at every duty, which the allowance must cover;
 *  - the allowance at blower off / slowest / typical / fan-law cap / full / unknown;
 *  - the schedule: allowance first on a speed-up, at once on a fault, released late on a
 *    slow-down, worst case on every unknown;
 *  - closed loop with the real frequency loop (tank_freq.c) on a first-harmonic RLC pan held at the
 *    inlet limit: a blower step-up never takes the real inlet over 13.5 A, never puts the PS3 draw
 *    above the allowance in force, and never trips the adapter's 15 A bound;
 *  - the tank hold at typical and full blower, 108 / 120 / 132 V;
 *  - C33: BLW_PG = 0 (PS3 absent) never lowers the allowance. */
#include "blower_aux.h"
#include "input_limits.h"
#include "tank_freq.h"
#include "thermal_mgmt.h"
#include <assert.h>
#include <math.h>
#include <stdio.h>

static unsigned tests;
#define NEAR(a, b, tol) (fabs((double)(a) - (double)(b)) <= (tol))
#define PI 3.14159265358979

static blower_aux_cfg_t C;

/* The 12 V buck's output over its corners. Controller R2: 140 k over R24 10.0 k, VFB 0.788-0.812 V, 0.1 %. */
static double vout_corner_max(void)
{
    double hi = -1e9;
    for (unsigned m = 0; m < 8; m++) {
        double vfb = (m & 1u) ? 0.812 : 0.788;
        double rt = 140e3 * ((m & 2u) ? 1.001 : 0.999), rb = 10.0e3 * ((m & 4u) ? 1.001 : 0.999);
        double v = vfb * (1 + rt / rb);
        if (v > hi) hi = v;
    }
    return hi;
}

/* ------------------------------------------------------------------ model */
static void test_config(void)
{
    assert(blower_aux_config_ok(&C) && !blower_aux_config_ok(NULL));
    blower_aux_cfg_t b = C; b.ps3_pf = 0; assert(!blower_aux_config_ok(&b));
    b = C; b.ps3_eta = 1.2f; assert(!blower_aux_config_ok(&b));
    b = C; b.fan_law_exp = NAN; assert(!blower_aux_config_ok(&b));
    b = C; b.idle_a = -0.1f; assert(!blower_aux_config_ok(&b));
    b = C; b.urgent_a_per_s = 1.0f; assert(!blower_aux_config_ok(&b));    /* urgent >= normal rise */
    b = C; b.lead_ms = 50u; assert(!blower_aux_config_ok(&b));            /* < one blower tick */
    b = C; b.p_rated_max_w = 300.0f; assert(!blower_aux_config_ok(&b));   /* worst case >= 5 A (6.07) */
    b = C; b.p_rated_max_w = 200.0f; assert(blower_aux_config_ok(&b));    /* 3.87 A: under the cap */
    /* Off is confirmed against the stall threshold the blower controller uses. */
    assert(C.off_rpm == BLOWER_STALL_RPM);
    /* input_limits takes its static part and its worst case from here. */
    input_limits_cfg_t l = input_limits_native21();
    assert(input_limits_config_ok(&l));
    assert(l.aux_min_a == C.base_a && l.aux_min_a == 0.26f);
    assert(NEAR(l.aux_max_a, blower_aux_worst_a(&C), 1e-6));
    input_limits_cfg_t bad = l; bad.aux_min_a = l.aux_max_a + 0.1f; assert(!input_limits_config_ok(&bad));
    bad = l; bad.aux_min_a = NAN; assert(!input_limits_config_ok(&bad));
    tests++;
}

static void test_model_sources(void)
{
    /* MPM-65-SPEC 2024-10-30 p.2: 92.5 % typ. less 5 points; effective PF 0.6762 at its lowest
     * (aux-load.json pf_eff_by_duty_before_rounding, full blower), rounded down. */
    assert(C.ps3_eta == 0.875f && C.ps3_pf == 0.67f && C.ps3_pf <= 0.6762f);
    /* The board's highest output is 12.20 V; the model's 12.40 V is above it. */
    assert(NEAR(vout_corner_max(), 12.20, 0.005) && C.vout_max_v > vout_corner_max());
    /* Anchor: Delta's maximum 32.4 W at 12 V -> 36 W out of PS3 -> 36 / (0.875 x 0.67 x 108 V). */
    assert(NEAR(blower_aux_ps3_model_a(&C, 12.0f), 36.0 / (0.875 * 0.67 * 108.0), 1e-4));
    /* Full blower at the 12.40 V corner: 35.7 W, 39.72 W into the buck (aux-load.json loads_W),
     * 0.627 A above base; worst case 0.887 A against the 0.8815 A modelled. */
    double p12 = 32.4 * pow(12.4 / 12.0, 3);
    assert(NEAR(p12, 35.75, 0.01) && NEAR(p12 / 0.9, 39.72, 0.005));
    assert(NEAR(blower_aux_ps3_model_a(&C, 12.40f), 0.6273, 0.0005));
    assert(NEAR(blower_aux_worst_a(&C), 0.887, 0.0005));
    /* Fan law V^3: half the voltage, an eighth of the current. */
    assert(NEAR(blower_aux_ps3_model_a(&C, 6.0f), blower_aux_ps3_model_a(&C, 12.0f) / 8, 1e-5));
    tests++;
}

/* temper-aux-load-r1 aux-load.json: the worst-corner increment of PS2 + PS3 to the inlet RMS at the hold point (108 V; max over
 * 108 / 120 / 132 V and the six module calibration variants) with the blower at 12.40 V, and with it off. */
#define AUX_LOAD_FULL_A 0.8815
#define AUX_LOAD_OFF_A 0.2538

static void test_aux_load_vectors(void)
{
    assert(C.base_a >= AUX_LOAD_OFF_A && blower_aux_level_a(&C, false) >= AUX_LOAD_OFF_A);
    assert(NEAR(blower_aux_worst_a(&C) - AUX_LOAD_FULL_A, 0.0055, 0.0005));
    tests++;
}

static void test_allowance_points(void)
{
    float off = blower_aux_level_a(&C, false);
    printf("  aux allowance: off %.3f, on %.3f A\n", (double)off, (double)blower_aux_worst_a(&C));
    assert(NEAR(off, 0.31, 1e-5));                       /* PS2 + PS3 logic + idle */
    assert(blower_aux_level_a(&C, true) == blower_aux_worst_a(&C));
    tests++;
}

/* ------------------------------------------------------------------ schedule */
static blower_aux_out_t tick(blower_aux_t *s, bool on, bool urgent, bool known, float rpm, uint32_t now)
{
    blower_aux_in_t in = {.on = on, .urgent = urgent, .known = known, .tach_rpm = rpm};
    blower_aux_out_t o = blower_aux_step(s, &C, &in, now);
    /* The invariant: the blower as applied never needs more than the allowance (fault path aside). */
    if (!urgent && known) assert(blower_aux_level_a(&C, o.on) <= o.allowance_a + 1e-5f);
    return o;
}

static void test_schedule(void)
{
    float worst = blower_aux_worst_a(&C), off = blower_aux_level_a(&C, false);
    blower_aux_t s;
    blower_aux_init(&s, &C);
    /* Boot: worst case, blower at its reset state (on). The first write is unknown. */
    blower_aux_out_t o = tick(&s, false, false, false, NAN, 0);
    assert(o.allowance_a == worst && !o.on);
    /* Off commanded but the tach has no reading yet, or still shows the blower turning: worst. */
    uint32_t t = 100;
    o = tick(&s, false, false, true, NAN, t);
    assert(o.target_a == worst && o.allowance_a == worst);
    o = tick(&s, false, false, true, 2500.0f, t += 100);
    assert(o.target_a == worst);
    /* Stopped: the allowance is released release_ms later, at fall_a_per_s. */
    o = tick(&s, false, false, true, 0.0f, t += 100);
    uint32_t t_stop = t;
    assert(o.target_a == off && o.allowance_a == worst);
    while (t - t_stop < C.release_ms) {
        o = tick(&s, false, false, true, 0.0f, t += 100);
        if (t - t_stop < C.release_ms) assert(o.allowance_a == worst);
    }
    for (unsigned n = 0; n < 40; n++) o = tick(&s, false, false, true, 0.0f, t += 100);
    assert(o.allowance_a == off);

    /* Start: the blower waits; the allowance rises at rise_a_per_s per tick and the blower starts lead_ms after it got there. */
    uint32_t t0 = t, t_reached = 0, t_on = 0;
    for (unsigned n = 0; n < 40; n++) {
        float before = s.allowance_a;
        o = tick(&s, true, false, true, 0.0f, t += 100);
        assert(o.allowance_a - before <= C.rise_a_per_s * 0.1f + 1e-5f);
        if (!t_reached && o.allowance_a >= worst) t_reached = t;
        if (!t_on && o.on) t_on = t;
        if (!o.on) assert(o.holding);
    }
    assert(t_reached && t_on && t_on - t_reached >= C.lead_ms && t_on - t_reached < C.lead_ms + 100);
    assert(o.on && o.allowance_a == worst && !o.holding);
    printf("  start: allowance %.2f -> %.2f A in %u ms, blower released at %u ms\n",
           (double)off, (double)worst, (unsigned)(t_reached - t0), (unsigned)(t_on - t0));

    /* Off: at once, the allowance after the tach shows it stopped and release_ms. */
    o = tick(&s, false, false, true, 2000.0f, t += 100);
    assert(!o.on && o.allowance_a == worst);
    for (unsigned n = 0; n < 60; n++) o = tick(&s, false, false, true, 0.0f, t += 100);
    assert(o.allowance_a == off);
    /* Fault (urgent): on now, the allowance follows at urgent_a_per_s, no hold. */
    o = tick(&s, true, true, true, 0.0f, t += 100);
    assert(o.on && !o.holding && o.target_a == worst);
    for (unsigned n = 0; n < 2; n++) o = tick(&s, true, true, true, 1500.0f, t += 100);
    assert(o.allowance_a == worst);
    for (unsigned n = 0; n < 60; n++) o = tick(&s, false, false, true, 0.0f, t += 100);
    assert(o.allowance_a == off);
    /* Unknown (failed write, or a stalled blower): worst case and no hold, whatever is commanded. */
    o = tick(&s, false, false, false, 0.0f, t += 100);
    assert(o.target_a == worst && o.allowance_a > off && !o.holding);
    for (unsigned n = 0; n < 2; n++) o = tick(&s, false, false, false, 0.0f, t += 100);
    assert(o.allowance_a == worst);
    /* A clock that jumps does not ramp more than one second's worth. */
    blower_aux_init(&s, &C);
    (void)tick(&s, false, false, true, 0.0f, 0);
    for (unsigned n = 0; n < 40; n++) (void)tick(&s, false, false, true, 0.0f, 1000u + 100u * n);
    assert(s.allowance_a == off);
    o = tick(&s, true, false, true, 0.0f, 0xFFFFFF00u);
    assert(o.allowance_a <= off + C.rise_a_per_s * 1.0f + 1e-5f && !o.on);
    tests++;
}

/* ------------------------------------------------------------------ closed loop */
/* First-harmonic series RLC (test_tank_freq.c's plant): the high-R pan whose 13.5 A inlet hold
 * binds first. Line 120 V; the power-stage estimate is exact here (est_error is the margin). */
typedef struct { double L, C, R, v1; } tank_t;
static const tank_t PAN = {.L = 55e-6, .C = 0.5e-6, .R = 3.5, .v1 = 108};
#define LINE_V 120.0
#define BASE_REAL_A 0.2538 /* PS2 + PS3 logic, worst corner (aux-load.json), under the 0.26 A base */

static double p_tank(uint32_t f)
{
    double w = 2 * PI * f, x = w * PAN.L - 1.0 / (w * PAN.C), i = PAN.v1 / hypot(PAN.R, x);
    return i * i * PAN.R;
}

typedef struct {
    double max_real_a, max_bound_a, min_margin_a; /* min over halves of in-force - (base + PS3) */
    double settled_bound_a;
    unsigned lead_halves; /* halves with the PS3 draw above the allowance in force */
} loop_result_t;

/* Settles at the inlet hold with the blower off (stopped), then commands it on (urgent or not)
 * and runs 6 s. gate=false applies the blower command at once while the allowance still rises
 * at rise_a_per_s (no allowance-first): the comparison that shows the gate matters. */
static loop_result_t run_step(bool urgent, bool gate)
{
    input_limits_cfg_t lim_cfg = input_limits_native21();
    tank_freq_cfg_t fc = tank_freq_default();
    tank_freq_t tf;
    tank_freq_reset(&tf, &fc);
    tank_freq_limits_t lim = {.ceiling_a = 24, .inlet_max_a = 13.5f, .peak_trip_a = tank_peak_trip_for(24),
                              .request_w = 1e6f};
    blower_aux_t s;
    blower_aux_init(&s, &C);
    float in_force = lim_cfg.aux_max_a, sched = lim_cfg.aux_max_a;
    bool on = false;
    loop_result_t r = {.min_margin_a = 1e9};
    const unsigned halves_per_tick = 12; /* 100 ms blower tick, 8.33 ms halves */
    const unsigned settle = 1200, total = settle + 720;
    for (unsigned h = 0; h < total; h++) {
        uint32_t now_ms = (uint32_t)(h * 1000.0 / 120.0);
        if (h % halves_per_tick == 0) {
            bool step = h >= settle;
            blower_aux_in_t in = {.on = step, .urgent = step && urgent,
                                  .known = true, .tach_rpm = (on ? 2000.0f : 0.0f)};
            blower_aux_out_t o = blower_aux_step(&s, &C, &in, now_ms);
            sched = o.allowance_a;
            on = gate ? o.on : in.on;
        }
        in_force = input_limits_aux_ramp(&lim_cfg, in_force, sched, 0.05f); /* n21 binding, per half */
        /* Plant, worst for the inlet: the blower draws its new (unmargined, max-anchored) power the
         * moment it is applied, with no spin-up. */
        double ps3 = on ? blower_aux_ps3_model_a(&C, C.vout_max_v) : 0.0;
        double p = p_tank(tf.f_hz), i_ps = p / lim_cfg.eta_min / LINE_V;
        double bound = i_ps * (1 + lim_cfg.est_error) + in_force;
        double real = i_ps + BASE_REAL_A + ps3;
        if (h >= settle) {
            if (real > r.max_real_a) r.max_real_a = real;
            if (bound > r.max_bound_a) r.max_bound_a = bound;
            double margin = in_force - (C.base_a + ps3);
            if (margin < r.min_margin_a) r.min_margin_a = margin;
            if (margin < 0) r.lead_halves++;
        } else if (h == settle - 1) {
            r.settled_bound_a = bound;
        }
        double w = 2 * PI * tf.f_hz, x = w * PAN.L - 1.0 / (w * PAN.C);
        double i = PAN.v1 / hypot(PAN.R, x);
        tank_freq_obs_t ob = {.valid = true, .phase_valid = true, .fit_ok = true, .f_hz = tf.f_hz,
                              .f_fit_hz = (float)tf.f_hz, .phi_rad = (float)atan2(x, PAN.R),
                              .tank_rms_a = (float)i, .inlet_a = (float)bound, .peak_a = (float)(2.17 * i),
                              .p_inv_w = (float)p, .p_in_w = (float)(p / lim_cfg.eta_min)};
        (void)tank_freq_step(&tf, &fc, &lim, &ob);
    }
    return r;
}

static void test_closed_loop_step_up(void)
{
    /* A normal start (fan law, allowance first). */
    {
        loop_result_t r = run_step(false, true);
        printf("  start: settled bound %.2f A; max bound %.3f A, max real inlet %.3f A, "
               "min allowance margin %+.3f A\n", r.settled_bound_a, r.max_bound_a,
               r.max_real_a, r.min_margin_a);
        assert(r.settled_bound_a > 13.0 && r.settled_bound_a <= 13.5 * 1.02);
        assert(r.min_margin_a >= -1e-5);              /* the fan never draws above the allowance */
        assert(r.max_real_a <= 13.5);                  /* the total is never exceeded */
        assert(r.max_bound_a < 15.0);                  /* the adapter's inlet trip never fires */
        assert(r.max_bound_a <= 13.5 * (1 + 0.02) + 0.06); /* loop band + one half of ramp */
    }
    /* Fault path (urgent): thermal safety first, so the blower goes to full at once and the
     * allowance follows (urgent_a_per_s, then the binding's 0.05 A per half): the PS3 draw leads
     * the allowance for <= 25 halves (0.21 s) with this instant-draw plant (a real blower takes
     * ~1 s to spin up). The real inlet is then covered by the estimator's own margin (e_est x
     * I_ps ~ 1.1 A): at most one PS3 step above a bound held at the 13.5 A band edge. */
    loop_result_t r = run_step(true, true);
    printf("  urgent step to full: max bound %.3f A, max real inlet %.3f A, PS3 above the allowance for "
           "%u halves (min margin %+.3f A)\n", r.max_bound_a, r.max_real_a, r.lead_halves, r.min_margin_a);
    assert(r.lead_halves <= 25 && r.max_bound_a < 15.0);
    assert(r.max_real_a <= 13.5 * 1.02 && r.max_real_a < 15.0);
    /* Without allowance-first the same start puts the fan above the allowance in force. */
    r = run_step(false, false);
    printf("  (no allowance-first: min allowance margin %+.3f A)\n", r.min_margin_a);
    assert(r.min_margin_a < -0.3);
    tests++;
}

/* ------------------------------------------------------------------ holds */
static void test_tank_hold(void)
{
    /* Power-stage hold = (13.5 - I_aux) / (1 + e_est); power available to the tank (inverter
     * fundamental, the estimator's p_inv) = hold x eta_min x V_line. Checked through the estimator
     * itself: a half drawing exactly the hold reports a 13.5 A bound. */
    input_limits_cfg_t l = input_limits_native21();
    const struct { const char *name; float aux; } st[] = {
        {"static part (PS2 + PS3 logic)", l.aux_min_a},
        {"blower off", blower_aux_level_a(&C, false)},
        {"blower on / unknown", l.aux_max_a},
    };
    const float lines[] = {108.0f, 120.0f, 132.0f};
    printf("  tank hold (13.5 A regulated, e_est %.0f %%, eta_min %.2f):\n", 100.0 * l.est_error, (double)l.eta_min);
    float hold_full = 0;
    for (unsigned k = 0; k < 3; k++) {
        float hold = (13.5f - st[k].aux) / (1 + l.est_error);
        printf("    %-36s I_aux %.3f A  hold %.2f A ", st[k].name, (double)st[k].aux, (double)hold);
        for (unsigned j = 0; j < 3; j++) {
            /* A flat half at V_line: p_inv = hold x eta x V. */
            input_sample_t smp[16];
            float p = hold * l.eta_min * lines[j];
            for (unsigned n = 0; n < 16; n++) smp[n] = (input_sample_t){lines[j], p / (0.900316316f * lines[j]), 1.0f, 0.0f};
            input_estimate_t e;
            assert(input_limits_half_cycle_aux(&l, smp, 16, lines[j], st[k].aux, &e));
            assert(NEAR(e.inlet_bound_a, 13.5, 2e-3) && NEAR(e.p_inv_w, p, 0.5));
            printf(" %3.0f V %5.0f W", (double)lines[j], (double)p);
        }
        printf("\n");
        if (k == 2) hold_full = hold;
    }
    float base_120 = (13.5f - l.aux_min_a) / 1.1f * 0.93f * 120.0f;
    /* temper-aux-load-r1 (s38 supplies, inlet-RMS increments): static 12.04 A / 1343 W at 120 V
     * (the IRM basis was 11.09 A / 1238 W), full blower 11.47 A / 1280 W (was 9.94 A / 1109 W). */
    assert(NEAR(base_120, 1343.3, 0.5));
    assert(NEAR(hold_full, 11.466, 0.002) && NEAR(hold_full * 0.93f * 120, 1279.6, 1.0));
    tests++;
}

/* Stage 16 C33: BLW_PG = 0 never lowers PS3's allowance. PS3's AC side can still draw with its
 * output failed (or BLW_PG can be wrong), so the schedule has no BLW_PG input at all: the glue
 * (thermal_io.c) runs it from the commanded drive with known = write ok && !stalled, exactly as
 * before C33. Here: a blower at a settled drive loses PS3 (tach 0, BLW_PG absent). Until the stall
 * the allowance holds the commanded level; at the stall ("PS3 absent") it goes to the worst case. */
static void test_ps3_absent_keeps_allowance(void)
{
    blower_ctrl_t bc;
    blower_ctrl_init(&bc);
    blower_aux_t s;
    blower_aux_init(&s, &C);
    uint16_t cnt = 0;
    uint32_t t = 0;
    blower_aux_out_t o = {0};
    blower_cmd_t cmd = {0};
    /* Settle: sink 90 C (fan on, below the 0.8 cap), PS3 present, blower turning. */
    for (unsigned n = 0; n < 200; n++, t += 100, cnt = (uint16_t)(cnt + 8)) {
        cmd = blower_ctrl_decide(&bc, 90.0f, 100.0f, false, 0.1f);
        blower_aux_in_t in = {.on = cmd.on, .urgent = false,
                              .known = !bc.stall.stalled, .tach_rpm = bc.tach.rpm};
        o = blower_aux_step(&s, &C, &in, t);
        blower_ctrl_finish(&bc, &cmd, o.on, 90.0f, 100.0f, true, cnt, t, 2);
        blower_ctrl_supply(&bc, &cmd, BLOWER_SUPPLY_PRESENT, t);
    }
    float settled = o.allowance_a, worst = blower_aux_worst_a(&C);
    assert(cmd.on && settled == worst && settled >= blower_aux_level_a(&C, true) - 1e-5f);
    /* PS3 lost: FG stops, BLW_PG absent. The allowance never falls below the settled level. */
    bool saw_diag = false;
    for (unsigned n = 0; n < 40; n++, t += 100) {
        cmd = blower_ctrl_decide(&bc, 90.0f, 100.0f, false, 0.1f);
        blower_aux_in_t in = {.on = cmd.on, .urgent = false,
                              .known = !bc.stall.stalled, .tach_rpm = bc.tach.rpm};
        o = blower_aux_step(&s, &C, &in, t);
        assert(o.allowance_a >= settled - 1e-5f);
        blower_ctrl_finish(&bc, &cmd, o.on, 90.0f, 100.0f, true, cnt, t, 2);
        blower_ctrl_supply(&bc, &cmd, BLOWER_SUPPLY_ABSENT, t);
        saw_diag = saw_diag || cmd.diag == BLOWER_DIAG_PS3_ABSENT;
    }
    assert(saw_diag && bc.stall.stalled && o.allowance_a == worst);
    tests++;
}

int main(void)
{
    C = blower_aux_native21();
    test_config();
    test_model_sources();
    test_aux_load_vectors();
    test_allowance_points();
    test_schedule();
    test_closed_loop_step_up();
    test_tank_hold();
    test_ps3_absent_keeps_allowance();
    printf("blower_aux: %u tests passed\n", tests);
    return 0;
}
