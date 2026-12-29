/* Native-21 binding: pure signal layer and the binding driven through power_service with a fake
 * HAL. Assertions are the oracle (built with -UNDEBUG). */
#include "n21_binding.h"
#include "controller_pins.h"
#include "../config.h" /* BIAS_GOOD_PERMIT_RISE_MS */
#include <assert.h>
#include <math.h>
#include <stdio.h>
#include <string.h>

/* Longest an empty coil may be driven: the approach plus the 2 s no-pan count. The bench cooker approaches in 125 Hz steps.
 * Both must stay under PAN_DETECT_TIMEOUT_MS (5000). */
#if CONFIG_TEMPER_BENCH_COOKER
#define NO_PAN_GONE_MS 4300
#define AUX_WORST_A 0.8603 /* its own two fans */
#define AUX_STEP_A 0.45f
#else
#define NO_PAN_GONE_MS 3500
#define AUX_WORST_A 0.887 /* the product blower */
#define AUX_STEP_A 0.8f
#endif

static unsigned tests;
#define NEAR(a, b, tol) (fabs((double)(a) - (double)(b)) <= (tol))

/* ============================================================ fake HAL */
/* Bus capacitors: C5 and C6, 10 uF each, and four of 0.1 uF. CMakeLists.txt also builds both ends of their 10 %. */
#ifndef BUS_F
#define BUS_F 20.4e-6
#endif
typedef struct {
    uint64_t now;
    bool pads_live, gate, has_gate, permit, bus_fault, rail_ok, sup_run_ok;
    bool status_fail, adc_fail, ext_fail, program_fail, outputs_fail, capture_skew;
    bool line_present, ct_zc_fail, acquiring, update_fail;
    float vbus_peak, tank_rms_on, lag_deg, ct_mon_extra_a, vbus_force_mv, ref_v3v3;
    uint16_t ref_code_force;
    bridge_cycle_t programmed;
    unsigned resets, programs, updates, outputs_on, outputs_off, gate_on_calls;
    uint32_t min_period, max_period;
    double max_update_hz;
    /* Optional first-harmonic series-RLC tank: when model_L > 0, the tank current and the lag
     * follow the programmed frequency (sample current = 0.9003 x bus / |Z|). */
    double model_L, model_C, model_R;
    float lag_error_deg; /* CT_ZC reading error, model only */
    double ms;           /* AD8436 averaging state (A^2) and its time */
    uint64_t ms_t, pads_rise_us;
    bool trip_input;
    uint64_t next_zero, ct_zc_age;
    /* CT_MON that follows the tank (default off: CT_MON idle). ct_scale: crest of the carrier
     * relative to sqrt2 x the envelope reading; ct_lock: every sample at the carrier crest (worst
     * case), else a quasi-random phase. rms_gain/rms_stuck: faults of the AD8436 chain only.
     * burst_period/burst_on: tank on for burst_on of every burst_period half cycles. edge_low: the
     * first and last ON half read at half scale (converter still settling). */
    bool ct_follow, ct_lock, rms_stuck, edge_low;
    float ct_scale, rms_gain;
    unsigned burst_period, burst_on;
    int pending; /* 0: next edge rise, 1: next edge fall */
    /* Interlock: permit = the latch (latch_ok). PERMIT_RB = latch AND RUN_EN (C23) unless U37 /
     * PERMIT is stuck. */
    bool permit_stuck_high, permit_stuck_low;
    bool real_latch; /* fake_power_up(): tripped at power-up and by every source, granted only by a reset */
    /* Power board BIAS_GOOD on J4.1, option P: bias_ok AND PERMIT, reaching VIH at GPIO35
     * bias_rise_us after RUN_EN rises (0.53 ms worst case, c50). */
    bool no_drive; /* the gate supplies are down: the drivers stay off, whatever RUN_EN and the pads say */
    bool bias_fitted, bias_ok, bias_stuck_high, bias_read_fail, bias_read_since_rise;
    bool guard_fail;
    uint64_t cutoff, observed_until;
    bool expire_on_guard, expire_on_outputs;
    unsigned capture_us, ct_us;
    uint32_t bias_rise_us;
    uint64_t gate_rise_us;
    unsigned bias_reads, delays;
    /* Wall sensor of s59: true wall current from the RLC pan's power; the reading is scaled, unplugged or missing. */
    double wall_scale, wall_idle_mv, wall_max, wall_settle_s;
    bool wall_none;
    wall_sum_t wall;
    wall_unfilter_t wall_unfilter;
    /* A kitchen's line instead of the ideal one, when line_amp is set: its height at any moment (1 = vbus_peak), a flat top
     * (crest over sine crest, 0 = none), the wiring's resistance, noise on the bus reading, and the bus capacitors, which
     * hold the crest while nothing draws. LINE_ZC rises when the line falls under 63 V, 1 ms before a zero at 120 V, and falls at
     * 63 V again; once low it takes 55 V to rise (U24 is a Schmitt buffer; the 8 V are assumed). */
    double (*line_amp)(uint64_t us);
    double flat, source_ohm, load_v, bus_noise, held_v, wall_mv;
    float stuck_a; /* coil current with the gates off: a stage that stays on */
    uint64_t scan_us;
    bool zc_high;
    uint16_t other[8];   /* U15's other inputs */
    unsigned ext_reads, other_reads, other_fail; /* other_fail: bit per channel */
    /* Power that still flows with RUN_EN low while the pads toggle (a driver that ignores its enable), watts. The coil reading
     * stays at zero: the second fault. film: the bus holds its peak while nothing draws, as BUS_F does. */
    bool stuck_hard;
    double stuck_w, film_v, wall_noise_a, dip;
    uint64_t film_t;
    bool film;
    /* What the current has to come through, when it is more than nothing: the wiring, and the soft start (R147, F3) while K1 is open.
     * The bus then sags under the load, and coil and wall currents with it. i2: 1 ms means of the square of the line current. */
    double series_ohm, half_sq, half_rms;
    unsigned half_n;
    double i2[8000], ms_sq;
    unsigned i2_n, ms_n;
    bool record;
} fake_t;
static fake_t F;
static n21_binding_t B;
/* Start-order breaches seen by the fake HAL, over the whole run (main() asserts zero):
 * RUN_EN rising while the pads are live (controller DECISIONS C39), and pads released with RUN_EN
 * up before the start check (start_check_us after the rise, and BIAS_GOOD read if fitted). */
static unsigned c39_gate_rise_with_pads_live, c39_pads_released_early;
static unsigned pads_low_under_gate; /* RUN_EN falls first, always: at each driver input a stop is one edge, not four */

static uint64_t f_now(void *c) {
    (void)c;
    return F.observed_until > F.now ? F.observed_until : F.now;
}
static bool f_guard(void *ctx, uint32_t ms)
{
    (void)ctx;
    if (F.guard_fail && ms) return false;
    F.cutoff = ms ? F.now + ms * 1000u : 0;
    if (ms && F.expire_on_guard) F.now = F.cutoff;
    return true;
}
static bool f_program(void *c, const bridge_cycle_t *k) { (void)c; F.programs++; F.programmed = *k; return !F.program_fail; }
static bool f_update(void *c, const bridge_cycle_t *k)
{
    (void)c;
    if (F.update_fail) return false;
    assert(F.pads_live && k->dead_ticks == F.programmed.dead_ticks);
    double d = fabs(80e6 / k->period - 80e6 / F.programmed.period);
    if (d > F.max_update_hz) F.max_update_hz = d;
    if (!F.min_period || k->period < F.min_period) F.min_period = k->period;
    if (k->period > F.max_period) F.max_period = k->period;
    F.updates++;
    F.programmed = *k;
    return true;
}
static double model_f(void) { return 80e6 / (double)F.programmed.period; }
static double model_z(double *lag_deg)
{
    double w = 6.283185307179586 * model_f(), x = w * F.model_L - 1.0 / (w * F.model_C);
    if (lag_deg) *lag_deg = atan2(x, F.model_R) * 57.29577951308232;
    return hypot(F.model_R, x);
}
static bool f_outputs(void *c, bool live)
{
    (void)c;
    if (live && !F.pads_live && F.gate &&
        (F.now - F.gate_rise_us < BIAS_GOOD_PERMIT_RISE_MS * 1000u || (F.bias_fitted && !F.bias_read_since_rise)))
        c39_pads_released_early++;
    if (live && F.expire_on_outputs) F.now = F.cutoff;
    if (live) {
        F.outputs_on++;
        if (F.outputs_fail) return false;
        if (!F.pads_live) F.pads_rise_us = F.now;
        F.pads_live = true;
    }
    else { F.outputs_off++; pads_low_under_gate += F.pads_live && F.gate; F.pads_live = false; } /* low even if reporting failure */
    return !F.outputs_fail;
}
static bool f_gate(void *c, bool on)
{
    (void)c;
    if (on) F.gate_on_calls++;
    if (on && !F.gate) {
        if (F.pads_live) c39_gate_rise_with_pads_live++;
        F.gate_rise_us = F.now;
        F.bias_read_since_rise = false;
    }
    F.gate = on;
    return true;
}
static bool permit_rb(void)
{
    if (F.permit_stuck_high) return true;
    if (F.permit_stuck_low) return false;
    return F.permit && F.gate;
}
static bool f_bias(void *c, bool *high)
{
    (void)c;
    F.bias_reads++;
    if (F.gate) F.bias_read_since_rise = true;
    *high = F.bias_stuck_high ||
            (F.bias_ok && permit_rb() && F.gate && F.now - F.gate_rise_us >= F.bias_rise_us);
    return !F.bias_read_fail;
}
static void f_delay(void *c, uint32_t us);
static bool f_capture(void *c, n21_pwm_capture_t *cap)
{
    (void)c;
    cap->t_us = F.observed_until = f_now(NULL) + F.capture_us;
    for (unsigned n = 0; n < 4; n++) {
        cap->out[n] = (n21_edge_t){F.programmed.pulse[n].rise, F.programmed.pulse[n].width,
                                   F.programmed.period, F.pads_live};
        if (F.capture_skew && n == 1) cap->out[n].rise += 10; /* LA late: overlap shrinks */
    }
    return F.pads_live;
}
/* Any source of its own trips the latch at once, and it stays tripped (controller DECISIONS C6). */
static void hw_latch(void) { if (F.bus_fault || !F.rail_ok || !F.sup_run_ok || F.trip_input) F.permit = false; }
static bool f_status(void *c, n21_status_rb_t *s)
{
    (void)c;
    if (F.real_latch) hw_latch();
    *s = (n21_status_rb_t){F.permit, F.bus_fault, F.rail_ok, F.sup_run_ok, permit_rb(), F.trip_input};
    return !F.status_fail;
}
static bool f_reset(void *c)
{
    (void)c;
    F.resets++;
    /* The latch grants PERMIT only with every source healthy. */
    if (!F.bus_fault && F.rail_ok && F.sup_run_ok && !F.trip_input) F.permit = true;
    return true;
}
static bool running(void);
static bool stuck_draws(void) { return F.stuck_w > 0 && (F.stuck_hard || (F.pads_live && !F.gate)); } /* hard: a failed stage, no input stops it */
static double wall_true_rms(void);
#define ZC_LINE_V 62.6
/* The rectified line at t, V, behind the wiring. */
static double line_v(uint64_t t)
{
    double x = fmod((double)t - 1003000.0 + 8333.0 * 4096, 8333.0) / 8333.0, v = fabs(sin(3.14159265358979 * x));
    if (F.flat > 0) v = fmin(v, F.flat);
    return v * F.line_amp(t) * (F.vbus_peak - F.load_v);
}
static double noise(void) { static uint32_t n = 1; n = n * 1664525u + 1013904223u; return (double)(n >> 8) / 8388608.0 - 1.0; }
static float bus_at(uint64_t t)
{
    if (F.line_amp) {
        double v = line_v(t);
        if (!running()) v = fmax(v, F.held_v);
        F.held_v = v;
        return (float)(v * (1 + F.bus_noise * noise()));
    }
    if (F.series_ohm > 0) { /* the bus capacitors behind it, the tank as a resistor, and 6 W for the 24 V supply */
        for (; F.film_t < t; F.film_t += 125) {
            double req = 1e9;
            if (running() && F.model_L > 0) { double z = model_z(NULL); req = z * z / (0.8106 * F.model_R); }
            for (int q = 0; q < 5; q++) {
                double line = (F.line_present ? 1 - F.dip : 0) * F.vbus_peak * fabs(sin(6.283185307179586 * 60e-6 * ((double)F.film_t + 25.0 * q)));
                double c = BUS_F / 25e-6, draw = F.film_v > 40 ? 6 / F.film_v : 0; /* implicit step: 0.3 ohm is far quicker than 25 us */
                double free = fmax(0, (c * F.film_v - draw) / (c + 1 / req)), v = (c * F.film_v - draw + line / F.series_ohm) / (c + 1 / req + 1 / F.series_ohm);
                double i = line > free ? (line - v) / F.series_ohm : 0;
                F.film_v = line > free ? v : free;
                F.half_sq += i * i; F.ms_sq += i * i;
            }
            if (++F.half_n == 67) { F.half_rms = sqrt(F.half_sq / (5 * F.half_n)); F.half_sq = F.half_n = 0; }
            if (++F.ms_n == 8) { if (F.record && F.i2_n < 8000) F.i2[F.i2_n++] = F.ms_sq / 40; F.ms_sq = F.ms_n = 0; }
        }
        return (float)F.film_v;
    }
    if (F.film) { /* it follows the line up, and down only as fast as something draws */
        for (; F.film_t < t; F.film_t += 125) {
            double line = (F.line_present ? 1 - F.dip : 0) * F.vbus_peak * fabs(sin(6.283185307179586 * 60e-6 * (double)F.film_t)), V = F.vbus_peak / sqrt(2);
            double w = stuck_draws() ? F.stuck_w : running() ? 600 : 0, tau = w > 0 ? V * V / w * BUS_F : 5.0;
            F.film_v = fmax(line, F.film_v * exp(-125e-6 / tau));
        }
        return (float)F.film_v;
    }
    return F.vbus_peak * fabsf(sinf(6.28318530718f * 60.0f * (float)t * 1e-6f));
}
static bool running(void) { return F.pads_live && F.gate && !F.no_drive; }
static uint64_t half_index(void) { return F.now >= 1003000 ? (F.now - 1003000) / 8333 : 0; }
static bool burst_on(void)
{
    return !F.burst_period || half_index() % F.burst_period < F.burst_on;
}
static bool burst_edge(void)
{
    if (!F.burst_period) return false;
    unsigned k = (unsigned)(half_index() % F.burst_period);
    return k == 0 || k == F.burst_on - 1;
}
/* True tank-current envelope now (the AD8436 would read it), A RMS over a carrier period. */
static float env_a(void)
{
    if (F.line_amp) return running() ? (float)(0.900316316 * line_v(F.now) / model_z(NULL)) : F.stuck_a;
    if (F.series_ohm > 0) return running() ? (float)(0.900316316 * F.film_v / model_z(NULL)) : 0;
    float on = F.model_L > 0 ? (float)(0.900316316 * F.vbus_peak / model_z(NULL)) : F.tank_rms_on;
    return running() && burst_on() ? on * fabsf(sinf(6.28318530718f * 60.0f * (float)F.now * 1e-6f)) : 0;
}
/* AD8436: the reading decays for ms after the current stops (0.49 ms averaging, rms_shadow notes). */
#define RMS_TAU_US 490.0
static float rms_read(void)
{
    double x = (double)env_a() * (double)env_a();
    F.ms += (x - F.ms) * (1 - exp(-(double)(F.now - F.ms_t) / RMS_TAU_US));
    F.ms_t = F.now;
    return (float)sqrt(F.ms);
}
/* Lag of each current zero after the pads are released at 60 kHz into a tank at rest (170 V bus):
 * time-stepped series RLC, one entry per carrier period. */
enum { RING_N = 400 };
static float ring_lag(unsigned k)
{
    static float lag[RING_N];
    static double L, C, R;
    if (L != F.model_L || C != F.model_C || R != F.model_R) {
        L = F.model_L; C = F.model_C; R = F.model_R;
        const unsigned per = 1000;
        double dt = 1 / 60e3 / per, i = 0, q = 0;
        for (unsigned n = 0, m = 0; n < RING_N && m < (RING_N + 100) * per; m++) {
            double was = i, ph = (double)(m % per) / per;
            i += ((ph < 0.5 ? 170 : -170) - q / C - R * i) / L * dt;
            q += i * dt;
            if (was < 0 && i >= 0) lag[n++] = (float)(ph > 0.5 ? ph * 360 - 360 : ph * 360);
        }
    }
    return lag[k];
}
static bool f_adc1(void *c, float *vbus_mv, float *ct_mv)
{
    (void)c;
    *vbus_mv = F.vbus_force_mv != 0 ? F.vbus_force_mv
                                    : (N21_VBUS_BIAS_V + N21_VBUS_V_PER_V * bus_at(F.now)) * 1e3f;
    float carrier = 0;
    if (F.ct_follow) {
        float ph = F.ct_lock ? 1.0f : sinf(6.28318530718f * (float)fmod((double)F.now * 0.6180339887, 1.0));
        carrier = 1.41421356f * F.ct_scale * env_a() * ph;
    }
    *ct_mv = 1650.0f + (F.ct_mon_extra_a + carrier) * 15.0f;
    return !F.adc_fail;
}
static bool f_ext(void *c, unsigned ch, uint16_t *code)
{
    (void)c;
    uint16_t ref = F.ref_code_force ? F.ref_code_force : (uint16_t)lroundf(2.5f * 4096.0f / F.ref_v3v3);
    F.ext_reads++;
    if (ch > CTRL_U15_CH_REF) {
        F.other_reads++;
        *code = F.other[ch];
        return !(F.other_fail >> ch & 1u) && !F.ext_fail;
    }
    if (ch == CTRL_U15_CH_REF) *code = ref;
    else {
        float rms = F.rms_stuck ? 0 : rms_read() * F.rms_gain;
        if (F.edge_low && F.burst_period && burst_edge()) rms *= 0.5f;
        float codes = rms * N21_RMS_V_PER_A * ref / 2.5f;
        *code = codes > 4095 ? 4095 : (uint16_t)lroundf(codes);
    }
    return !F.ext_fail;
}
static bool f_ct_zc(void *c, uint32_t *zc, uint64_t *t)
{
    (void)c;
    uint32_t p = F.programmed.period;
    double lag = F.lag_deg;
    if (!running()) return false; /* no tank current: no CT_ZC edge in the window */
    if (F.model_L > 0) {
        unsigned k = (unsigned)((F.now - F.pads_rise_us) * 60u / 1000u);
        if (k < RING_N) lag = ring_lag(k); else (void)model_z(&lag);
        lag += F.lag_error_deg;
    }
    int32_t ticks = (int32_t)lround(lag / 360.0 * (double)p) + 8; /* + vsw delay 100 ns */
    *zc = (uint32_t)((ticks % (int32_t)p + (int32_t)p) % (int32_t)p);
    F.observed_until = f_now(NULL) + F.ct_us;
    *t = F.observed_until - F.ct_zc_age;
    return !F.ct_zc_fail;
}
static size_t f_edges(void *c, uint64_t *t, bool *lv, size_t max)
{
    (void)c;
    size_t n = 0;
    if (F.line_amp) {
        for (; F.scan_us <= F.now && n < max; F.scan_us += 25) {
            bool high = line_v(F.scan_us) < (F.zc_high ? ZC_LINE_V : ZC_LINE_V - 8);
            if (high != F.zc_high) { t[n] = F.scan_us; lv[n++] = F.zc_high = high; }
        }
        return n;
    }
    while (F.line_present && n < max) {
        uint64_t e = F.pending == 0 ? F.next_zero - 1000 : F.next_zero + 1000;
        if (e > F.now) break;
        t[n] = e;
        lv[n] = F.pending == 0;
        n++;
        if (F.pending == 1) F.next_zero += 8333;
        F.pending ^= 1;
    }
    if (!F.line_present) while (F.next_zero + 1000 <= F.now) F.next_zero += 8333;
    return n;
}
/* True wall current now: the tank's power over an unsmoothed bus follows the line, 93 % efficient, 0.3 A for the rest. */
static double wall_true_rms(void)
{
    if (!F.line_present) return 0;
    if (F.series_ohm > 0) return fmax(F.half_rms, 0.3);
    if (stuck_draws()) return F.stuck_w / 0.95 / (F.vbus_peak / sqrt(2)) + 0.3;
    if (!running() || F.model_L <= 0) return 0.3;
    double lag, i = 0.900316316 * F.vbus_peak / sqrt(2) / model_z(&lag);
    return i * i * F.model_R / 0.93 / (F.vbus_peak / sqrt(2)) + 0.3;
}
static void wall_sample(void)
{
    (void)bus_at(F.now);
    double a = wall_true_rms();
    if (a > F.wall_max) F.wall_max = a;
    if (F.wall_none) return;
    double idle = F.wall_idle_mv;
    if (F.wall_settle_s > 0) idle -= 1468 * exp(-(double)(F.now - 1000000) * 1e-6 / F.wall_settle_s); /* its 20 uF charge */
    if (F.line_amp) { /* the same current in the line's own shape, through the sensor's real input filter */
        double now = a * sqrt(2) * line_v(F.now) / F.vbus_peak;
        bool minus = ((F.now - 1003000 + 8333 * 4096ull) / 8333) & 1;
        F.load_v += (a * sqrt(2) * (1 - F.load_v / F.vbus_peak) * F.source_ohm - F.load_v) * 0.01;
        F.wall_mv += (F.wall_scale * WALL_MV_PER_A * WALL_UNFILTER_60 * (minus ? -now : now) - F.wall_mv) * (1 - exp(-125e-6 / WALL_FILTER_S));
        wall_sum_add(&F.wall, &F.wall_unfilter, (float)fmin(fmax(idle + F.wall_mv, 0), 3100));
        return;
    }
    double mv = idle + F.wall_scale * 45.69 * a * sqrt(2) * sin(6.283185307179586 * 60e-6 * (double)(F.now - 1003000) - 0.364); /* the input filter's lag */
    if (F.wall_noise_a > 0) { static uint32_t r = 1; r = r * 1664525u + 1013904223u; mv += F.wall_noise_a * 45 * ((r >> 8) / 8388608.0 - 1); }
    wall_sum_add(&F.wall, &F.wall_unfilter, (float)fmin(fmax(mv, 0), 3100));
}
static void f_wall(void *c, wall_sum_t *s)
{
    (void)c;
    *s = F.wall;
    F.wall = (wall_sum_t){0};
}
static bool proof_refused, expire_after_rise;
static bool f_permit(void) { return !proof_refused && !(expire_after_rise && F.gate); }
static const n21_hw_ops_t OPS = {
    .bench_permit = f_permit,
    .now_us = f_now, .bench_guard = f_guard, .pwm_program = f_program, .pwm_update = f_update, .pwm_outputs = f_outputs,
    .pwm_capture = f_capture, .run_gate = f_gate, .read_status = f_status, .interlock_reset_pulse = f_reset,
    .read_adc1 = f_adc1, .read_ext_adc = f_ext, .read_ct_zc = f_ct_zc, .line_zc_edges = f_edges,
    .delay_us = f_delay, .read_bias_good = f_bias, .wall_half = f_wall,
};

/* Blower-schedule allowance handed to the binding every 100 ms by run_ms() (thermal_io.c does it
 * every blower tick). The fixed-operating-point scenarios below run with the blower off (stopped):
 * PS2 + PS3 logic + idle, 0.31 A. NAN: no schedule (the binding stays at the worst case). */
static float G_aux;
static void fake_reset(bool with_gate)
{
    proof_refused = expire_after_rise = false;
    G_aux = 0.31f;
    memset(&F, 0, sizeof F);
    F.now = 1000000;
    F.next_zero = 1003000;
    F.has_gate = with_gate;
    F.permit = true;
    F.rail_ok = F.sup_run_ok = true;
    F.line_present = true;
    F.acquiring = true;
    F.vbus_peak = 170.0f;
    F.tank_rms_on = 20.0f;  /* RMS envelope peak; well inside the 17.5 A ceiling on average */
    F.lag_deg = 30.0f;
    F.ref_v3v3 = 3.30f;
    F.ct_scale = F.rms_gain = 1.0f;
    F.bias_fitted = F.bias_ok = true;
    F.bias_rise_us = 530;
    F.wall_scale = 1;
    F.wall_idle_mv = 1540;
    F.wall_unfilter.fs_hz = 8000; /* run_ms steps 125 us */
    F.film = true;
    F.film_t = F.now;
}
/* fake_reset() is the moment after START: the latch is granted. This is the moment the plug goes in: it is tripped, and stays so
 * until somebody presses START. */
static void fake_power_up(void)
{
    fake_reset(true);
    F.permit = false;
    F.real_latch = true;
}
/* K2 and the stored verdict. Here the 24 V was proven long ago; the way there is test_board_r2.c's, with the real relay24.c.
 * There the mains are measured before the proof ends, so run_ms() starts K1's wait for a good line only at the first half cycle. */
static bool k2_ok(void *c, bool on) { (void)c; (void)on; return true; }
static bool stage_sound(void *c, uint32_t *w) { (void)c; *w = N21_STAGE_SOUND; return true; }
static bool stage_store(void *c, uint32_t w) { (void)c; (void)w; return true; }
static n21_init_t init_proven(n21_binding_t *b, const n21_config_t *c, const n21_hw_ops_t *o, power_binding_t *pb)
{
    n21_init_t r = n21_binding_init(b, c, o, pb);
    if (b && b->initialized) { b->k2.begun = b->k2_closed = true; b->k2.state = b->tm.k2 = RELAY24_ON; b->k1_from_us = 0; }
    return r;
}
#define n21_binding_init init_proven
static n21_hw_ops_t ops(void)
{
    n21_hw_ops_t o = OPS;
    o.relay_24v = k2_ok; o.stage_record_read = stage_sound; o.stage_record_write = stage_store;
    if (!F.has_gate) o.run_gate = NULL;
    if (!F.bias_fitted) o.read_bias_good = NULL;
    return o;
}
static n21_config_t commissioned_cfg(void)
{
    n21_config_t c = n21_config_default();
    c.mode = N21_MODE_COMMISSIONED;
    c.calibrated = true;
    c.vbus_error_bound_uv = 10000; /* synthetic passing fixture, not a board measurement */
    c.vbus_trips_verified = true;
    c.freq.f_max_hz = 50000; /* loop start; the fixed 30 deg fake lag (< 45 deg) holds it there */
    return c;
}
/* Advance simulated time; acquisition every 625 us, control tick every 10 ms. Returns false if the
 * power service trips (observed as test_pwm_generation going false after having been true). */
static void run_ms(unsigned ms)
{
    for (unsigned k = 0; k < ms * 8; k++) {   /* 125 us steps */
        F.now += 125;
        wall_sample();
        if (isfinite(G_aux) && F.now % 100000 == 0) (void)n21_set_aux_allowance(&B, G_aux);
        if (F.acquiring && F.now % 625 == 0) n21_acquire_step(&B);
        if (F.now % 10000 == 0) {
            power_service_tick();
            if (!B.tm.have_half) B.k1_line_us = 0;
        }
    }
}
/* The start sequence's wait: time runs on, and so does the acquisition context (the control task
 * yields), but no control tick. */
static void f_delay(void *c, uint32_t us)
{
    (void)c;
    F.delays++;
    uint64_t end = F.now + us;
    while (F.now < end) {
        F.now += 125;
        wall_sample();
        if (F.acquiring && F.now % 625 == 0) n21_acquire_step(&B);
    }
}
static bool bind_commissioned(n21_config_t c)
{
    power_service_bootstrap();
    power_binding_t pb;
    n21_hw_ops_t o = ops();
    if (n21_binding_init(&B, &c, &o, &pb) != N21_INIT_BIND) return false;
    if (isfinite(G_aux)) (void)n21_set_aux_allowance(&B, G_aux);
    return power_service_bind(&pb);
}
static bool inhibited(void) { return !F.pads_live && !F.gate; }

/* ============================================================ pure signal tests */
static void test_scaling(void)
{
    n21_analog_cal_t cal = {0};
    float v;
    /* controller_calcs d11_receiver adc_V_at_bus: 0 / 170 / 198 V */
    assert(n21_vbus_from_mv(&cal, 247.77f, &v) == N21_SIG_OK && NEAR(v, 0, 0.05));
    assert(n21_vbus_from_mv(&cal, 956.178f, &v) == N21_SIG_OK && NEAR(v, 170, 0.05));
    assert(n21_vbus_from_mv(&cal, 1072.857f, &v) == N21_SIG_OK && NEAR(v, 198, 0.05));
    assert(NEAR(1.0 / N21_VBUS_V_PER_V, 239.97, 0.05));   /* 240 V per ADC volt */
    assert(n21_vbus_from_mv(&cal, 227.0f, &v) == N21_SIG_OK && v == 0);
    assert(n21_vbus_from_mv(&cal, 226.9f, &v) == N21_SIG_INVALID); /* below -5 V */
    assert(n21_vbus_from_mv(&cal, 99.0f, &v) == N21_SIG_INVALID);      /* D-11 < 100 mV */
    assert(n21_vbus_from_mv(&cal, 1210.0f, &v) == N21_SIG_OVERRANGE);  /* 231 V latch */
    assert(n21_vbus_from_mv(&cal, NAN, &v) == N21_SIG_INVALID);
    n21_analog_cal_t trim = {.vbus_offset_mv = -2.2f, .vbus_gain_trim = 1.01f};
    assert(n21_vbus_from_mv(&trim, 245.57f, &v) == N21_SIG_OK && NEAR(v, 0, 0.05));
    assert(n21_vbus_from_mv(&trim, 954.0f, &v) == N21_SIG_OK && NEAR(v, 171.7, 0.1));
    /* CT_MON: 1.65 V + 15 mV/A; 55 A -> 2.475 V (controller_calcs ct_mon range) */
    assert(n21_ct_mon_from_mv(&cal, 2475.0f, &v) == N21_SIG_OK && NEAR(v, 55, 0.01));
    assert(n21_ct_mon_from_mv(&cal, 825.0f, &v) == N21_SIG_OK && NEAR(v, -55, 0.01));
    assert(n21_ct_mon_from_mv(&cal, 10.0f, &v) == N21_SIG_INVALID);    /* J4 unplugged */
    assert(n21_ct_mon_from_mv(&cal, 2890.0f, &v) == N21_SIG_OVERRANGE);
    n21_analog_cal_t z = {.ct_mon_zero_mv = 1640.0f};
    assert(n21_ct_mon_from_mv(&z, 1640.0f, &v) == N21_SIG_OK && NEAR(v, 0, 1e-4));
    /* Tank RMS: 22 A -> 1.32 V (rms_channel adc_V_at_22A_rms), ratiometric against the LM4040 */
    float a, v3;
    for (float vdd = 3.25f; vdd <= 3.36f; vdd += 0.05f) {
        uint16_t ref = (uint16_t)lroundf(2.5f * 4096 / vdd), rms = (uint16_t)lroundf(1.32f * 4096 / vdd);
        assert(n21_tank_rms_from_codes(&cal, rms, ref, &a, &v3) == N21_SIG_OK);
        assert(NEAR(a, 22.0, 0.03) && NEAR(v3, vdd, 0.002));
    }
    assert(n21_tank_rms_from_codes(&cal, 1600, 2950, &a, NULL) == N21_SIG_INVALID); /* v3v3 > 3.465 */
    assert(n21_tank_rms_from_codes(&cal, 1600, 3270, &a, NULL) == N21_SIG_INVALID); /* v3v3 < 3.135 */
    assert(n21_tank_rms_from_codes(&cal, 1600, 0, &a, NULL) == N21_SIG_INVALID);
    assert(n21_tank_rms_from_codes(&cal, 4095, 3103, &a, NULL) == N21_SIG_OVERRANGE);
    n21_analog_cal_t g = {.rms_gain_trim = 0.98f};
    assert(n21_tank_rms_from_codes(&g, 1638, 3103, &a, NULL) == N21_SIG_OK && NEAR(a, 0.98 * 2.5 * 1638 / 3103 / 0.06, 1e-3));
    /* Line from the bus peak */
    assert(NEAR(n21_line_rms_from_bus_peak(169.7f, 0), 120.0, 0.02));
    assert(NEAR(n21_line_rms_from_bus_peak(168.0f, 1.7f), 120.0, 0.02));
    assert(isnan(n21_line_rms_from_bus_peak(170, -1)));
    tests++;
}

static void test_mcp3208(void)
{
    /* DS21298E figure 6-1, byte for byte: 0 0 0 0 0 1 SGL D2 / D1 D0 x x x x x x / x */
    static const uint8_t want[8][2] = {{0x06, 0x00}, {0x06, 0x40}, {0x06, 0x80}, {0x06, 0xC0}, {0x07, 0x00}, {0x07, 0x40}, {0x07, 0x80}, {0x07, 0xC0}};
    uint8_t tx[3], rx[3];
    uint16_t code;
    for (unsigned ch = 0; ch < 8; ch++) {
        n21_mcp3208_frame(ch, tx);
        assert(tx[0] == want[ch][0] && tx[1] == want[ch][1] && tx[2] == 0x00);
    }
    rx[0] = 0xFF; rx[1] = 0xE0 | 0x0A; rx[2] = 0xBC;     /* high-Z bits set, null bit 0 */
    assert(n21_mcp3208_decode(rx, &code) && code == 0xABC);
    rx[1] = 0xFF; rx[2] = 0xFF;                           /* nothing driving DOUT */
    assert(!n21_mcp3208_decode(rx, &code));
    tests++;
}

/* U15's inputs 2 to 6 (board_watch.h): one in turn every eighth sample, never beside the reference; a failed read of one ages it and
 * latches nothing, and the heat goes on. */
static void test_u15_others(void)
{
    fake_reset(true);
    for (unsigned ch = 2; ch < 8; ch++) F.other[ch] = (uint16_t)(1000 + ch);
    n21_u15_t u;
    assert(!n21_u15(NULL, &u) && !n21_u15(&B, NULL));
    assert(bind_commissioned(commissioned_cfg()));
    assert(n21_u15(&B, &u) && u.oldest_us == 0 && isnan(u.rim_mean));
    for (unsigned n = 0; n < 40; n++) {
        const unsigned before = F.ext_reads;
        F.now += 625;
        n21_acquire_step(&B);
        assert(F.ext_reads - before <= 2);
    }
    assert(F.other_reads == 5 && n21_u15(&B, &u) && u.oldest_us != 0 && F.now - u.oldest_us <= 25000 && isnan(u.rim_mean));
    assert(u.code[CTRL_U15_CH_AIR] == 1002 && u.code[CTRL_U15_CH_V15] == 1003 && u.code[CTRL_U15_CH_SINK] == 1004 &&
           u.code[CTRL_U15_CH_COIL] == 1005 && u.code[CTRL_U15_CH_RIM] == 1006);
    assert(NEAR(u.code[CTRL_U15_CH_REF], 2.5 * 4096 / 3.3, 1));
    for (unsigned n = 0; n < 15 * 40; n++) { F.now += 625; n21_acquire_step(&B); }
    assert(n21_u15(&B, &u) && u.rim_mean == 1006.0f);
    /* one input fails */
    fake_reset(true);
    assert(bind_commissioned(commissioned_cfg()));
    run_ms(400);
    power_set_level(50);
    run_ms(1500);
    assert(F.gate && B.fault == N21_FAULT_NONE);
    F.other_fail = 1u << CTRL_U15_CH_V15;
    const uint64_t from = F.now;
    run_ms(500);
    assert(n21_u15(&B, &u) && u.oldest_us <= from && F.gate && B.fault == N21_FAULT_NONE);
    F.other_fail = 0;
    run_ms(50);
    assert(n21_u15(&B, &u) && F.now - u.oldest_us <= 26000);
    tests++;
}

static void test_cos_phi(void)
{
    n21_phase_cfg_t c = {.period_ticks = 1600, .vsw_delay_ticks = 8, .ct_zc_delay_ticks = 4,
                         .ct_zc_inverted = false, .min_lag_rad = 5 * 0.0174532925f};
    float cp, phi;
    /* 30 degrees of lag = 133.3 ticks after the switch-node transition */
    assert(n21_cos_phi(&c, 133 + 12, &cp, &phi) && NEAR(cp, cosf(133.0f / 1600 * 6.2831853f), 1e-5));
    assert(NEAR(phi * 57.29578f, 29.925, 0.01));
    assert(n21_cos_phi(&c, 400 + 12, &cp, &phi) && cp == N21_COS_PHI_MIN);  /* 90 deg */
    assert(n21_cos_phi(&c, 413 + 12, &cp, &phi) && cp == N21_COS_PHI_MIN && phi > 1.62f); /* 93 deg: delay error */
    assert(!n21_cos_phi(&c, 423 + 12, &cp, &phi) && phi > N21_MAX_LAG_RAD); /* 95.2 deg: not a tank */
    assert(!n21_cos_phi(&c, 600 + 12, &cp, &phi) && phi > 2.3f);            /* 135 deg */
    assert(!n21_cos_phi(&c, 12, &cp, &phi) && NEAR(phi, 0, 1e-6));         /* 0 lag < 5 deg min */
    assert(!n21_cos_phi(&c, 1600 - 50 + 12 - 1600 + 1600, &cp, &phi) && phi < 0); /* current leads */
    assert(!n21_cos_phi(&c, 1600, &cp, &phi));                              /* out of range */
    c.ct_zc_inverted = true;                       /* polarity reversed: edge half a period off */
    assert(n21_cos_phi(&c, (133 + 12 + 800) % 1600, &cp, &phi) && NEAR(phi * 57.29578f, 29.925, 0.01));
    c.ct_zc_inverted = false;
    c.vsw_delay_ticks = 1580;                      /* wrap through zero */
    assert(n21_cos_phi(&c, (133 + 1584) % 1600, &cp, &phi) && NEAR(phi * 57.29578f, 29.925, 0.01));
    tests++;
}

static void fill_half(n21_half_t *h, uint64_t zero, unsigned n, float vpk, float ipk, float cp)
{
    n21_half_begin(h, zero);
    for (unsigned j = 0; j < n; j++) {
        float x = fabsf(sinf(3.14159265f * (j + 0.5f) / n));
        input_sample_t s = {vpk * x, ipk * x, cp, 0.0f};
        n21_half_add(h, zero + (uint64_t)((j + 0.5) * 8333.0 / n), &s);
    }
}

static void test_half_cycle(void)
{
    input_limits_cfg_t lim = input_limits_native21();
    n21_half_t h;
    n21_half_result_t r;
    fill_half(&h, 1000, 13, 170, 30, 0.9f);
    assert(n21_half_close(&h, &lim, 1000 + 8333, 1500, 0, &r));
    /* Same as calling input_limits directly with the line taken from the sampled peak. */
    input_estimate_t e;
    assert(input_limits_half_cycle(&lim, h.s, 13, h.bus_peak_v * 0.70710678f, &e));
    assert(NEAR(r.est.inlet_bound_a, e.inlet_bound_a, 1e-5) && NEAR(r.line_rms_v, 120.2, 0.1));
    assert(r.end_us == 9333 && !h.open);
    /* Peak sampling under-reads the line: conservative (higher current). */
    assert(r.line_rms_v <= 170 * 0.7072f);
    assert(!n21_half_close(&h, &lim, 9333, 1500, 0, &r));              /* already closed */
    fill_half(&h, 1000, 7, 170, 30, 0.9f);
    assert(!n21_half_close(&h, &lim, 9333, 1500, 0, &r));              /* < 8 samples */
    fill_half(&h, 1000, 13, 170, 30, 0.9f);
    assert(!n21_half_close(&h, &lim, 1000 + 9000, 1500, 0, &r));       /* half too long */
    fill_half(&h, 1000, 13, 170, 30, 0.9f);
    assert(!n21_half_close(&h, &lim, 1000 + 8333, 500, 0, &r));        /* gaps > 500 us */
    /* A gap in the middle (acquisition stalled) */
    n21_half_begin(&h, 1000);
    for (unsigned j = 0; j < 13; j++) {
        if (j == 6 || j == 7 || j == 8) continue;
        input_sample_t s = {160, 10, 0.9f, 0.0f};
        n21_half_add(&h, 1000 + 300 + j * 620, &s);
    }
    assert(!n21_half_close(&h, &lim, 1000 + 8333, 1500, 0, &r));
    /* Out-of-order or overflow breaks the half */
    fill_half(&h, 1000, 13, 170, 30, 0.9f);
    input_sample_t s = {160, 10, 0.9f, 0.0f};
    n21_half_add(&h, 1500, &s);
    assert(h.broken && !n21_half_close(&h, &lim, 9333, 1500, 0, &r));
    n21_half_begin(&h, 0);
    for (unsigned j = 0; j <= N21_HALF_MAX_SAMPLES; j++) n21_half_add(&h, j * 100, &s);
    assert(h.broken);
    /* A bad sample value fails input_limits */
    fill_half(&h, 1000, 13, 170, 30, 0.9f);
    h.s[3].cos_phi = 2;
    assert(!n21_half_close(&h, &lim, 9333, 1500, 0, &r));
    /* Low line from the peak: < 100 V refused */
    fill_half(&h, 1000, 13, 135, 10, 0.9f);
    assert(!n21_half_close(&h, &lim, 9333, 1500, 0, &r));

    /* Line aggregation: worst case of the halves since the last report */
    n21_line_agg_t ag = {0};
    float lv, ia, bw;
    assert(!n21_line_report(&ag, 1800, 300, &lv, &ia, &bw));            /* nothing yet */
    n21_half_result_t r1 = {.end_us = 10, .line_rms_v = 121, .est = {.inlet_bound_a = 9, .tank_ceiling_w = 2000, .tank_rms_a = 15}};
    n21_half_result_t r2 = {.end_us = 20, .line_rms_v = 118, .est = {.inlet_bound_a = 11, .tank_ceiling_w = 1500, .tank_rms_a = 18}};
    n21_line_agg_add(&ag, &r1);
    n21_line_agg_add(&ag, &r2);
    assert(n21_line_report(&ag, 1800, 300, &lv, &ia, &bw));
    assert(lv == 118 && ia == 11 && bw == 1500 && ag.last_end_us == 20 && ag.halves == 2);
    assert(n21_line_report(&ag, 1200, 300, &lv, &ia, &bw) && bw == 1200);  /* pan model lower */
    n21_line_agg_t idle = {0};
    n21_half_result_t r3 = {.end_us = 5, .line_rms_v = 120, .est = {.inlet_bound_a = 1.3f, .tank_ceiling_w = INFINITY}};
    n21_line_agg_add(&idle, &r3);
    assert(n21_line_report(&idle, 1800, 300, &lv, &ia, &bw) && bw == 300 && isfinite(bw));
    assert(!n21_line_report(&idle, NAN, 300, &lv, &ia, &bw));
    tests++;
}

static bool ab_ok(void *c, const bridge_cycle_t *k) { (void)c; (void)k; return true; }
static bool ab_req(void *c, bool r) { (void)c; (void)r; return true; }
static void ab_inh(void *c) { (void)c; }
/* fullbridge_apply's own verdict on a feedback record (fresh adapter, one line record). */
static bool adapter_accepts(const bridge_feedback_t *f)
{
    fullbridge_adapter_t a;
    bridge_config_t cfg = {.timer_hz = 80000000, .frequency_hz = 50000, .input_deadtime_ns = 200,
                           .capture_age_us = 1000, .max_power_w = 1800, .inlet_target_a = 13.5f,
                           .commissioned = true};
    bridge_backend_t be = {ab_ok, ab_req, ab_inh, NULL};
    assert(fullbridge_init(&a, &cfg, &be));
    assert(fullbridge_line_cycle(&a, f->sampled_us, 120, 5, 1000));
    return fullbridge_apply(&a, f->sampled_us, f, 1.0f);
}

static void test_feedback(void)
{
    bridge_cycle_t c;
    assert(bridge_plan_cycle(80000000, 50000, 200, 1.0f, &c) && c.period == 1600 && c.dead_ticks == 16);
    n21_pwm_capture_t cap = {.t_us = 1234};
    for (unsigned n = 0; n < 4; n++) cap.out[n] = (n21_edge_t){c.pulse[n].rise, c.pulse[n].width, c.period, true};
    n21_status_rb_t s = {.latch_ok = true, .bus_fault = false, .rail_ok = true, .sup_run_ok = true,
                         .permit_rb = false};
    bridge_feedback_t f;
    n21_feedback_from_capture(&cap, &s, 7, &f);
    assert(f.sampled_us == 1234 && f.serial == 7 && f.interlock_ok && f.rails_ok && !f.bus_fault);
    for (unsigned n = 0; n < 4; n++) assert(f.valid[n] && f.nonoverlap_ticks[n] == 16);
    assert(n21_capture_matches(&c, &f));
    /* Same verdict as the adapter itself on the same feedback. */
    assert(adapter_accepts(&f));
    /* Overlap: LA rises 10 ticks early -> non-overlap 6 < 16 */
    cap.out[1].rise -= 10;
    n21_feedback_from_capture(&cap, &s, 8, &f);
    assert(f.nonoverlap_ticks[1] == 6 && !n21_capture_matches(&c, &f) && !adapter_accepts(&f));
    cap.out[1].rise += 10;
    cap.out[2].valid = false;                       /* a missing output invalidates it and its pair */
    n21_feedback_from_capture(&cap, &s, 9, &f);
    assert(!f.valid[2] && !f.valid[3] && f.valid[0] && !n21_capture_matches(&c, &f) && !adapter_accepts(&f));
    cap.out[2].valid = true;
    cap.out[0].high += 3;
    n21_feedback_from_capture(&cap, &s, 10, &f);
    assert(!n21_capture_matches(&c, &f) && !adapter_accepts(&f));
    cap.out[0].high -= 1;      /* +2 ticks on HA's width alone eats LA's non-overlap: both reject */
    n21_feedback_from_capture(&cap, &s, 12, &f);
    assert(f.nonoverlap_ticks[1] == 14 && !n21_capture_matches(&c, &f) && !adapter_accepts(&f));
    cap.out[0].high -= 2;
    cap.out[1].rise += 2;      /* LA 2 ticks late, 2 ticks short: inside both windows */
    cap.out[1].high -= 2;
    n21_feedback_from_capture(&cap, &s, 13, &f);
    assert(n21_capture_matches(&c, &f) && adapter_accepts(&f));
    s.bus_fault = true;
    n21_feedback_from_capture(&cap, &s, 11, &f);
    assert(f.bus_fault);
    tests++;
}

/* ============================================================ binding tests */
static void test_default_is_inhibited(void)
{
    fake_reset(true);
    n21_config_t c = n21_config_default();
    assert(c.mode == N21_MODE_INHIBITED && !c.calibrated);
    /* Shipping tank ceiling 17.5 A (power-stage OPEN-ITEMS S17: hot-copper B3 basis on s45 at bay
     * 61 C, R10 +1.0 K at 17.5 A, -0.7 K at 18 A) and its derived trips: half-cycle RMS 1.05 x =
     * 18.375 A, peak 2.17 x + 3 = 40.975 A, crest guard 1.5 x = 26.25 A; the loop starts at 60 kHz. */
    assert(c.limits.tank_limit_a == 17.5f && c.limits.tank_limit_a == TANK_CEILING_DEFAULT_A);
    assert(NEAR(c.tank_rms_trip_a, 18.375, 1e-4) && NEAR(c.tank_rms_trip_a, 1.05 * c.limits.tank_limit_a, 1e-4) &&
           NEAR(c.tank_peak_trip_a, 40.975, 1e-4) && NEAR(c.tank_crest_guard_a, 26.25, 1e-4));
    assert(c.freq.f_max_hz == 60000 && c.freq.f_min_hz == 35000);
    power_binding_t pb;
    n21_hw_ops_t o = ops();
    F.pads_live = true; F.gate = true;              /* whatever state the pins were in */
    assert(n21_binding_init(&B, &c, &o, &pb) == N21_INIT_INHIBITED);
    assert(inhibited() && !pb.config.commissioned && pb.sample == NULL);
    assert(!n21_bench_start(&B, 100, true));        /* no bench in INHIBITED */
    /* Acquisition still runs for telemetry, without touching the pads. */
    for (int k = 0; k < 200; k++) { F.now += 625; n21_acquire_step(&B); }
    n21_telemetry_t t;
    n21_telemetry(&B, &t);
    assert(t.zc_locked && t.halves_ok > 5 && NEAR(t.last_half.line_rms_v, 120, 1.5) && inhibited());

    c = commissioned_cfg();
    c.calibrated = false;
    assert(n21_binding_init(&B, &c, &o, &pb) == N21_INIT_NOT_CALIBRATED && !pb.config.commissioned);
    fake_reset(false);                              /* controller as captured: no run gate */
    o = ops();
    c = commissioned_cfg();
    assert(n21_binding_init(&B, &c, &o, &pb) == N21_INIT_NO_RUN_GATE && !pb.config.commissioned && inhibited());
    fake_reset(true);
    o = ops();
    c.freq.f_max_hz = 0;
    assert(n21_binding_init(&B, &c, &o, &pb) == N21_INIT_ERROR);
    c = commissioned_cfg();
    c.tank_peak_trip_a = 60;                        /* above the 17.5 A derivation (40.975 A): refused */
    assert(n21_binding_init(&B, &c, &o, &pb) == N21_INIT_ERROR);
    c = commissioned_cfg();
    o.pwm_update = NULL;                            /* the loop needs live retiming */
    assert(n21_binding_init(&B, &c, &o, &pb) == N21_INIT_ERROR);
    o = ops();
    c = commissioned_cfg();
    c.acq_period_us = 1000;                         /* < 8 samples per half cycle */
    assert(n21_binding_init(&B, &c, &o, &pb) == N21_INIT_ERROR);
    c = commissioned_cfg();
    assert(n21_binding_init(&B, &c, &o, &pb) == N21_INIT_BIND && pb.config.commissioned);
    assert(pb.config.input_deadtime_ns == 200 && pb.config.timer_hz == 80000000 && !pb.burst.burst_enabled);
    assert(F.programs == 1 && F.programmed.period == 1600 && F.programmed.dead_ticks == 16);
    tests++;
}

static void test_runs_and_reports(void)
{
    fake_reset(true);
    assert(bind_commissioned(commissioned_cfg()));
    assert(inhibited());
    run_ms(100);
    /* Armed: pads qualified, gate still low (no power requested). */
    assert(F.pads_live && !F.gate && test_pwm_generation());
    power_set_level(50);
    run_ms(200);
    assert(F.gate && F.pads_live && test_pwm_generation());
    n21_telemetry_t t;
    n21_telemetry(&B, &t);
    assert(t.armed_line && t.fault == N21_FAULT_NONE && t.have_half);
    /* cos(phi) measured from CT_ZC: 30 degrees */
    assert(NEAR(t.last_half.est.tank_rms_a, 20 / sqrtf(2), 1.0));
    assert(t.last_half.est.inlet_bound_a > 1.3f && t.last_half.est.inlet_bound_a < 15);
    run_ms(1000);
    assert(test_pwm_generation() && F.gate);
    power_set_level(0);
    run_ms(50);
    assert(!F.gate && F.pads_live && test_pwm_generation());  /* stop without trip */
    assert(F.resets == 0);
    tests++;
}

typedef void (*inject_t)(void);
static void inj_bus_fault(void) { F.bus_fault = true; }
static void inj_rail(void) { F.rail_ok = false; }
static void inj_permit(void) { F.permit = false; }
static void inj_sup(void) { F.sup_run_ok = false; }
static void inj_status_fail(void) { F.status_fail = true; }
static void inj_vbus_over(void) { F.vbus_force_mv = 1215; }
static void inj_vbus_invalid(void) { F.vbus_force_mv = 50; }
static void inj_adc_fail(void) { F.adc_fail = true; }
static void inj_ct_peak(void) { F.ct_mon_extra_a = 52; } /* > 40.975 A */
static void inj_spi(void) { F.ext_fail = true; }
static void inj_ref(void) { F.ref_code_force = 2800; }
/* Half-cycle RMS 26.15 / sqrt 2 = 18.49 A > 18.375 A, every sample under the 26.25 A crest guard. */
static void inj_tank_rms(void) { F.tank_rms_on = 26.15f; F.lag_deg = 80; }
static void inj_crest(void) { F.tank_rms_on = 27.25f; F.lag_deg = 80; } /* one sample > 26.25 A */
static void inj_capacitive(void) { F.lag_deg = -10; }
static void inj_ct_zc_stale(void) { F.ct_zc_age = 5000; }
static void inj_ct_zc_fail(void) { F.ct_zc_fail = true; }
static void inj_line_lost(void) { F.line_present = false; }
static void inj_acq_stop(void) { F.acquiring = false; }
static void inj_skew(void) { F.capture_skew = true; }

/* The acquisition and control paths can both trip in the same tick. Keep
 * the first observed reason even when the later trip also forces shutdown. */
static void test_first_fault_wins(void)
{
    for (int adc_first = 0; adc_first <= 1; ++adc_first) {
        fake_reset(true);
        n21_config_t c = commissioned_cfg();
        c.mode = N21_MODE_BENCH;
        n21_hw_ops_t o = ops();
        assert(n21_binding_init(&B, &c, &o, NULL) == N21_INIT_BENCH);
        F.now += 625;
        if (adc_first) { inj_vbus_over(); n21_acquire_step(&B); }
        F.permit_stuck_high = true;
        assert(!n21_bench_start(&B, 50, true));
        inj_ct_peak();
        F.now += 625;
        n21_acquire_step(&B);
        n21_telemetry_t snapshot;
        n21_telemetry(&B, &snapshot);
        assert(snapshot.fault == (adc_first ? N21_FAULT_VBUS_OVERRANGE : N21_FAULT_HW));
        assert(inhibited());
    }
    tests++;
}

static void test_any_fault_inhibits(void)
{
    /* want: the binding's latched reason, or NONE where the read-back/stale path (sample() false,
     * no latch) or the adapter itself is the expected stop. */
    static const struct { const char *name; inject_t f; n21_fault_t want; } cases[] = {
        {"bus_fault", inj_bus_fault, N21_FAULT_NONE}, {"rail_ok", inj_rail, N21_FAULT_NONE},
        {"permit", inj_permit, N21_FAULT_NONE}, {"sup_run_ok", inj_sup, N21_FAULT_NONE},
        {"status read", inj_status_fail, N21_FAULT_HW},
        {"vbus over-range", inj_vbus_over, N21_FAULT_VBUS_OVERRANGE},
        {"vbus invalid", inj_vbus_invalid, N21_FAULT_NONE}, {"adc1 read", inj_adc_fail, N21_FAULT_NONE},
        {"ct_mon peak", inj_ct_peak, N21_FAULT_TANK_PEAK}, {"u15 spi", inj_spi, N21_FAULT_RMS_CHANNEL},
        {"lm4040 ref", inj_ref, N21_FAULT_RMS_CHANNEL},
        {"half-cycle tank rms > 1.05 x 17.5 A", inj_tank_rms, N21_FAULT_TANK_RMS},
        {"tank rms sample > 1.5 x 17.5 A crest guard", inj_crest, N21_FAULT_TANK_RMS},
        {"capacitive phase", inj_capacitive, N21_FAULT_PHASE},
        {"ct_zc stale", inj_ct_zc_stale, N21_FAULT_CT_ZC_STALE},
        {"ct_zc missing", inj_ct_zc_fail, N21_FAULT_CT_ZC_STALE},
        {"line_zc lost", inj_line_lost, N21_FAULT_NONE},
        {"acquisition stale", inj_acq_stop, N21_FAULT_NONE},
        {"pwm capture mismatch", inj_skew, N21_FAULT_NONE},
    };
    for (size_t i = 0; i < sizeof cases / sizeof cases[0]; i++) {
        fake_reset(true);
        assert(bind_commissioned(commissioned_cfg()));
        power_set_level(60);
        run_ms(300);
        assert(F.gate && test_pwm_generation());
        cases[i].f();
        run_ms(60);
        if (!inhibited() || test_pwm_generation() || B.fault != cases[i].want) {
            printf("FAIL: %s: inhibited %d, fault %d (want %d)\n", cases[i].name, inhibited(),
                   (int)B.fault, (int)cases[i].want);
            assert(0);
        }
        /* Latched: restoring the input does not restart. */
        fake_t keep = F;
        fake_reset(true);
        F.now = keep.now; F.next_zero = keep.next_zero; F.pending = keep.pending;
        F.programmed = keep.programmed;
        power_set_level(60);
        run_ms(200);
        assert(inhibited() && !test_pwm_generation());
        assert(F.resets == 0 && keep.resets == 0);   /* never an automatic interlock reset */
    }
    tests++;
}

static void test_pre_arm_and_permit(void)
{
    /* PERMIT low at boot: the binding waits, pads stay low, nothing trips. */
    fake_reset(true);
    F.permit = false;
    assert(bind_commissioned(commissioned_cfg()));
    power_set_level(40);
    run_ms(300);
    assert(inhibited() && F.resets == 0 && F.outputs_on == 0);
    /* Refusals: no confirmation, a faulted source, rate limit. */
    assert(!n21_request_interlock_reset(&B, false) && F.resets == 0);
    F.bus_fault = true;
    assert(!n21_request_interlock_reset(&B, true) && F.resets == 0);
    F.bus_fault = false;
    assert(n21_request_interlock_reset(&B, true) && F.resets == 1 && F.permit);
    assert(!n21_request_interlock_reset(&B, true) && F.resets == 1);   /* already permitted */
    run_ms(300);
    assert(F.gate && F.pads_live && test_pwm_generation());
    /* Never while PWM is live or the gate is on. */
    F.permit = false;
    assert(!n21_request_interlock_reset(&B, true) && F.resets == 1);
    run_ms(50);
    assert(inhibited() && !test_pwm_generation() && F.resets == 1);
    /* The HAL table has no PERMIT output: the only interlock call is the reset request, and it is
     * only reachable through n21_request_interlock_reset (counted above). */
    tests++;
}

static void test_reset_rate_limit(void)
{
    fake_reset(true);
    F.permit = false;
    F.sup_run_ok = true;
    n21_config_t c = n21_config_default();
    n21_hw_ops_t o = ops();
    assert(n21_binding_init(&B, &c, &o, NULL) == N21_INIT_INHIBITED);
    assert(!n21_request_interlock_reset(&B, true) && !F.resets);
    c = commissioned_cfg();
    c.mode = N21_MODE_INHIBITED;
    assert(n21_binding_init(&B, &c, &o, NULL) == N21_INIT_INHIBITED);
    F.now += 625; n21_acquire_step(&B);
    assert(!n21_request_interlock_reset(&B, true) && !F.resets); /* even with qualified VBUS */
    c.mode = N21_MODE_BENCH;
    assert(n21_binding_init(&B, &c, &o, NULL) == N21_INIT_BENCH);
    assert(!n21_request_interlock_reset(&B, true) && !F.resets); /* no acquisition */
    F.now += 625; n21_acquire_step(&B);
    F.rail_ok = false;                              /* the latch refuses: PERMIT stays low */
    assert(!n21_request_interlock_reset(&B, true) && F.resets == 0);
    F.rail_ok = true;
    F.bus_fault = false;
    /* A pulse that the latch does not honour (simulate another source faulted at the edge). */
    F.sup_run_ok = true;
    assert(n21_request_interlock_reset(&B, true) && F.resets == 1);
    F.permit = false;
    F.now += 500000; n21_acquire_step(&B);
    assert(!n21_request_interlock_reset(&B, true) && F.resets == 1);   /* < 1 s */
    F.now += 600000;
    assert(!n21_request_interlock_reset(&B, true) && F.resets == 1); /* stale ADC */
    n21_acquire_step(&B);
    assert(n21_request_interlock_reset(&B, true) && F.resets == 2);
    tests++;
}

/* Use the same publish/take boundary as the ADC task and acquisition callback. */
static n21_ct_snapshot_t ct_stream;

static bool f_ct_stream(void *ctx, float *vbus, float *ct)
{
    return f_adc1(ctx, vbus, ct) && n21_ct_take(&ct_stream, F.now, B.cfg.analog.ct_mon_zero_mv, ct);
}

static void test_thermal_frame_ranges(void)
{
    n21_thermal_frame_t f = {0};
    assert(isnan(n21_thermal_mean(&f)));
    n21_thermal_add(&f, 3200, 2535, 2900);
    n21_thermal_add(&f, 3201, 2536, 2900);
    assert(n21_thermal_mean(&f) == 2535.5f);
    /* A 3004 mV sample hidden in two ordinary ones used to read 2691.7 mV. */
    n21_thermal_add(&f, 3870, 3004, 2900);
    assert(isnan(n21_thermal_mean(&f)));
    f = (n21_thermal_frame_t){0};
    n21_thermal_add(&f, 4095, 3100, 2900);
    n21_thermal_add(&f, 3730, 2900, 2900);
    assert(n21_thermal_mean(&f) == 3000);
    n21_thermal_add(&f, 3729, 2899, 2900);
    assert(isnan(n21_thermal_mean(&f)));
    static const struct { uint16_t raw; int mv; } bad[] = {
        {0, 5}, {4095, 2870}, {3200, 0}, {4096, 3000}, {3310, 2640},
    };
    for (unsigned i = 0; i < sizeof bad / sizeof *bad; ++i) {
        f = (n21_thermal_frame_t){0};
        float limit = i == 1 ? 2900 : 2638;
        n21_thermal_add(&f, 2700, 2168, limit);
        n21_thermal_add(&f, bad[i].raw, bad[i].mv, limit);
        n21_thermal_add(&f, 2700, 2168, limit);
        assert(isnan(n21_thermal_mean(&f)));
    }
    tests++;
}

static void test_ct_unread_frames(void)
{
    /* At non-nominal zero each competing pair selects opposite polarities
     * if evaluated around 1650 mV. Only the correct peak exceeds 40.975 A. */
    static const struct { float zero, peak, later; n21_fault_t fault; } cases[] = {
        {0, 2350, 1150, N21_FAULT_TANK_PEAK},
        {0, 950, 2150, N21_FAULT_TANK_PEAK},
        {1770, 1110, 2290, N21_FAULT_TANK_PEAK},
        {1480, 2140, 920, N21_FAULT_TANK_PEAK},
        {2000, 2851, 200, N21_FAULT_TANK_PEAK}, /* absolute high rail wins */
        {1200, 49, 2400, N21_FAULT_CT_MON},      /* absolute low rail wins */
        {1650, NAN, 1650, N21_FAULT_CT_MON},
    };
    for (unsigned i = 0; i < sizeof cases / sizeof cases[0]; ++i) {
        fake_reset(true);
        n21_config_t c = commissioned_cfg();
        c.mode = N21_MODE_BENCH;
        c.analog.ct_mon_zero_mv = cases[i].zero;
        n21_hw_ops_t o = ops();
        o.read_adc1 = f_ct_stream;
        assert(n21_binding_init(&B, &c, &o, NULL) == N21_INIT_BENCH);
        n21_ct_frame_t first = {0}, later = {0};
        ct_stream = (n21_ct_snapshot_t){0};
        for (unsigned j = 0; j < 19; j++) n21_ct_add(&first, j == 4 ? cases[i].peak : cases[i].later);
        n21_ct_add(&later, cases[i].later);
        n21_ct_publish(&ct_stream, &first, F.now);
        F.now += 800;
        n21_ct_publish(&ct_stream, &later, F.now);
        n21_ct_snapshot_t copy = ct_stream;
        float mv = 0;
        assert(n21_ct_take(&copy, F.now, cases[i].zero, &mv));
        assert(isnan(cases[i].peak) ? isnan(mv) : mv == cases[i].peak);
        n21_acquire_step(&B);
        assert(B.fault == cases[i].fault && inhibited());
        /* A second acquisition before DMA advances uses only the latest frame. */
        assert(n21_ct_take(&ct_stream, F.now + 625, cases[i].zero, &mv) && mv == cases[i].later);
    }
    tests++;
}

static void test_ct_stale_frames(void)
{
    n21_ct_snapshot_t s = {0};
    n21_ct_frame_t empty = {0}, low = {0}, high = {0}, idle = {0};
    n21_ct_add(&low, 50);
    n21_ct_add(&high, 2850);
    n21_ct_add(&idle, 1650);
    float mv = 0;
    assert(!n21_ct_take(&s, 0, 0, &mv));
    n21_ct_publish(&s, &low, 1000);
    n21_ct_publish(&s, &high, 1800);
    /* At either exact rail the calibrated deviation still decides. */
    n21_ct_snapshot_t copy = s;
    assert(n21_ct_take(&copy, 1800, 1800, &mv) && mv == 50);
    assert(n21_ct_take(&s, 1800, 1200, &mv) && mv == 2850);
    n21_ct_publish(&s, &empty, 2600);
    n21_ct_publish(&s, &idle, 3400);
    assert(n21_ct_take(&s, 3400, 0, &mv) && isnan(mv));
    n21_ct_publish(&s, &high, 4200);
    assert(!n21_ct_take(&s, 6201, 0, &mv)); /* stale, no drain */
    n21_ct_publish(&s, &idle, 6300);
    assert(n21_ct_take(&s, 6300, 0, &mv) && mv == 2850);
    assert(n21_ct_take(&s, 8300, 0, &mv) && mv == 1650);
    /* An interruption or unreported gap between fresh frames must be
     * surfaced once before the original peak can be consumed. */
    n21_ct_publish(&s, &low, 8300);
    n21_ct_invalidate(&s);
    n21_ct_publish(&s, &idle, 9100);
    assert(!n21_ct_take(&s, 9100, 0, &mv));
    assert(n21_ct_take(&s, 9200, 0, &mv) && mv == 50);
    n21_ct_publish(&s, &high, 9900);
    n21_ct_publish(&s, &idle, 11901);
    assert(!n21_ct_take(&s, 11901, 0, &mv));
    assert(n21_ct_take(&s, 11902, 0, &mv) && mv == 2850);
    assert(!n21_ct_take(&s, 11900, 0, &mv)); /* clock regression */
    tests++;
}

static void test_vbus_single_sample(void)
{
    /* A 64-result DMA frame normally has about 19 VBUS slots. Either fault
     * below would be hidden by a frame mean. Publish a clean frame before
     * acquisition to cover a delayed consumer, then another good acquisition
     * before the control tick. */
    n21_vbus_frame_t normal = {0};
    for (int i = 0; i < 19; ++i) n21_vbus_add(&normal, 956);
    n21_vbus_snapshot_t snap = {0};
    n21_vbus_publish(&snap, &normal);
    assert(n21_vbus_take(&snap) == 956);
    n21_vbus_frame_t empty = {0};
    n21_vbus_publish(&snap, &empty);
    assert(isnan(n21_vbus_take(&snap)));
    const float bad[] = {99, NAN, 1210};
    for (unsigned j = 0; j < sizeof bad / sizeof bad[0]; ++j) {
        fake_reset(true);
        n21_config_t c = commissioned_cfg();
        c.mode = N21_MODE_BENCH;
        n21_hw_ops_t o = ops();
        assert(n21_binding_init(&B, &c, &o, NULL) == N21_INIT_BENCH);
        F.now += 625; n21_acquire_step(&B);
        assert(n21_bench_start(&B, 50, true) && F.gate);
        n21_vbus_frame_t frame = {0};
        for (int i = 0; i < 19; ++i) n21_vbus_add(&frame, i == 3 ? bad[j] : 956);
        n21_vbus_publish(&snap, &frame);
        n21_vbus_publish(&snap, &normal);
        F.vbus_force_mv = n21_vbus_take(&snap);
        assert(isnan(bad[j]) ? isnan(F.vbus_force_mv) : F.vbus_force_mv == bad[j]);
        F.now += 625; n21_acquire_step(&B);
        n21_vbus_publish(&snap, &normal);
        F.vbus_force_mv = n21_vbus_take(&snap);
        assert(F.vbus_force_mv == 956);
        F.now += 625; n21_acquire_step(&B);
        assert(!B.invalid); /* latest sample is valid, previous invalid must still stop */
        assert(!n21_bench_poll(&B) && inhibited());
        assert(B.fault == (bad[j] == 1210 ? N21_FAULT_VBUS_OVERRANGE : N21_FAULT_HW));
    }
    n21_vbus_frame_t invalid = {0}, over = {0};
    n21_vbus_add(&invalid, NAN);
    n21_vbus_add(&over, 1210);
    n21_vbus_add(&over, 99);
    n21_vbus_publish(&snap, &invalid);
    n21_vbus_publish(&snap, &over);
    n21_vbus_publish(&snap, &invalid);
    assert(n21_vbus_take(&snap) == 1210); /* trip takes precedence */
    n21_vbus_frame_t clean = {0};
    n21_vbus_add(&clean, 250);
    n21_vbus_add(&clean, 1209);
    n21_vbus_publish(&snap, &clean);
    assert(n21_vbus_take(&snap) == 729.5f);
    tests++;
}

static void test_vbus_qualification(void)
{
    fake_reset(true);
    n21_hw_ops_t o = ops();
    power_binding_t pb;
    n21_config_t c = commissioned_cfg();
    const n21_config_t defaults = n21_config_default();
    assert(!n21_vbus_qualified(NULL) && !n21_vbus_qualified(&defaults));
    assert(!defaults.vbus_trips_verified && defaults.vbus_error_bound_uv == 0);
    c.vbus_error_bound_uv = 20835; /* floor(5 V * 0.5 * 15.8 / 1895.8 * 1e6) */
    assert(n21_binding_init(&B, &c, &o, &pb) == N21_INIT_BIND);
    c.vbus_error_bound_uv++;
    assert(n21_binding_init(&B, &c, &o, &pb) == N21_INIT_NOT_CALIBRATED);
    c.vbus_error_bound_uv = 20000;
    c.analog.vbus_gain_trim = 1.1f;
    assert(n21_binding_init(&B, &c, &o, &pb) == N21_INIT_NOT_CALIBRATED);
    c.analog.vbus_gain_trim = 0.01f;
    assert(n21_binding_init(&B, &c, &o, &pb) == N21_INIT_NOT_CALIBRATED);
    c.analog.vbus_gain_trim = 1.0f;
    c.analog.vbus_offset_mv = NAN;
    assert(n21_binding_init(&B, &c, &o, &pb) == N21_INIT_NOT_CALIBRATED);
    c = commissioned_cfg();
    c.vbus_trips_verified = false;
    assert(n21_binding_init(&B, &c, &o, &pb) == N21_INIT_NOT_CALIBRATED);
    c.vbus_trips_verified = true;
    const unsigned rejected[] = {0, 20836, 50000};
    for (unsigned i = 0; i < sizeof rejected / sizeof rejected[0]; ++i) {
        c.vbus_error_bound_uv = rejected[i];
        c.mode = N21_MODE_COMMISSIONED;
        assert(n21_binding_init(&B, &c, &o, &pb) == N21_INIT_NOT_CALIBRATED && inhibited());
        c.mode = N21_MODE_BENCH;
        assert(n21_binding_init(&B, &c, &o, NULL) == N21_INIT_BENCH);
        for (int k = 0; k < 4; k++) { F.now += 625; n21_acquire_step(&B); }
        assert(!n21_bench_start(&B, 50, true) && !F.gate_on_calls && inhibited());
        F.permit = false;
        assert(!n21_request_interlock_reset(&B, true) && !F.resets);
        F.permit = true;
    }
    tests++;
}

static void test_bench_session(void)
{
    fake_reset(true);                              /* C53 run gate */
    n21_config_t c = commissioned_cfg();
    c.mode = N21_MODE_BENCH;
    c.freq.f_max_hz = 50000;
    n21_hw_ops_t o = ops();
    power_binding_t pb;
    assert(n21_binding_init(&B, &c, &o, &pb) == N21_INIT_BENCH && !pb.config.commissioned && pb.sample == NULL);
    assert(inhibited());
    assert(!n21_bench_start(&B, 100, false));                       /* needs confirmation */
    assert(!n21_bench_start(&B, c.bench_max_ms + 1, true));          /* bounded */
    for (int k = 0; k < 4; k++) { F.now += 625; n21_acquire_step(&B); }
    assert(n21_bench_start(&B, 50, true) && F.pads_live);
    for (int k = 0; k < 40; k++) {
        F.now += 625;
        n21_acquire_step(&B);
        assert(n21_bench_poll(&B));
    }
    for (int k = 0; k < 60 && n21_bench_poll(&B); k++) { F.now += 625; n21_acquire_step(&B); }
    assert(inhibited() && !B.bench_active);                         /* timed out */
    /* Fault during a session stops it */
    assert(n21_bench_start(&B, 1000, true));
    F.capture_skew = true;
    F.now += 625; n21_acquire_step(&B);
    assert(!n21_bench_poll(&B) && inhibited() && B.fault == N21_FAULT_PWM);
    assert(!n21_bench_start(&B, 100, true));                        /* latched */
    /* Stale acquisition stops it */
    fake_reset(true);
    o = ops();
    assert(n21_binding_init(&B, &c, &o, NULL) == N21_INIT_BENCH);
    F.now += 625; n21_acquire_step(&B);
    assert(n21_bench_start(&B, 1000, true));
    F.now += 5000;
    assert(!n21_bench_poll(&B) && inhibited());
    /* Interlock inconsistent (PERMIT with BUS_FAULT): refused */
    F.bus_fault = true;
    assert(!n21_bench_start(&B, 100, true) && inhibited());
    /* BENCH never binds the adapter */
    assert(F.resets == 0);
    tests++;
}

static void test_hw_failures(void)
{
    fake_reset(true);
    F.outputs_fail = true;
    n21_config_t c = commissioned_cfg();
    n21_hw_ops_t o = ops();
    power_binding_t pb;
    assert(n21_binding_init(&B, &c, &o, &pb) == N21_INIT_ERROR && inhibited());
    fake_reset(true);
    F.program_fail = true;
    o = ops();
    assert(n21_binding_init(&B, &c, &o, &pb) == N21_INIT_ERROR && inhibited());
    /* Missing HAL entry */
    fake_reset(true);
    o = ops();
    o.read_ct_zc = NULL;
    assert(n21_binding_init(&B, &c, &o, &pb) == N21_INIT_ERROR && inhibited());
    tests++;
}

/* ============================================================ stage 15: tank ceiling and loop */
static void test_tank_ceiling_config(void)
{
    fake_reset(true);
    n21_hw_ops_t o = ops();
    power_binding_t pb;
    /* Each commissioning step's ceiling binds with its derived trips (PLAN section 4). */
    static const struct { float a, peak, rms; } step[] = {{17.5f, 40.975f, 18.375f}, {18, 42.06f, 18.9f},
                                                          {20, 46.4f, 21.0f},
                                                          {22, 50.74f, 23.1f}, {24, 55.08f, 25.2f}};
    for (unsigned i = 0; i < sizeof step / sizeof step[0]; i++) {
        n21_config_t c = commissioned_cfg();
        assert(n21_config_set_tank_ceiling(&c, step[i].a));
        assert(NEAR(c.tank_peak_trip_a, step[i].peak, 1e-3) && NEAR(c.tank_rms_trip_a, step[i].rms, 1e-3));
        assert(NEAR(c.tank_crest_guard_a, 1.5 * step[i].a, 1e-3) && c.limits.tank_limit_a == step[i].a);
        assert(n21_binding_init(&B, &c, &o, &pb) == N21_INIT_BIND);
    }
    n21_config_t c = commissioned_cfg();
    assert(n21_config_set_tank_ceiling(&c, 24));
    c.tank_peak_trip_a = 62;                        /* stale 28 A trip exceeds the 24 A bound */
    assert(n21_binding_init(&B, &c, &o, &pb) == N21_INIT_ERROR);
    c.tank_peak_trip_a = 45;                        /* a bench may lower a trip, never raise it */
    c.tank_rms_trip_a = 20;
    c.tank_crest_guard_a = 30;
    assert(n21_binding_init(&B, &c, &o, &pb) == N21_INIT_BIND);
    c = commissioned_cfg();
    c.tank_peak_trip_a = 62;                        /* 62 A with the 17.5 A default ceiling: refused */
    assert(n21_binding_init(&B, &c, &o, &pb) == N21_INIT_ERROR);
    c = commissioned_cfg();
    c.tank_rms_trip_a = 18.5f;                      /* > 1.05 x 17.5 A = 18.375 A (config_ok's bound) */
    assert(n21_binding_init(&B, &c, &o, &pb) == N21_INIT_ERROR);
    c = commissioned_cfg();
    c.tank_crest_guard_a = 27;                      /* > 1.5 x 17.5 A = 26.25 A */
    assert(n21_binding_init(&B, &c, &o, &pb) == N21_INIT_ERROR);
    c = commissioned_cfg();
    assert(!n21_config_set_tank_ceiling(&c, 28.01f));
    assert(n21_binding_init(&B, &c, &o, &pb) == N21_INIT_ERROR);
    c = commissioned_cfg();
    assert(n21_config_set_tank_ceiling(&c, 24.1f)); /* a board without s59's sensor stops at 24 A */
    assert(n21_binding_init(&B, &c, &o, &pb) == N21_INIT_ERROR);
    c = commissioned_cfg();
    c.limits.tank_limit_a = 28;                     /* bypassing the setter is refused too */
    assert(n21_binding_init(&B, &c, &o, &pb) == N21_INIT_ERROR);
    c = commissioned_cfg();
    c.freq.f_res_margin = 1.0f;                     /* loop config is part of config_ok */
    assert(n21_binding_init(&B, &c, &o, &pb) == N21_INIT_ERROR);
    tests++;
}

static void test_rms_trip_is_half_cycle(void)
{
    /* Envelope crest 25.5 A per sample (a per-sample 18.375 A trip would latch; under the 26.25 A
     * crest guard) but the half-cycle RMS is 25.5 / sqrt 2 = 18.0 A, under the 18.375 A trip: runs. */
    fake_reset(true);
    F.tank_rms_on = 25.5f;
    F.lag_deg = 80; /* low power: inside the 15 A inlet trip */
    assert(bind_commissioned(commissioned_cfg()));
    power_set_level(80);
    run_ms(1000);
    n21_telemetry_t t;
    n21_telemetry(&B, &t);
    assert(F.gate && test_pwm_generation() && t.fault == N21_FAULT_NONE);
    assert(NEAR(t.last_half.est.tank_rms_a, 18.0, 0.3) && t.last_half.rms_sample_max_a > 24.5f);
    tests++;
}

/* Pan on the RLC fake: L 55 uH, C 0.5 uF, R 1.4 ohm (f_res 30.35 kHz, Q 7.5). */
static void model_pan(void) { F.model_L = 55e-6; F.model_C = 0.5e-6; F.model_R = 1.4; }

static n21_config_t loop_cfg(float ceiling)
{
    n21_config_t c = commissioned_cfg();
    c.freq.f_max_hz = 60000;
    assert(n21_config_set_tank_ceiling(&c, ceiling));
    return c;
}

static void test_freq_loop_live(void)
{
    fake_reset(true);
    model_pan();
    assert(bind_commissioned(loop_cfg(24)));
    run_ms(100);
    assert(F.pads_live && !F.gate && F.programmed.period == 1334 && F.updates == 0); /* 60 kHz, idle */
    power_set_level(100);
    run_ms(2500);
    n21_telemetry_t t;
    n21_telemetry(&B, &t);
    assert(F.gate && test_pwm_generation() && t.fault == N21_FAULT_NONE);
    /* Descended from 60 kHz through live updates, each <= step_up (1 kHz, plus even-period rounding). */
    assert(F.updates > 50 && F.max_update_hz <= 1100 && F.programs == 1);
    bridge_cycle_t want;
    assert(t.freq_hz < 40000 && t.freq_hz >= 35000 && bridge_plan_cycle(80000000u, t.freq_hz, 200, 1.0f, &want) &&
           F.programmed.period == want.period);
    /* Pan identified, f_res estimate within ~2 % (the fake's fit sits 1.9-2.0 % low whatever the
     * RMS estimator: 29759 Hz before the time-weighted half RMS, 29749 Hz after; hence 650 Hz); settled on the
     * 24 A ceiling (half-cycle RMS). */
    assert(t.pan_present && t.ceiling_eff_a == 24.0f && NEAR(t.f_res_hz, 30350, 650) && t.q < 10);
    assert(t.last_half.est.tank_rms_a <= 24.0f * 1.005f && t.last_half.est.tank_rms_a >= 24.0f * 0.93f);
    assert(t.freq_hz >= 1.05 * 30350 && t.floor_hz >= 35000);
    /* Never below the floor or above f_max at any update. */
    assert(80e6 / F.max_period >= 35000 - 1 && 80e6 / F.min_period <= 60000 + 1);
    /* Gate off: the loop resets and the frequency walks back to f_max in bounded steps, no trip. */
    power_set_level(0);
    unsigned before = F.updates;
    run_ms(500);
    n21_telemetry(&B, &t);
    assert(!F.gate && F.pads_live && test_pwm_generation() && t.fault == N21_FAULT_NONE);
    assert(t.freq_hz == 60000 && F.programmed.period == 1334 && F.updates > before + 20);
    assert(F.max_update_hz <= 1100 && F.resets == 0);
    tests++;
}

/* Controller L3 coil-sensor fault: the thermal clamp lowers the ceiling the loop holds (a raised
 * 24 A -> the 17.5 A shipping ceiling, COIL_SENSOR_FAULT_TANK_MAX_A) at run time, without a trip;
 * clearing it restores the commissioned ceiling. */
static void test_thermal_tank_limit_live(void)
{
    fake_reset(true);
    model_pan();
    assert(bind_commissioned(loop_cfg(24)));
    assert(!n21_set_thermal_tank_limit(&B, true, NAN) && !n21_set_thermal_tank_limit(&B, true, 5.0f));
    assert(!n21_set_thermal_tank_limit(NULL, true, TANK_CEILING_DEFAULT_A) && !B.thermal_limited);
    run_ms(100);
    power_set_level(100);
    run_ms(2500);
    n21_telemetry_t t;
    n21_telemetry(&B, &t);
    assert(t.pan_present && t.ceiling_eff_a == 24.0f && t.fault == N21_FAULT_NONE);
    assert(n21_set_thermal_tank_limit(&B, true, TANK_CEILING_DEFAULT_A));
    float worst = 0;
    for (int k = 0; k < 20; k++) {
        run_ms(100);
        n21_telemetry(&B, &t);
        assert(t.fault == N21_FAULT_NONE);
        if (k >= 5 && t.have_half && t.last_half.est.tank_rms_a > worst) worst = t.last_half.est.tank_rms_a;
    }
    assert(t.ceiling_eff_a == TANK_CEILING_DEFAULT_A && worst <= TANK_CEILING_DEFAULT_A * 1.005f &&
           worst > TANK_CEILING_DEFAULT_A - 3);
    /* Reject a stale high clamp without cancelling the active derating. */
    assert(!n21_set_thermal_tank_limit(&B, true, 28.1f));
    assert(B.thermal_limited && B.thermal_limit_a == TANK_CEILING_DEFAULT_A);
    assert(n21_set_thermal_tank_limit(&B, true, 24.0f));
    run_ms(200);
    n21_telemetry(&B, &t);
    assert(t.ceiling_eff_a == 24.0f);
    /* a slow fan's 26.5 A over a board that was set lower: the lower one stays */
    assert(n21_set_thermal_tank_limit(&B, true, 26.5f));
    run_ms(200);
    n21_telemetry(&B, &t);
    assert(B.thermal_limited && t.ceiling_eff_a == 24.0f);
    assert(n21_set_thermal_tank_limit(&B, false, 0.0f) && !B.thermal_limited);
    power_set_level(0);
    run_ms(500);
    tests++;
}

static void test_no_pan_clamp_live(void)
{
    /* Empty coil (R 0.2 ohm, 66.5 uH, bank at its -10 % corner 0.45 uF): with a 24 A ceiling
     * configured the tank stays <= the 17.5 A no-pan clamp. The clamp is the layer under the
     * no-pan stop (test_no_pan_stop_live), so the stop is off here to see it for 3 s. */
    fake_reset(true);
    F.model_L = 66.5e-6; F.model_C = 0.45e-6; F.model_R = 0.2;
    F.vbus_peak = 190.0f; /* enough drive that the empty coil would pass 22 A at the floor */
    n21_config_t c = loop_cfg(24);
    c.freq.no_pan_stop = false;
    assert(bind_commissioned(c));
    power_set_level(100);
    float worst = 0;
    for (int k = 0; k < 30; k++) {
        run_ms(100);
        n21_telemetry_t t;
        n21_telemetry(&B, &t);
        assert(!t.pan_present && t.ceiling_eff_a == TANK_CEILING_DEFAULT_A && t.fault == N21_FAULT_NONE);
        if (t.have_half && t.last_half.est.tank_rms_a > worst) worst = t.last_half.est.tank_rms_a;
    }
    assert(worst <= TANK_CEILING_DEFAULT_A * 1.005f && worst > TANK_CEILING_DEFAULT_A - 3 && test_pwm_generation());
    /* The empty coil really would exceed the clamp (and the old 22 A one) at the 35 kHz floor. */
    F.programmed.period = 2286;
    assert(0.900316316 * 190.0 / sqrt(2.0) / model_z(NULL) > 22.5);
    tests++;
}

/* Coil of record (coil study temper-coil-r1): the empty coil, 77 uH / 0.13 ohm on the 0.5 uF
 * bank, and the cast-iron reference pan, 46 uH / 4.3 ohm. */
static void model_no_pan(void) { F.model_L = 77e-6; F.model_C = 0.5e-6; F.model_R = 0.13; }
static void model_cast_iron(void) { F.model_L = 46e-6; F.model_C = 0.5e-6; F.model_R = 4.3; }

/* Milliseconds until RUN_EN is low (polled every ms), 0 if it stays high for max_ms. */
static unsigned ms_until_gate_off(unsigned max_ms)
{
    for (unsigned ms = 1; ms <= max_ms; ms++) {
        run_ms(1);
        if (!F.gate) return ms;
    }
    return 0;
}

/* F4: the empty coil is stopped (it used to hold 12-16 A at 35 kHz for as long as power was
 * requested), the refusal holds without a fault until the request is withdrawn, and a pan lifted
 * mid-cook is stopped the same way, well inside UL 858 47.8's 30 s. */
static bool no_pan_stopped_live(bool stop_on, uint8_t level)
{
    fake_reset(true);
    model_no_pan();
    n21_config_t c = loop_cfg(TANK_CEILING_DEFAULT_A);
    c.freq.no_pan_stop = stop_on;
    assert(bind_commissioned(c));
    run_ms(100);
    power_set_level(level);
    run_ms(100);
    assert(F.gate && test_pwm_generation());
    unsigned ms = 0;
    uint32_t f_low = 60000;
    for (unsigned k = 1; k <= 5000 && !ms; k++) {
        run_ms(1);
        if (F.gate && 80e6 / F.programmed.period < f_low) f_low = (uint32_t)(80e6 / F.programmed.period);
        if (!F.gate) ms = k;
    }
    n21_telemetry_t t;
    n21_telemetry(&B, &t);
    assert(t.fault == N21_FAULT_NONE && test_pwm_generation() && F.resets == 0);
    if (!ms) {
        assert(t.pan_refusal == N21_PAN_OK && F.gate); /* the old behaviour: runs on */
        return false;
    }
    /* The lowest request (1 % = 18 W) holds the empty coil above the floor (~37.8 kHz); 50 %
     * walks it to 35 kHz. Either way: 240 halves of evidence from the first half after RUN_EN
     * rose (2.0 s), plus the half the start fell in and <= one 10 ms tick. */
    assert(level == 1 ? f_low > 36000 : f_low < 35500);
    double since_rise_ms = (double)(F.now - F.gate_rise_us) / 1000.0;
    assert(since_rise_ms >= 2000 && since_rise_ms <= 2020);
    assert(t.pan_refusal == N21_PAN_NO_PAN_STOP && F.pads_live && !F.gate);
    return true;
}

static void test_no_pan_stop_live(void)
{
    assert(no_pan_stopped_live(true, 1));
    power_set_level(0);
    run_ms(100);
    assert(no_pan_stopped_live(true, 50));
    n21_telemetry_t t;
    /* Held: 3 s more with the request standing, no new RUN_EN rise, no fault. */
    unsigned rises = B.gate_rises, gate_calls = F.gate_on_calls;
    run_ms(3000);
    n21_telemetry(&B, &t);
    assert(!F.gate && B.gate_rises == rises && F.gate_on_calls == gate_calls && t.fault == N21_FAULT_NONE);
    assert(t.pan_refusal == N21_PAN_NO_PAN_STOP && F.pads_live && test_pwm_generation());
    /* A pan put back does not restart it either: the reset is manual. */
    model_cast_iron();
    run_ms(1000);
    assert(!F.gate && B.gate_rises == rises);
    /* Withdrawn and requested again: a new start, and a real pan runs (10 s, no stop). */
    power_set_level(0);
    run_ms(100);
    n21_telemetry(&B, &t);
    assert(t.pan_refusal == N21_PAN_OK && !F.gate);
    power_set_level(50);
    run_ms(10000);
    n21_telemetry(&B, &t);
    assert(F.gate && t.pan_refusal == N21_PAN_OK && t.fault == N21_FAULT_NONE && t.pan_present);
    /* Lifted mid-cook: RUN_EN low 2.0 s later (+ a tick), held refused. */
    model_no_pan();
    unsigned ms = ms_until_gate_off(30000);
    n21_telemetry(&B, &t);
    assert(ms >= 1990 && ms <= 2030 && t.pan_refusal == N21_PAN_NO_PAN_STOP && t.fault == N21_FAULT_NONE);
    power_set_level(0);
    run_ms(100);
    /* Negative control: with the stop off the same check fails (the empty coil runs on). */
    assert(!no_pan_stopped_live(false, 50) && !no_pan_stopped_live(false, 1));
    assert(F.gate);
    power_set_level(0);
    run_ms(100);
    tests++;
}

static void test_power_level_live(void)
{
    /* power_set_level -> adapter requested_w -> the loop's power target (input-side watts). */
    fake_reset(true);
    model_pan();
    assert(bind_commissioned(loop_cfg(24)));
    n21_telemetry_t t;
    float p[3];
    const uint8_t level[3] = {20, 35, 15}; /* 360, 630, 270 W of the 1800 W max_power_w */
    for (unsigned i = 0; i < 3; i++) {
        power_set_level(level[i]);
        run_ms(2500);
        n21_telemetry(&B, &t);
        float req = 1800.0f * level[i] / 100.0f;
        p[i] = t.last_half.est.p_in_w;
        assert(F.gate && test_pwm_generation() && t.fault == N21_FAULT_NONE);
        assert(p[i] >= 0.94f * req * 0.98f && p[i] <= 1.06f * req * 1.02f); /* band + half jitter */
        assert(t.freq_reason == TF_HOLD_POWER && t.last_half.est.tank_rms_a < 24 * 0.98f);
    }
    assert(F.max_update_hz <= 1100 && F.resets == 0);
    /* Full level: the 24 A limit wins over the 1800 W request. */
    power_set_level(100);
    run_ms(2500);
    n21_telemetry(&B, &t);
    assert(t.last_half.est.tank_rms_a <= 24 * 1.005f && t.last_half.est.tank_rms_a > 22 &&
           t.last_half.est.p_in_w < 1800 * 0.9f && t.freq_reason != TF_HOLD_POWER);
    /* Below the 60 kHz minimum (~73 W for this pan): capped at 60 kHz, still running. */
    power_set_level(2); /* 36 W */
    run_ms(2500);
    n21_telemetry(&B, &t);
    assert(t.freq_hz == 60000 && t.freq_reason == TF_POWER_AT_FMAX && F.gate && test_pwm_generation());
    /* Zero stops the bridge, as before. */
    power_set_level(0);
    run_ms(200);
    assert(!F.gate && test_pwm_generation());
    tests++;
}

static void test_freq_update_failure(void)
{
    /* A failed live retime: the adapter trips, pads low, latched. */
    fake_reset(true);
    model_pan();
    assert(bind_commissioned(loop_cfg(22)));
    power_set_level(100);
    run_ms(300);
    assert(F.gate && F.updates > 0);
    F.update_fail = true;
    run_ms(100);
    assert(inhibited() && !test_pwm_generation());
    F.update_fail = false;
    power_set_level(100);
    run_ms(200);
    assert(inhibited() && F.resets == 0);
    tests++;
}

/* Stage 16: the auxiliary allowance in force. Worst case (PS3 at full blower) until the blower
 * schedule reports; a fresh value is followed down at once and up by aux_slew_a per closed half;
 * a stale or invalid one goes back to the worst case; the idle inlet bound is the allowance. */
static void test_aux_allowance_live(void)
{
    fake_reset(true);
    G_aux = NAN;
    n21_config_t c = commissioned_cfg();
    float worst = c.limits.aux_max_a;
    assert(NEAR(worst, AUX_WORST_A, 0.0005) && c.limits.aux_min_a == 0.26f && c.aux_slew_a == 0.05f);
    assert(bind_commissioned(c));
    n21_telemetry_t t;
    n21_telemetry(&B, &t);
    assert(t.aux_a == worst);
    run_ms(100);
    n21_telemetry(&B, &t);
    assert(t.aux_a == worst && t.have_half && NEAR(t.last_half.est.inlet_bound_a, worst, 1e-4)); /* idle */
    /* Blower off: down at once. */
    assert(n21_set_aux_allowance(&B, 0.31f));
    run_ms(20);
    n21_telemetry(&B, &t);
    assert(t.aux_a == 0.31f && NEAR(t.last_half.est.inlet_bound_a, 0.31, 1e-4));
    /* Speed-up scheduled to 0.8 A: 0.05 A per half, never a step. */
    assert(n21_set_aux_allowance(&B, AUX_STEP_A));
    uint32_t h0 = t.halves_ok, h_start = t.halves_ok;
    float prev = t.aux_a;
    for (unsigned k = 0; k < 40; k++) {
        run_ms(5);
        n21_telemetry(&B, &t);
        unsigned dh = t.halves_ok - h0;
        assert(t.aux_a - prev <= 0.05f * (float)dh + 1e-4f);
        assert(t.aux_a <= 0.31f + 0.05f * (float)(t.halves_ok - h_start) + 1e-4f);
        h0 = t.halves_ok;
        prev = t.aux_a;
    }
    assert(t.aux_a == AUX_STEP_A);
    /* Out of range or NaN: the worst case. */
    const float bad[] = {0.1f, 3.0f, NAN, INFINITY};
    for (unsigned k = 0; k < 4; k++) {
        assert(n21_set_aux_allowance(&B, 0.31f));
        run_ms(20);
        assert(n21_set_aux_allowance(&B, bad[k]));
        run_ms(300);
        n21_telemetry(&B, &t);
        assert(t.aux_a == worst);
    }
    /* Stale: no update for > aux_max_age_us (the thermal task stopped): back to the worst case. */
    assert(n21_set_aux_allowance(&B, 0.31f));
    run_ms(400);
    n21_telemetry(&B, &t);
    assert(t.aux_a == 0.31f);
    run_ms(200 + 300);
    n21_telemetry(&B, &t);
    assert(t.aux_a == worst);
    assert(!n21_set_aux_allowance(NULL, 0.31f));
    /* Default config: the knobs are validated. */
    c = commissioned_cfg();
    power_binding_t pb;
    n21_hw_ops_t o = ops();
    c.aux_slew_a = 0;
    assert(n21_binding_init(&B, &c, &o, &pb) == N21_INIT_ERROR);
    c = commissioned_cfg();
    c.aux_max_age_us = 5000000u;
    assert(n21_binding_init(&B, &c, &o, &pb) == N21_INIT_ERROR);
    tests++;
}

/* ============================================================ stuck-low RMS plausibility */
/* A commissioned run at 60 % power with CT_MON following the tank and the half-cycle RMS healthy. */
static void plaus_start(void)
{
    fake_reset(true);
    F.ct_follow = true;
    assert(bind_commissioned(commissioned_cfg()));
    power_set_level(60);
    run_ms(300);
    assert(F.gate && test_pwm_generation() && B.fault == N21_FAULT_NONE);
}
/* Runs up to max_ms; returns the time to the first latch, or 0 when none happened. */
static unsigned plaus_run(unsigned max_ms)
{
    for (unsigned ms = 1; ms <= max_ms; ms++) {
        run_ms(1);
        if (B.fault != N21_FAULT_NONE) return ms;
    }
    return 0;
}
static void test_rms_plausibility(void)
{
    /* The rule itself: 2.17 x 1.20 = 2.604, judged only above 6 A of CT_MON peak. */
    assert(!tank_rms_implausible(10.0f, 25.9f) && tank_rms_implausible(10.0f, 26.2f));
    assert(!tank_rms_implausible(0.0f, 5.9f) && tank_rms_implausible(0.0f, 6.1f)); /* floor */
    assert(!tank_rms_implausible(0.0f, 0.0f) && !tank_rms_implausible(20.0f, 28.0f));
    assert(tank_rms_implausible(NAN, 10.0f) && tank_rms_implausible(10.0f, NAN));

    /* Healthy sine envelope (crest 2.0): half-cycle RMS 14.1 A, CT peak up to 28.3 A. */
    plaus_start();
    assert(plaus_run(3000) == 0);
    n21_telemetry_t t;
    n21_telemetry(&B, &t);
    assert(NEAR(t.last_half.est.tank_rms_a, 20 / sqrtf(2), 0.4) && t.last_half.ct_abs_max_a > 20.0f &&
           t.last_half.ct_abs_max_a <= 28.5f);

    /* Worst healthy crest the firmware allows for, 2.17, with every sample on the carrier crest. */
    plaus_start();
    F.ct_scale = 2.17f / 2.0f; F.ct_lock = true;
    assert(plaus_run(2000) == 0);
    /* Margin 1.20 (threshold 2.60): 2.34 and 2.55, locked on the crest, still run; 2.70 latches. */
    static const float ok_crest[] = {2.24f, 2.34f, 2.55f};
    for (unsigned k = 0; k < 3; k++) {
        plaus_start();
        F.ct_scale = ok_crest[k] / 2.0f; F.ct_lock = true;
        assert(plaus_run(2000) == 0);
    }
    plaus_start();
    F.ct_scale = 2.70f / 2.0f; F.ct_lock = true;
    assert(plaus_run(2000) > 0 && B.fault == N21_FAULT_RMS_CHANNEL);
    /* ADC-lock case: the study's 2.30 crest with every CT_MON sample on the crest phase, 20+ halves. */
    plaus_start();
    F.ct_scale = 2.30f / 2.0f; F.ct_lock = true;
    assert(plaus_run(250) == 0 && B.fault == N21_FAULT_NONE && F.gate);

    /* Stuck low: the AD8436 chain reads 0 while the tank runs. Latched as the RMS-channel fault,
     * after the debounce (6 halves = 50 ms, +- the half in progress) and before the 100 ms overrun. */
    plaus_start();
    F.rms_stuck = true;
    unsigned ms = plaus_run(300);
    assert(ms >= 40 && ms <= 75 && B.fault == N21_FAULT_RMS_CHANNEL);
    run_ms(60);
    assert(inhibited() && !test_pwm_generation() && F.resets == 0);
    /* A channel that reads half the true RMS (ratio 4.0) is caught too. */
    plaus_start();
    F.rms_gain = 0.5f;
    ms = plaus_run(300);
    assert(ms >= 40 && ms <= 75 && B.fault == N21_FAULT_RMS_CHANNEL);
    /* ... and one 10 % low is not implausible by this rule (it needs the bench trim, Step 6.1). */
    plaus_start();
    F.rms_gain = 0.9f;
    assert(plaus_run(2000) == 0);

    /* Debounce: a short excursion of 4 halves (33 ms, at most 5 touched) never latches ... */
    plaus_start();
    F.rms_stuck = true;
    run_ms(33);
    F.rms_stuck = false;
    assert(plaus_run(1000) == 0);
    /* ... and stuck for 8 halves does. */
    plaus_start();
    F.rms_stuck = true;
    assert(plaus_run(66) > 0 || (run_ms(10), B.fault != N21_FAULT_NONE));

    /* Burst edges: 4 on / 4 off, and 2 on / 2 off (every ON half is an edge), with the first and
     * last ON half read at half scale because the converter is still settling: no latch. */
    static const unsigned pat[][2] = {{8, 4}, {4, 2}, {12, 6}};
    for (unsigned k = 0; k < 3; k++) {
        plaus_start();
        F.burst_period = pat[k][0]; F.burst_on = pat[k][1]; F.edge_low = true;
        assert(plaus_run(3000) == 0);
        assert(F.gate && test_pwm_generation());
    }
    /* A stuck-low channel is still caught inside a long burst (ON run of 12 halves). */
    plaus_start();
    F.burst_period = 24; F.burst_on = 12; F.rms_stuck = true;
    assert(plaus_run(1000) > 0 && B.fault == N21_FAULT_RMS_CHANNEL);

    /* Near resonance on the series-RLC fake: the loop walks down to 1.05 f_res and holds the
     * 24 A ceiling with CT_MON following the same current: no latch. */
    fake_reset(true);
    model_pan();
    F.ct_follow = true;
    assert(bind_commissioned(loop_cfg(24)));
    run_ms(100);
    power_set_level(100);
    assert(plaus_run(2500) == 0);
    n21_telemetry(&B, &t);
    assert(F.gate && t.pan_present && t.freq_hz < 40000 && t.fault == N21_FAULT_NONE);
    /* The same pan with a stuck-low channel is caught. */
    fake_reset(true);
    model_pan();
    F.ct_follow = true;
    assert(bind_commissioned(loop_cfg(24)));
    run_ms(100);
    power_set_level(100);
    run_ms(1500);
    F.rms_stuck = true;
    assert(plaus_run(300) > 0 && B.fault == N21_FAULT_RMS_CHANNEL);
    tests++;
}

/* ============================================================ start sequence (C39, B13 H2 check 2) */
static n21_telemetry_t tele(void)
{
    n21_telemetry_t t;
    n21_telemetry(&B, &t);
    return t;
}

static void test_start_check_default_matches_config(void)
{
    n21_config_t c = n21_config_default();
    assert(c.start_check_us == BIAS_GOOD_PERMIT_RISE_MS * 1000u);
    /* Bounded: a missing or absurd wait is a refused configuration. */
    fake_reset(true);
    n21_hw_ops_t o = ops();
    power_binding_t pb;
    c = commissioned_cfg();
    c.start_check_us = 0;
    assert(n21_binding_init(&B, &c, &o, &pb) == N21_INIT_ERROR);
    c.start_check_us = 20000;
    assert(n21_binding_init(&B, &c, &o, &pb) == N21_INIT_ERROR);
    /* The wait needs a delay op (COMMISSIONED and BENCH). */
    c = commissioned_cfg();
    o.delay_us = NULL;
    assert(n21_binding_init(&B, &c, &o, &pb) == N21_INIT_ERROR && inhibited());
    tests++;
}

/* RUN_EN rises only with the pads forced low; BIAS_GOOD is read start_check_us later and only
 * then are the pads released (DECISIONS C39). Once per start: the per-tick set_request(true)
 * does not run the sequence again. */
static void test_start_order_c39(void)
{
    fake_reset(true);
    unsigned rise0 = c39_gate_rise_with_pads_live, early0 = c39_pads_released_early;
    assert(bind_commissioned(commissioned_cfg()));
    run_ms(100);
    assert(F.pads_live && !F.gate && !permit_rb() && test_pwm_generation()); /* armed idle */
    unsigned reads0 = F.bias_reads;
    power_set_level(50);
    run_ms(200);
    n21_telemetry_t t = tele();
    assert(F.gate && F.pads_live && test_pwm_generation() && t.gate_on && !t.bias_refused);
    assert(t.gate_rises == 1 && F.bias_reads == reads0 + 1 && F.delays >= 1);
    assert(t.gate_edge_us == F.gate_rise_us);
    assert(c39_gate_rise_with_pads_live == rise0 && c39_pads_released_early == early0);
    /* Running on: no new start, no new read, RUN_EN stays up. */
    unsigned on_calls = F.gate_on_calls;
    run_ms(1000);
    t = tele();
    assert(t.gate_rises == 1 && F.bias_reads == reads0 + 1 && F.gate && F.gate_on_calls > on_calls);
    assert(t.gate_edge_us == F.gate_rise_us);
    /* A stop and a new request is a new start (under P, BIAS_GOOD fell with PERMIT). */
    power_set_level(0);
    run_ms(50);
    t = tele();
    assert(!F.gate && F.pads_live && !t.gate_on && t.gate_edge_us > F.gate_rise_us);
    power_set_level(30);
    run_ms(100);
    t = tele();
    assert(F.gate && t.gate_rises == 2 && F.bias_reads == reads0 + 2 && test_pwm_generation());
    assert(c39_gate_rise_with_pads_live == rise0 && c39_pads_released_early == early0);
    tests++;
}

/* BIAS_GOOD not high start_check_us after RUN_EN: RUN_EN drops again, the pads go back to idle
 * qualification, the request is held refused (no retry per tick), no fault; withdrawing the
 * request clears it, and a later start with the bias up runs. */
static void test_start_refused_bias_low(void)
{
    fake_reset(true);
    F.bias_ok = false;
    assert(bind_commissioned(commissioned_cfg()));
    run_ms(100);
    power_set_level(50);
    run_ms(300);
    n21_telemetry_t t = tele();
    assert(t.bias_refused && !t.gate_on && !F.gate && F.pads_live && t.fault == N21_FAULT_NONE);
    assert(test_pwm_generation());           /* not tripped: a refusal is not a fault */
    assert(t.gate_rises == 1 && F.gate_on_calls == 1); /* one 2 ms RUN_EN pulse, then held low */
    assert(t.gate_edge_us > F.gate_rise_us && t.gate_edge_us - F.gate_rise_us >= 2000u);
    run_ms(500);
    t = tele();
    assert(t.bias_refused && t.gate_rises == 1 && F.gate_on_calls == 1 && test_pwm_generation());
    /* The state machine withdraws the request ("NO POWER BIAS"): refusal cleared. */
    power_set_level(0);
    run_ms(30);
    t = tele();
    assert(!t.bias_refused && !F.gate && test_pwm_generation());
    /* Bias up: the next start runs. */
    F.bias_ok = true;
    power_set_level(50);
    run_ms(200);
    t = tele();
    assert(!t.bias_refused && F.gate && t.gate_rises == 2 && test_pwm_generation());
    assert(c39_gate_rise_with_pads_live == 0 && c39_pads_released_early == 0 && pads_low_under_gate == 0);
    tests++;
}

/* The wait is the check's margin: a board whose J4.1 rises later than start_check_us is refused,
 * one inside it starts; an unreadable input is refused; a stuck-high BIAS_GOOD passes check 2
 * (check 1, in the platform, is the one that sees it). */
static void test_start_check_timing_and_read_failure(void)
{
    const uint32_t rise[] = {530, 1999, 2001, 5000};
    const bool ok[] = {true, true, false, false};
    for (unsigned k = 0; k < 4; k++) {
        fake_reset(true);
        F.bias_rise_us = rise[k];
        assert(bind_commissioned(commissioned_cfg()));
        run_ms(100);
        power_set_level(50);
        run_ms(200);
        n21_telemetry_t t = tele();
        assert(t.bias_refused == !ok[k] && F.gate == ok[k] && test_pwm_generation());
    }
    fake_reset(true);
    F.bias_read_fail = true;
    assert(bind_commissioned(commissioned_cfg()));
    run_ms(100);
    power_set_level(50);
    run_ms(200);
    assert(tele().bias_refused && !F.gate && test_pwm_generation());
    fake_reset(true);
    F.bias_ok = false;
    F.bias_stuck_high = true;
    assert(bind_commissioned(commissioned_cfg()));
    run_ms(100);
    power_set_level(50);
    run_ms(200);
    assert(!tele().bias_refused && F.gate);
    tests++;
}

/* No J4.1 input on this controller: the same order and wait, nothing read, nothing refused. */
static void test_start_not_fitted(void)
{
    fake_reset(true);
    F.bias_fitted = false;
    F.bias_ok = false;                       /* would refuse if it were read */
    assert(bind_commissioned(commissioned_cfg()));
    run_ms(100);
    power_set_level(50);
    run_ms(200);
    n21_telemetry_t t = tele();
    assert(F.gate && !t.bias_refused && F.bias_reads == 0 && F.delays >= 1 && t.gate_rises == 1);
    assert(c39_gate_rise_with_pads_live == 0 && c39_pads_released_early == 0 && pads_low_under_gate == 0);
    tests++;
}

/* PERMIT_RB must follow RUN_EN (C23). High with RUN_EN low: the gate can no longer remove
 * permission -> N21_FAULT_HW before arming. Low after RUN_EN rose with the latch granted (U37
 * output stuck low): the start fails, the adapter trips, pads and gate low. */
static void test_permit_rb_follows_gate(void)
{
    fake_reset(true);
    F.permit_stuck_high = true;
    assert(bind_commissioned(commissioned_cfg()));
    power_set_level(50);
    run_ms(300);
    assert(B.fault == N21_FAULT_HW && inhibited() && !test_pwm_generation() && F.gate_on_calls == 0);

    fake_reset(true);
    F.permit_stuck_low = true;
    assert(bind_commissioned(commissioned_cfg()));
    run_ms(100);
    assert(F.pads_live && !F.gate && test_pwm_generation()); /* idle: low is the expected level */
    power_set_level(50);
    run_ms(100);
    assert(inhibited() && !test_pwm_generation() && F.gate_on_calls == 1 && F.bias_reads == 0);
    /* Running, then U37 sticks high while the gate is off again. */
    fake_reset(true);
    assert(bind_commissioned(commissioned_cfg()));
    power_set_level(50);
    run_ms(300);
    power_set_level(0);
    run_ms(30);
    assert(!F.gate && test_pwm_generation());
    F.permit_stuck_high = true;
    run_ms(30);
    assert(B.fault == N21_FAULT_HW && inhibited() && !test_pwm_generation());
    tests++;
}

/* ---- application-level start, pan and stop ---- */
/* Power-up with the latch tripped: nothing arms until one operator request, then captures appear. */
static void test_arm_from_power_up(void)
{
    fake_power_up();
    assert(bind_commissioned(commissioned_cfg()));
    F.rail_ok = false;
    run_ms(300);
    assert(n21_arm_state(&B) == N21_ARM_SOURCE_BAD && !n21_request_interlock_reset(&B, true));
    F.rail_ok = true;
    run_ms(2000);
    F.trip_input = true;                      /* open coil NTC: a reset could not hold */
    assert(n21_arm_state(&B) == N21_ARM_SOURCE_BAD);
    F.trip_input = false;
    assert(n21_arm_state(&B) == N21_ARM_NEEDS_RESET && inhibited() && !test_pwm_generation());
    power_set_level(50);                      /* demand cannot arm it */
    run_ms(200);
    assert(inhibited() && F.resets == 0);
    power_set_level(0);
    assert(n21_request_interlock_reset(&B, true) && F.resets == 1);
    run_ms(300);
    assert(n21_arm_state(&B) == N21_ARM_ARMED && test_pwm_generation() && !F.gate && !power_service_tripped());
    power_set_level(50);
    run_ms(200);
    assert(F.gate);
    run_ms(200);
    n21_telemetry_t t;
    n21_telemetry(&B, &t);                    /* the phase is reported with its own time */
    assert(t.phase_meas_us != 0 && F.now - t.phase_meas_us <= 1250 && fabsf(t.phase_meas_rad - t.phi_rad) < 0.02f && t.phi_rad > 0);
    F.bus_fault = true;                       /* a trip while running needs a power cycle */
    run_ms(20);
    assert(inhibited() && power_service_tripped());
    /* Not used outside COMMISSIONED. */
    n21_config_t c = n21_config_default();
    n21_hw_ops_t o = ops();
    power_binding_t pb;
    assert(n21_binding_init(&B, &c, &o, &pb) == N21_INIT_INHIBITED && n21_arm_state(&B) == N21_ARM_NOT_USED);
    tests++;
}

/* A line outside 100 to 140 V before arming only waits; once armed it still trips. */
static void test_line_turned_up(void)
{
    fake_reset(true);
    F.permit = false;
    F.vbus_peak = 60.0f;
    assert(bind_commissioned(commissioned_cfg()));
    run_ms(500);
    assert(n21_arm_state(&B) == N21_ARM_NEEDS_RESET && n21_request_interlock_reset(&B, true));
    run_ms(1000);
    assert(n21_arm_state(&B) == N21_ARM_SETTLING && !power_service_tripped() && inhibited());
    F.vbus_peak = 120.0f;                     /* 85 V rms */
    run_ms(1000);
    assert(n21_arm_state(&B) == N21_ARM_SETTLING && !power_service_tripped());
    F.vbus_peak = 170.0f;
    run_ms(300);
    assert(n21_arm_state(&B) == N21_ARM_ARMED && !F.gate);
    F.film = false;                           /* the film would hold the old peak for seconds: not what is asked here */
    F.vbus_peak = 120.0f;                     /* 85 V rms */
    run_ms(300);
    assert(power_service_tripped() && inhibited());
    tests++;
}

/* Plugged in near the line crest: the bus starts far above the 231 V limit and bleeds down. Nothing may
 * latch or arm while it is high, BACK must not be offered, and a later over-range still latches. */
static void test_plug_in_surge(void)
{
    for (int hw_ovp = 0; hw_ovp <= 1; hw_ovp++) {
        fake_reset(true);
        F.permit = false;
        F.vbus_force_mv = 1500;
        F.bus_fault = hw_ovp;                 /* above 280 V the board's own comparator trips too */
        assert(bind_commissioned(commissioned_cfg()));
        run_ms(1500);
        F.bus_fault = false;
        run_ms(1500);
        assert(B.fault == N21_FAULT_NONE && !power_service_tripped() && inhibited() && F.outputs_on == 0);
        n21_telemetry_t t;
        n21_telemetry(&B, &t);                /* the console shows the raw reading even when it is rejected */
        assert(t.vbus_mv == 1500 && isnan(t.bus_v) && t.sample_invalid && F.now - t.sample_us <= 625);
        static const char *const NAME[] = {"none", "hardware", "bus over-range", "CT_MON", "tank peak", "RMS channel",
                                           "tank RMS", "phase", "CT_ZC stale", "PWM"};
        for (int f = N21_FAULT_NONE; f <= N21_FAULT_PWM; f++) assert(!strcmp(n21_fault_name((n21_fault_t)f), NAME[f]));
        assert(t.phase_meas_us == 0);
        assert(n21_arm_state(&B) == N21_ARM_SOURCE_BAD && !n21_request_interlock_reset(&B, true) && F.resets == 0);
        for (float mv = 1500; mv > 1150; mv -= 5) { /* bleeds down through the limit with ADC noise on it */
            F.vbus_force_mv = mv + (((int)mv / 5) & 1 ? 8.0f : -8.0f);
            run_ms(10);
            assert(B.fault == N21_FAULT_NONE && inhibited());
        }
        F.vbus_force_mv = 0;
        run_ms(300);
        F.now += 100000;                      /* acquisition stalled: BACK is not offered on old readings */
        assert(n21_arm_state(&B) == N21_ARM_SOURCE_BAD && !n21_request_interlock_reset(&B, true) && F.resets == 0);
        run_ms(300);
        assert(n21_arm_state(&B) == N21_ARM_NEEDS_RESET && n21_request_interlock_reset(&B, true));
        run_ms(300);
        assert(n21_arm_state(&B) == N21_ARM_SETTLING); /* the stall hid the line: relay K1 may have let go */
        run_ms(1800);
        assert(n21_arm_state(&B) == N21_ARM_ARMED && !F.gate);
        F.vbus_force_mv = 1215;               /* armed and idle: the latch is unchanged */
        run_ms(20);
        assert(B.fault == N21_FAULT_VBUS_OVERRANGE && inhibited());
    }
    /* Latch already good at boot (MCU reset without a power cycle), bus high: must not arm on it. */
    fake_reset(true);
    F.vbus_force_mv = 1500;
    assert(bind_commissioned(commissioned_cfg()));
    power_set_level(50);
    run_ms(500);
    assert(!B.armed_line && !F.gate && F.outputs_on == 0 && B.fault == N21_FAULT_NONE);
    tests++;
}

/* ms from the 5 % request until pan_seen, 0 = never within the application's 5 s window. */
static unsigned seen_after(double L, double R, float lag_error_deg, float *max_rms)
{
    fake_reset(true);
    F.model_L = L; F.model_C = 0.5e-6; F.model_R = R;
    F.lag_error_deg = lag_error_deg;
    assert(bind_commissioned(loop_cfg(TANK_CEILING_DEFAULT_A)));
    run_ms(100);
    power_set_level(5);
    *max_rms = 0;
    for (unsigned ms = 1; ms <= 5000; ms++) {
        run_ms(1);
        n21_telemetry_t t;
        n21_telemetry(&B, &t);
        assert(t.fault == N21_FAULT_NONE);
        if (t.last_half.est.tank_rms_a > *max_rms) *max_rms = t.last_half.est.tank_rms_a;
        if (t.pan_seen) return ms;
    }
    return 0;
}

static void test_pan_seen_at_start_level(void)
{
    float a;
    n21_telemetry_t t;
    static const float err[] = {-1.5f, 0, 1.5f};
    for (unsigned k = 0; k < 3; k++) {
        unsigned p = seen_after(55e-6, 1.4, err[k], &a);
        printf("pan_seen: 55 uH / 1.4 ohm, lag error %+.1f deg: %u ms, %.1f A\n", (double)err[k], p, (double)a);
        /* A late-reading CT_ZC hides a weak pan (refused, the safe side). */
        assert(err[k] > 0 || (p > 0 && p < 3000));
        p = seen_after(46e-6, 4.3, err[k], &a);
        printf("pan_seen: 46 uH / 4.3 ohm, lag error %+.1f deg: %u ms, %.1f A\n", (double)err[k], p, (double)a);
        assert(p > 0 && p < 3000);
        assert(!seen_after(77e-6, 0.13, err[k], &a));  /* empty coil */
        t = tele();
        printf("empty coil, lag error %+.1f deg: refusal %d gate %d tripped %d bad halves %u\n", (double)err[k],
               (int)t.pan_refusal, (int)F.gate, (int)power_service_tripped(), (unsigned)t.halves_bad);
        assert(tele().pan_refusal == N21_PAN_NO_PAN_STOP && !F.gate);
        assert(!seen_after(40e-6, 0.28, err[k], &a));  /* aluminium, L assumed */
    }
    /* COMMISSIONING.md step 4 accepts 2 deg of phase error: the empty coil must still be stopped, once,
     * with no restarts, at the detection request and at full request. (-3 deg never stops, at any
     * request; at 1 and 2 % the stop is already lost at -1.5 deg, with 18 to 36 W requested.) */
    static const float bench[] = {-2, 2};
    static const uint8_t level[] = {5, 100};
    for (unsigned e = 0; e < 2; e++)
        for (unsigned l = 0; l < 2; l++) {
            fake_reset(true);
            model_no_pan();
            F.lag_error_deg = bench[e];
            assert(bind_commissioned(loop_cfg(TANK_CEILING_DEFAULT_A)));
            run_ms(100);
            power_set_level(level[l]);
            unsigned gone = 0;
            for (unsigned ms = 1; ms <= 30000 && !gone; ms++) {
                run_ms(1);
                if (tele().pan_refusal != N21_PAN_OK && !F.gate) gone = ms;
            }
            printf("empty coil, %+.0f deg, level %u: gone %u rises %u fault %d phi %.1f\n", (double)bench[e], level[l], gone, tele().gate_rises, tele().fault, (double)tele().phi_rad * 57.3);
            assert(!tele().pan_seen);
            assert(gone && gone < NO_PAN_GONE_MS && tele().gate_rises == 1 && tele().fault == N21_FAULT_NONE);
        }
    /* Past 95 deg is not a tank: a phase fault, not a silent zero. */
    fake_reset(true);
    F.lag_deg = 100;
    assert(bind_commissioned(commissioned_cfg()));
    run_ms(100);
    power_set_level(50);
    run_ms(100);
    assert(B.fault == N21_FAULT_PHASE && inhibited());
    /* Off, seen goes at once. A lifted pan is not seen again. */
    assert(seen_after(46e-6, 4.3, 0, &a));
    power_set_level(0);
    assert(!tele().pan_seen);                 /* before the next control tick */
    run_ms(20);
    n21_telemetry(&B, &t);
    assert(!t.pan_seen && !F.gate);
    assert(seen_after(46e-6, 4.3, 0, &a));
    power_set_level(50);
    run_ms(3000);
    assert(tele().pan_seen);
    model_no_pan();
    run_ms(2100);
    assert(!tele().pan_seen && tele().pan_refusal == N21_PAN_NO_PAN_STOP && !F.gate);
    tests++;
}

/* Starts and stops at many points of the line cycle, with the RMS reading decaying after the current
 * stops, no CT_ZC edge without current, and the start transient's lag. No latch, and each run can start
 * again without a reset. */
static void test_start_stop_phases(void)
{
    for (unsigned pan = 0; pan < 3; pan++)
        for (unsigned k = 0; k < 20; k++) {
            fake_reset(true);
            if (pan == 0) model_no_pan();
            else if (pan == 1) model_cast_iron();
            else { F.model_L = 40e-6; F.model_C = 0.5e-6; F.model_R = 0.28; } /* aluminium, L assumed */
            assert(bind_commissioned(loop_cfg(TANK_CEILING_DEFAULT_A)));
            run_ms(100 + k);
            power_set_level(5);
            for (unsigned ms = 0; ms < 50 && !running(); ms++) run_ms(1);
            uint64_t rise = F.pads_rise_us;
            while (F.now < rise + 5000) {     /* no phase is used while the tank still rings */
                run_ms(1);
                assert(tele().phi_rad == 0);
            }
            if (pan == 0) {
                for (unsigned ms = 0; ms < 5000 && tele().pan_refusal == N21_PAN_OK; ms++) run_ms(1);
                assert(tele().pan_refusal == N21_PAN_NO_PAN_STOP);
            } else {
                run_ms(500 + k);
                assert(F.gate && running());
            }
            power_set_level(0);
            run_ms(200);
            assert(tele().fault == N21_FAULT_NONE && !power_service_tripped() && !F.gate);
            model_cast_iron();                /* a good pan now starts */
            power_set_level(5);
            run_ms(1000);
            assert(F.gate && tele().pan_seen && F.resets == 0);
        }
    /* Losing CT_ZC while running still latches. */
    F.ct_zc_fail = true;
    run_ms(20);
    assert(B.fault == N21_FAULT_CT_ZC_STALE && inhibited());
    tests++;
}

/* Normal STOP is power_set_level(0) then pwm_set_duty_cycle(0) (state_cooldown_entry). */
static void app_stop(void) { power_set_level(0); pwm_set_duty_cycle(0); }

static void test_normal_stop(void)
{
    fake_reset(true);
    model_cast_iron();
    assert(bind_commissioned(loop_cfg(TANK_CEILING_DEFAULT_A)));
    run_ms(100);
    for (unsigned k = 0; k < 3; k++) {        /* stop and start again, no reset needed */
        power_set_level(50);
        run_ms(1000);
        assert(F.gate && running());
        app_stop();
        assert(!F.gate);                      /* RUN_EN is low before the call returns */
        run_ms(500);
        assert(!F.gate && !power_service_tripped() && F.resets == 0);
    }
    /* RUN_EN cannot remove PERMIT (U37 stuck): the pads go low at the next control tick. */
    power_set_level(50);
    run_ms(1000);
    F.permit_stuck_high = true;
    app_stop();
    unsigned ms = 0;
    while (F.pads_live && ms < 100) { run_ms(1); ms++; }
    assert(ms <= 10 && inhibited() && B.fault == N21_FAULT_HW && power_service_tripped());
    /* Why STOP does not use pwm_disable_all(): with the pads low the idle capture check fails, so
     * every normal stop would end in a trip that needs a power cycle. */
    fake_reset(true);
    model_cast_iron();
    assert(bind_commissioned(loop_cfg(TANK_CEILING_DEFAULT_A)));
    run_ms(100);
    power_set_level(50);
    run_ms(1000);
    pwm_disable_all();
    run_ms(50);
    assert(inhibited() && power_service_tripped());
    tests++;
}

/* A latch trip inside the start wait: PERMIT_RB does not come up, the start fails (a fault, not a
 * refusal). */
static void test_latch_trip_during_start(void)
{
    fake_reset(true);
    assert(bind_commissioned(commissioned_cfg()));
    run_ms(100);
    F.permit = false;                        /* tripped between the idle sample and the start */
    power_set_level(50);
    run_ms(100);
    assert(inhibited() && !test_pwm_generation() && !tele().bias_refused);
    tests++;
}

/* A powered BENCH session checks bias both before and after the gate rises. */
static void test_bench_start_order(void)
{
    fake_reset(true);
    n21_config_t c = commissioned_cfg();
    c.mode = N21_MODE_BENCH;
    c.freq.f_max_hz = 50000;
    n21_hw_ops_t o = ops();
    assert(n21_binding_init(&B, &c, &o, NULL) == N21_INIT_BENCH);
    for (int k = 0; k < 4; k++) { F.now += 625; n21_acquire_step(&B); }
    uint64_t t0 = F.now;
    assert(n21_bench_start(&B, 50, true) && F.pads_live && F.gate);
    /* Before and after arming, then before and after pad release. */
    assert(F.now - t0 >= BIAS_GOOD_PERMIT_RISE_MS * 1000u && F.bias_reads == 4);
    n21_bench_stop(&B);
    assert(inhibited());
    /* PERMIT_RB high with the gate off: refused, latched. */
    fake_reset(true);
    o = ops();
    assert(n21_binding_init(&B, &c, &o, NULL) == N21_INIT_BENCH);
    for (int k = 0; k < 4; k++) { F.now += 625; n21_acquire_step(&B); }
    F.permit_stuck_high = true;
    assert(!n21_bench_start(&B, 50, true) && B.fault == N21_FAULT_HW && inhibited());
    tests++;
}

static void test_hardware_capture_clock(void)
{
    /* Entire 16-bit timer domain, independently scaled in SI units. */
    for (uint32_t ticks = 1; ticks <= UINT16_MAX; ticks++) {
        for (uint32_t periods = 2; periods <= 3; periods++) {
            uint64_t expected = (1000000ull * ticks * periods + 79999999ull) / 80000000ull;
            assert(n21_capture_window_us(ticks, periods) == expected + 2u);
        }
    }
    assert(n21_capture_window_us(1600, 3) == 62 && n21_capture_window_us(2286, 2) == 60);
    assert(n21_capture_phase(200, 1000, 16, 1600, 80000000) == 816);
    assert(n21_capture_phase(1800, 1000, 16, 1600, 80000000) == 816);
    assert(n21_capture_phase(UINT32_MAX - 399, 400, 16, 1600, 80000000) == 816);
    assert(n21_capture_phase(400, UINT32_MAX - 399, 16, 1600, 80000000) == 816);
    fake_reset(true);
    F.ct_us = 42; F.capture_us = 62; /* synchronous 50 kHz capture windows */
    assert(bind_commissioned(commissioned_cfg()));
    run_ms(100);
    power_set_level(50);
    run_ms(200);
    assert(test_pwm_generation() && F.pads_live && F.gate && !B.fault);
    F.capture_us = 2001;
    run_ms(30);
    assert(inhibited() && !test_pwm_generation());
    tests++;
}

static void test_bench_proof(void)
{
    n21_config_t c = commissioned_cfg();
    c.mode = N21_MODE_BENCH;
    for (int i = 0; i < 5; i++) {
        fake_reset(true);
        n21_hw_ops_t o = ops();
        if (i == 0) o.bench_permit = NULL;
        if (i == 1) proof_refused = true;
        if (i == 2) F.bias_stuck_high = true;
        if (i == 3) F.permit_stuck_high = true;
        if (i == 4) F.bias_read_fail = true;
        F.permit = false;
        assert(n21_binding_init(&B, &c, &o, NULL) == N21_INIT_BENCH);
        F.now += 625; n21_acquire_step(&B);
        assert(!n21_request_interlock_reset(&B, true) && F.resets == 0);
        F.permit = true;
        assert(!n21_bench_start(&B, 50, true) && !F.gate_on_calls && inhibited());
    }
    fake_reset(true);
    n21_hw_ops_t o = ops();
    assert(n21_binding_init(&B, &c, &o, NULL) == N21_INIT_BENCH);
    F.now += 625; n21_acquire_step(&B);
    expire_after_rise = true;
    assert(!n21_bench_start(&B, 50, true) && F.gate_on_calls == 1 && !F.outputs_on && inhibited());
    fake_reset(true);
    assert(n21_binding_init(&B, &c, &o, NULL) == N21_INIT_BENCH);
    F.now += 625; n21_acquire_step(&B);
    assert(n21_bench_start(&B, 50, true));
    proof_refused = true;
    assert(!n21_bench_poll(&B) && inhibited());
    tests++;
}

static void test_bench_guard(void)
{
    n21_config_t c = commissioned_cfg();
    c.mode = N21_MODE_BENCH;
    fake_reset(true);
    n21_hw_ops_t o = ops();
    assert(n21_binding_init(&B, &c, &o, NULL) == N21_INIT_BENCH);
    assert(!n21_bench_qualify(&B, false) && !F.gate_on_calls && !F.outputs_on);
    assert(n21_bench_qualify(&B, true) && !F.gate_on_calls && inhibited());
    assert(!n21_bench_start(&B, 50, true)); /* no acquisition yet */
    F.now += 625; n21_acquire_step(&B);
    F.permit = false;
    assert(!n21_bench_start(&B, 50, true) && inhibited());
    F.permit = true;
    uint64_t start = F.now;
    assert(n21_bench_start(&B, 50, true) && F.cutoff == start + 50000);
    /* Model a suspended control task. The asynchronous callback is independent of poll. */
    F.now += 50000;
    assert(F.cutoff && F.now >= F.cutoff && n21_bench_cutoff(&B.ops));
    assert(inhibited() && !n21_bench_poll(&B) && !F.cutoff);
    for (int i = 0; i < 3; i++) {
        fake_reset(true);
        o = ops();
        assert(n21_binding_init(&B, &c, &o, NULL) == N21_INIT_BENCH);
        F.now += 625; n21_acquire_step(&B);
        F.expire_on_guard = i == 0;
        F.expire_on_outputs = i == 1;
        if (i == 2) {
            assert(n21_bench_start(&B, 50, true));
            F.permit = false;
            assert(!n21_bench_poll(&B));
        } else assert(!n21_bench_start(&B, 50, true));
        assert(inhibited() && !F.cutoff && !B.bench_active && B.fault != N21_FAULT_NONE);
    }
    for (int i = 0; i < 4; ++i) {
        fake_reset(true);
        o = ops();
        if (i == 0) o.bench_guard = NULL;
        if (i == 1) F.guard_fail = true;
        if (i == 2) F.bias_ok = false;
        if (i == 3) F.permit_stuck_low = true;
        assert(n21_binding_init(&B, &c, &o, NULL) == N21_INIT_BENCH);
        F.now += 625; n21_acquire_step(&B);
        assert(!n21_bench_start(&B, 50, true) && inhibited() && !F.outputs_on);
    }
    tests++;
}

/* ============================================================ power board s59 */
#define ADAPTER_W 55.0 /* 48 W of load, adapter taken as 88 % efficient */
static n21_config_t s59_cfg(void)
{
    n21_config_t c = commissioned_cfg();
    c.freq.f_max_hz = 60000;
    n21_config_power_s59(&c);
    c.wall_gain_trim = 1.0f;                                     /* compared with a wall meter */
    n21_config_s59_raised(&c);
    return c;
}
/* s59's coil and capacitors with the reference pan at its strongest: 88 uH, 7+7 x 100 nF. */
static void s59_pan(double ohm) { F.model_L = 60e-6; F.model_C = 0.35e-6; F.model_R = ohm; }

static void test_s59_limits(void)
{
    n21_config_t c = s59_cfg();
    assert(c.wall_sensor && c.inlet_target_a == 15.0f && c.limits.tank_limit_a == 28.0f && c.freq.zvs_lag_deg == 30.0f);
    assert(NEAR(c.tank_rms_trip_a, 29.4, 1e-3));
    power_binding_t pb;
    fake_reset(true);
    n21_hw_ops_t o = ops();
    assert(n21_binding_init(&B, &c, &o, &pb) == N21_INIT_BIND && pb.config.inlet_measured);
    o.wall_half = NULL;                                          /* sensor claimed, no input */
    assert(n21_binding_init(&B, &c, &o, &pb) == N21_INIT_ERROR);
    o = ops();
    c.inlet_target_a = 15.01f;
    assert(n21_binding_init(&B, &c, &o, &pb) == N21_INIT_ERROR);
    /* None of the three without the sensor. */
    c = s59_cfg(); c.wall_outside_a = -0.1f; assert(!bind_commissioned(c));
    c = s59_cfg(); c.wall_sensor = false; c.inlet_target_a = 13.5f; c.freq.zvs_lag_deg = 45;
    assert(n21_binding_init(&B, &c, &o, &pb) == N21_INIT_ERROR); /* 28 A */
    assert(n21_config_set_tank_ceiling(&c, 24) && n21_binding_init(&B, &c, &o, &pb) == N21_INIT_BIND);
    assert(!pb.config.inlet_measured);
    c.freq.zvs_lag_deg = 30;
    assert(n21_binding_init(&B, &c, &o, &pb) == N21_INIT_ERROR);
    c.freq.zvs_lag_deg = 45; c.inlet_target_a = 15;
    assert(n21_binding_init(&B, &c, &o, &pb) == N21_INIT_ERROR);
    tests++;
}
/* The board as it first sees mains: its sensor is on, and none of the three limits is raised. */
static void test_s59_starts_with_the_old_limits(void)
{
    n21_config_t c = commissioned_cfg();
    c.freq.f_max_hz = 60000;
    n21_config_power_s59(&c);
    assert(c.wall_sensor && c.inlet_target_a == 13.5f && c.limits.tank_limit_a == 17.5f && c.freq.zvs_lag_deg == 45.0f);
    fake_reset(true);
    s59_pan(3.6);
    assert(bind_commissioned(c));
    run_ms(200);
    power_set_level(100);
    run_ms(6000);
    n21_telemetry_t t;
    n21_telemetry(&B, &t);
    assert(F.gate && t.fault == N21_FAULT_NONE && F.wall_max < 13.6 && t.last_half.est.tank_rms_a < 17.6);
    /* Never compared with a meter: it counts as 3 % wrong, not as 2 %. */
    assert(NEAR(t.last_half.est.inlet_bound_a, (t.wall_a + 0.65) * 1.03, 0.005));
    /* Raised limits need a sensor that was compared with a meter. */
    n21_config_s59_raised(&c);
    assert(c.inlet_target_a == 15.0f && c.limits.tank_limit_a == 28.0f && c.freq.zvs_lag_deg == 30.0f);
    assert(!bind_commissioned(c));
    c.wall_gain_trim = 1.0f;
    assert(bind_commissioned(c));
    tests++;
}
/* A sensor that reads 3 % low, trimmed once, then trimmed again from the figure the board prints for that. */
static void test_s59_trim_taken_twice(void)
{
    double trim = 1.0;
    for (int pass = 0; pass < 3; pass++) {
        n21_config_t c = s59_cfg();
        c.wall_gain_trim = (float)trim;
        fake_reset(true);
        s59_pan(3.6);
        F.wall_scale = 0.97;
        assert(bind_commissioned(c));
        run_ms(200);
        power_set_level(100);
        run_ms(6000);
        n21_telemetry_t t;
        n21_telemetry(&B, &t);
        assert(F.gate && t.fault == N21_FAULT_NONE && NEAR(t.wall_a, t.wall_raw_a * trim, 0.01));
        if (pass) assert(F.wall_max + ADAPTER_W / 120 < 15.0);
        trim = wall_true_rms() / t.wall_raw_a;                   /* bringup.py: wall_true_a / wall_raw_a */
        assert(NEAR(trim, 1 / 0.97, 0.01));
    }
    tests++;
}
static void run_s59(double ohm, n21_telemetry_t *t)
{
    fake_reset(true);
    s59_pan(ohm);
    assert(bind_commissioned(s59_cfg()));
    run_ms(200);
    power_set_level(100);
    run_ms(6000);
    n21_telemetry(&B, t);
}
/* Mean true and read wall current over 3 s: once a second the loop probes one step upwards. */
static void wall_means(double *truth, double *read)
{
    *truth = *read = 0;
    for (int k = 0; k < 300; k++) {
        n21_telemetry_t t;
        run_ms(10);
        n21_telemetry(&B, &t);
        assert(t.fault == N21_FAULT_NONE && t.wall_state == WALL_OK);
        *truth += wall_true_rms() / 300;
        *read += t.wall_a / 300;
    }
}
/* The loop holds the sensor's 15 A, not the estimate's: nearly the whole outlet, never past the trip. */
static void test_s59_holds_15_a(void)
{
    n21_telemetry_t t;
    run_s59(3.6, &t);
    double truth, read;
    wall_means(&truth, &read);
    assert(F.gate && test_pwm_generation());
    /* The 15 V adapter is on the same cord but not through the sensor. H1 counts both: 1710 W, and 15.0 A held. */
    double cord = truth + ADAPTER_W / 120;
    printf("s59 held at the wall: %.2f A on the board, %.2f A on the cord\n", truth, cord);
    assert(NEAR(read, truth, 0.15) && cord > 14.25 && s59_cfg().wall_outside_a == 0.65f);
    assert(NEAR(t.last_half.est.inlet_bound_a, (t.wall_a + 0.65) * 1.02, 0.02) && F.wall_max < 15.3 - 0.65);
    assert(t.last_half.est.tank_rms_a < 28);
    tests++;
}
/* The reading averages a whole line cycle, so it trails the loop's steps: no pan may pass 15 A by more than 0.4 A meanwhile. */
static void test_s59_no_overshoot(void)
{
    for (double ohm = 1.6; ohm < 8.1; ohm += 0.2) {
        n21_telemetry_t t;
        run_s59(ohm, &t);
        if (F.wall_max > 15.4) printf("  %.1f ohm: %.2f A\n", ohm, F.wall_max);
        assert(F.gate && t.fault == N21_FAULT_NONE && F.wall_max <= 15.4);
    }
    tests++;
}
/* Full power is set by the sensor's 15 A. An estimate that reads 10 % high must not hold it lower; a lower setting still
 * follows the estimate. */
static void test_s59_full_power_ignores_estimate(void)
{
    n21_telemetry_t t;
    fake_reset(true);
    s59_pan(3.6);
    F.rms_gain = 1.08f;
    assert(bind_commissioned(s59_cfg()));
    run_ms(200);
    power_set_level(100);
    run_ms(4000);
    double truth, read;
    wall_means(&truth, &read);
    assert(F.gate && truth + ADAPTER_W / 120 > 14.25 /* H1: 1710 W from the wall, adapter included */ && F.wall_max < 15.4);
    power_set_level(50);
    run_ms(2000);
    n21_telemetry(&B, &t);
    assert(t.fault == N21_FAULT_NONE && t.last_half.est.p_in_w < 900 * 1.07f && t.last_half.est.p_in_w > 900 * 0.85f);
    tests++;
}
static void sensor_breaks(double scale, double idle, bool none)
{
    n21_telemetry_t t;
    run_s59(3.6, &t);
    assert(F.gate && t.fault == N21_FAULT_NONE);
    F.wall_scale = scale; F.wall_idle_mv = idle; F.wall_none = none;
    F.wall_max = 0;
    run_ms(200);
    n21_telemetry(&B, &t);
    assert(t.fault == N21_FAULT_WALL_SENSOR && inhibited() && !test_pwm_generation());
    assert(F.wall_max < 16.5);                                   /* never past the trip on the way */
}
static void test_s59_sensor_faults_while_running(void)
{
    sensor_breaks(0, 1540, false);                               /* broken winding */
    sensor_breaks(0, 3100, false);                               /* unplugged */
    sensor_breaks(0, 0, false);                                  /* shorted */
    sensor_breaks(1, 1540, true);                                /* no samples */
    /* One load resistor open doubles the reading: over the trip, stopped by it or by the cross-check. */
    n21_telemetry_t t;
    run_s59(3.6, &t);
    F.wall_scale = 2;
    run_ms(50);                                                  /* half the cross-check's time */
    assert(inhibited());
    tests++;
}
/* A plug-in without the sensor never starts. */
static void test_s59_unplugged_at_start(void)
{
    fake_reset(true);
    s59_pan(3.6);
    F.wall_idle_mv = 3100;
    assert(bind_commissioned(s59_cfg()));
    run_ms(500);
    power_set_level(100);
    run_ms(500);
    n21_telemetry_t t;
    n21_telemetry(&B, &t);
    assert(!t.armed_line && F.gate_on_calls == 0);               /* refused at once, latched after 3 s */
    run_ms(3000);
    n21_telemetry(&B, &t);
    assert(t.fault == N21_FAULT_WALL_SENSOR && inhibited() && F.gate_on_calls == 0);
    assert(!strcmp(n21_fault_name(N21_FAULT_WALL_SENSOR), "wall sensor"));
    tests++;
}
/* The filter capacitors' plug-in surge clips the sensor for a moment: no fault. */
/* At a cold switch-on the sensor's 20 uF take most of a second to charge: wait for it, do not latch. */
static void test_s59_sensor_settles_at_switch_on(void)
{
    static const double tau[] = {0.35, 0.44, 0.55};
    for (unsigned k = 0; k < 3; k++) {
        fake_reset(true);
        s59_pan(3.6);
        F.wall_settle_s = tau[k];
        assert(bind_commissioned(s59_cfg()));
        n21_telemetry_t t;
        run_ms(400);
        n21_telemetry(&B, &t);
        assert(t.fault == N21_FAULT_NONE && !t.armed_line);
        run_ms(1600);
        power_set_level(100);
        run_ms(500);
        n21_telemetry(&B, &t);
        assert(t.fault == N21_FAULT_NONE && t.armed_line && F.gate);
    }
    n21_config_t c = s59_cfg();
    assert(c.line_zc.min_width_us == 120);
    tests++;
}
static void test_s59_surge_at_idle(void)
{
    fake_reset(true);
    s59_pan(3.6);
    assert(bind_commissioned(s59_cfg()));
    run_ms(100);
    F.wall_scale = 200;
    run_ms(30);
    F.wall_scale = 1;
    run_ms(100);
    power_set_level(100);
    run_ms(1000);
    n21_telemetry_t t;
    n21_telemetry(&B, &t);
    assert(F.gate && t.fault == N21_FAULT_NONE);
    tests++;
}
/* A board without the sensor never looks at it. */
static void test_no_sensor_ignored(void)
{
    fake_reset(true);
    model_pan();
    F.wall_idle_mv = 3100;
    assert(bind_commissioned(loop_cfg(24)));
    run_ms(100);
    power_set_level(100);
    run_ms(1000);
    n21_telemetry_t t;
    n21_telemetry(&B, &t);
    assert(F.gate && t.fault == N21_FAULT_NONE && t.wall_state == WALL_NO_DATA && isnan(t.wall_a));
    tests++;
}
/* ---- A sag in the line (n21_signal.h "What the line may jump back to") ---- */
static double dip_depth; static uint64_t dip_from, dip_to;
static double dip(uint64_t t) { return t >= dip_from && t < dip_to ? 1 - dip_depth : 1; }
static uint64_t next_line_zero(void) { return F.now + 8333 - (F.now - 1003000) % 8333; }
static float dip_ceiling = 17.5f;
static void dip_start(bool raised, double ohm)
{
    n21_config_t c = s59_cfg();
    if (!raised) { c = commissioned_cfg(); c.freq.f_max_hz = 60000; n21_config_power_s59(&c); assert(n21_config_set_tank_ceiling(&c, dip_ceiling)); }
    dip_from = dip_to = UINT64_MAX;
    fake_reset(true);
    s59_pan(ohm);
    F.line_amp = dip; F.scan_us = F.now; F.bus_noise = 0.004;
    assert(bind_commissioned(c));
    run_ms(400);
    power_set_level(100);
    run_ms(5000);
    assert(F.gate && !power_service_tripped());
}
static void test_line_share(void)
{
    n21_line_ref_t l = {0};
    assert(n21_line_share(&l, 113) == 1 && n21_line_share(&l, 113) == 1 && n21_line_share(&l, 113) == 1); /* the first level is what it is */
    assert(n21_line_share(&l, NAN) == 1 && n21_line_share(&l, 0) == 1 && l.ref_v == 113);
    (void)n21_line_share(&l, 134); (void)n21_line_share(&l, 134);     /* two spiked halves are not a new level */
    assert(NEAR(n21_line_share(&l, 113), 1, 1e-4) && NEAR(l.ref_v, 113, 0.01));
    for (int k = 0; k < 3; k++) (void)n21_line_share(&l, 120);
    assert(NEAR(l.ref_v, 120, 1e-3) && NEAR(n21_line_share(&l, 108), 0.9, 1e-4)); /* a sag counts at once */
    for (int k = 0; k < 120 * 60; k++) (void)n21_line_share(&l, 108);
    assert(NEAR(l.ref_v, 117.1, 0.1));                                /* a minute on: still guarded */
    for (int k = 0; k < 120 * 240; k++) (void)n21_line_share(&l, 108);
    assert(n21_line_share(&l, 108) == 1);                             /* five minutes on: this is the line now */
    /* Limits only fall, and only once the share uses up the room under the trip. */
    assert(n21_line_limit(17.5f, 18.375f, 1) == 17.5f && n21_line_limit(17.5f, 18.375f, 0.99f) == 17.5f);
    assert(NEAR(n21_line_limit(17.5f, 18.375f, 0.9f) / 0.9f, 18.375 * 0.97, 1e-3));
    assert(n21_line_limit(13.5f, 15, 0.94f) == 13.5f && n21_line_limit(13.5f, 15, 0.8f) < 11.7f);
    tests++;
}
static void test_sag_does_not_trip(void)
{
    static const double OHM[] = {1.6, 2.5, 3.6, 6.0}, DEPTH[] = {0.05, 0.08, 0.12};
    static const unsigned HALVES[] = {6, 24, 120};
    unsigned trips = 0, n = 0;
    for (int raised = 0; raised < 2; raised++) for (int p = 0; p < 4; p++) for (int d = 0; d < 3; d++) for (int h = 0; h < 3; h++) {
        dip_start(raised, OHM[p]);
        dip_depth = DEPTH[d];
        dip_from = next_line_zero() + (uint64_t)(n % 4) * 2083;       /* not only at a zero */
        dip_to = dip_from + HALVES[h] * 8333u;
        run_ms(HALVES[h] * 9 + 500);
        trips += power_service_tripped();
        n++;
    }
    if (trips) printf("sags that latched: %u of %u\n", trips, n);
    assert(n == 72 && trips == 0);
    /* After a pause the level is today's, not the last cook's: the line went down meanwhile, and full power is there at once. */
    dip_start(false, 3.6);
    power_set_level(0);
    dip_depth = 0.06; dip_from = F.now;
    F.held_v = 0;                                                     /* the bus bleeds down to the new crest */
    run_ms(400);
    B.line_ref.ref_v -= 120 * 180 * LINE_REF_FALL_V;                  /* three minutes later */
    run_ms(100);
    power_set_level(100);
    run_ms(4000);
    n21_telemetry_t t;
    n21_telemetry(&B, &t);
    assert(F.gate && t.last_half.est.tank_rms_a > 17.0);
    /* A low commissioned ceiling and a deep sag: the limit stays one the loop accepts, and the pan keeps its power. */
    dip_ceiling = 10.5f;
    dip_start(false, 3.6);
    dip_ceiling = 17.5f;
    dip_depth = 0.14; dip_from = next_line_zero(); dip_to = dip_from + 3000000;
    run_ms(2500);
    n21_telemetry(&B, &t);
    assert(F.gate && !power_service_tripped() && t.freq_reason != TF_UP_INVALID && t.last_half.est.tank_rms_a > 8.5);
    tests++;
}
/* ============================================================ power with the bridge switched off */
/* Cook at full, command zero, then w watts keep flowing with a coil reading of zero. Time to the stop in ms, or -1 in 2 s. */
static int stuck_ms(double w, bool wall, bool bus)
{
    n21_telemetry_t t;
    fake_reset(true);
    s59_pan(3.6);
    F.film = true; F.film_t = F.now;
    n21_config_t c = s59_cfg();
    if (!wall) { c.wall_sensor = false; c.inlet_target_a = 13.5f; c.freq.zvs_lag_deg = 45; assert(n21_config_set_tank_ceiling(&c, 17.5f)); }
    assert(bind_commissioned(c));
    run_ms(200);
    power_set_level(100);
    run_ms(2000);
    assert(F.gate);
    F.stuck_w = w;
    if (!bus) F.vbus_force_mv = (N21_VBUS_BIAS_V + N21_VBUS_V_PER_V * 168) * 1e3f; /* the bus reading hangs */
    power_set_level(0);
    for (int ms = 0; ms < 2000; ms += 10) {
        run_ms(10);
        n21_telemetry(&B, &t);
        if (t.fault == N21_FAULT_NONE) continue;
        assert(t.fault == N21_FAULT_STUCK_ON && inhibited() && !test_pwm_generation() && !strcmp(n21_fault_name(t.fault), "power on while off"));
        run_ms(100);
        assert(!stuck_draws());                                  /* the pads are low too: the drive itself is gone */
        run_ms(1000);
        n21_telemetry(&B, &t);
        assert(!t.still_on);                                     /* and it helped */
        return ms + 10;
    }
    return -1;
}
static void test_stuck_on_is_found(void)
{
    static const double W[] = {60, 100, 150, 300, 650, 1750};
    for (unsigned k = 0; k < 6; k++) {
        int ms = stuck_ms(W[k], true, true);
        printf("stuck at %4.0f W, coil reading zero: stopped after %d ms\n", W[k], ms);
        assert(ms > 0 && ms <= 200);
    }
    int bus = stuck_ms(300, false, true);                        /* the bus alone: no wall sensor needed */
    assert(bus > 0 && bus <= 200);
    int alone = stuck_ms(650, true, false);                      /* the wall sensor alone */
    assert(alone > 0 && alone <= 200 && stuck_ms(650, false, false) == -1);
    tests++;
}
/* Ordinary use: starts and stops, a noisy sensor, a mains dip, no wall samples. None of it is power. */
static void test_off_check_stays_quiet(void)
{
    for (int k = 0; k < 5; k++) {
        n21_telemetry_t t;
        fake_reset(true);
        s59_pan(3.6);
        F.film = true; F.film_t = F.now;
        if (k == 1) F.wall_noise_a = 0.6;  /* 15.6 mV rms, twice the most assumed */
        n21_config_t c = s59_cfg();
            assert(bind_commissioned(c));
        run_ms(1200);
        for (int n = 0; n < 12; n++) {
            power_set_level(n % 3 ? 100 : 20);
            run_ms(100 + 90 * (unsigned)n);
            power_set_level(0);
            F.dip = k == 2 ? 0.3 : 0;
            if (k == 3) F.wall_scale = 200;                      /* off its scale for a moment, at idle */
            run_ms(k == 3 ? 40 : 60 + 70 * (unsigned)n);
            F.wall_scale = 1; F.dip = 0;
            run_ms(200);
        }
        n21_telemetry(&B, &t);
        assert(t.fault == N21_FAULT_NONE && !t.still_on);
    }
    /* It cannot be switched off in the configuration: the binding does not start. Only the build option leaves it out. */
    n21_telemetry_t t;
    fake_reset(true);
    n21_config_t no = s59_cfg();
    no.off_check = false;
    assert(!bind_commissioned(no) && inhibited());
    /* The first 3 s after switch-on: the supplies fill and the wall sensor settles. Nothing is judged. */
    fake_power_up();
    F.film = false;
    F.wall_noise_a = 5;
    n21_config_t c = s59_cfg();
    assert(bind_commissioned(c));
    run_ms(2900);
    n21_telemetry(&B, &t);
    assert(t.fault == N21_FAULT_NONE && !t.armed_line && !t.still_on && t.halves_ok > 200);
    tests++;
}
#if CONFIG_TEMPER_POWER_NO_OFF_CHECK
/* The build option of the 100 C range: nothing is looked for. */
static void test_off_check_left_out(void)
{
    for (int hard = 0; hard < 2; hard++) {
        n21_telemetry_t t;
        fake_reset(true);
        s59_pan(3.6);
        F.film = true; F.film_t = F.now;
        n21_config_t c = s59_cfg();
        assert(!c.off_check && bind_commissioned(c));
        run_ms(200);
        F.stuck_w = 650; F.stuck_hard = hard;
        if (hard) pwm_disable_all();
        run_ms(1000);
        n21_telemetry(&B, &t);
        assert(!t.still_on && t.fault != N21_FAULT_STUCK_ON);
    }
    tests++;
}
#endif
/* A failed stage: no input stops it. Cook, stop for `why`, w watts flow on. Time from the stop to still_on in ms, or -1 in 3 s. */
static int still_on_ms(double w, int why, bool wall, bool bus)
{
    n21_telemetry_t t;
    fake_reset(true);
    s59_pan(3.6);
    F.film = true; F.film_t = F.now;
    n21_config_t c = s59_cfg();
    assert(bind_commissioned(c));
    run_ms(200);
    power_set_level(100);
    run_ms(2000);
    assert(F.gate);
    F.stuck_w = w; F.stuck_hard = true;
    if (!wall) F.wall_scale = 0;
    if (!bus) F.vbus_force_mv = (N21_VBUS_BIAS_V + N21_VBUS_V_PER_V * 168) * 1e3f;
    if (why == 0) power_set_level(0);                             /* an ordinary stop: the check itself trips first */
    if (why == 1) { pwm_disable_all(); }                          /* any fault of the cooker's: the pads go low at once */
    if (why == 2) F.permit_stuck_low = true;                      /* the hardware's own cut-out */
    for (int ms = 0; ms < 3000; ms += 10) {
        run_ms(10);
        n21_telemetry(&B, &t);
        if (!t.still_on) continue;
        assert(inhibited() && !test_pwm_generation());
        F.stuck_w = 0;
        run_ms(500);
        n21_telemetry(&B, &t);
        assert(t.still_on);                                      /* latched: it may come back */
        return ms + 10;
    }
    return -1;
}
/* The plug goes in with the latch tripped, as it always is. */
static void plug_in(double w)
{
    fake_power_up();
    s59_pan(3.6);
    F.stuck_w = w; F.stuck_hard = true;
    assert(bind_commissioned(s59_cfg()));
}
static int until_still_on(int most_ms)
{
    for (int ms = 0; ms < most_ms; ms += 10) {
        n21_telemetry_t t;
        n21_telemetry(&B, &t);
        if (t.still_on) { assert(inhibited()); return ms; }
        run_ms(10);
    }
    return -1;
}
/* Failed before the plug goes in, or found so after a restart: said without anybody pressing START, whatever BUS_FAULT says. */
static void test_failed_before_power_up(void)
{
    static const double W[] = {60, 150, 650, 1750};
    for (unsigned k = 0; k < 4; k++)
        for (int how = 0; how < 3; how++) {
            plug_in(W[k]);
            F.bus_fault = how == 1;
            if (how == 2) { run_ms(500); assert(n21_request_interlock_reset(&B, true)); } /* START at once */
            int ms = until_still_on(60000);
            printf("failed stage at %4.0f W at power-up (%s): still on after %d ms\n", W[k],
                   how == 1 ? "BUS_FAULT standing" : how ? "START at once" : "latch tripped", ms);
            assert(ms > 0 && ms <= 3300);
            assert(F.permit == false || how == 2);
        }
    /* The wall sensor alone (the bus reading comes over the 24 V supply), and the bus alone. */
    plug_in(650); F.vbus_force_mv = 30; assert(until_still_on(60000) > 0);
    plug_in(650); F.wall_scale = 0; assert(until_still_on(60000) > 0);
    /* The controller runs, the cooker's plug follows later. */
    for (int s = 1; s <= 10; s += 3) {
        plug_in(1750);
        F.line_present = false; F.film_v = 0;
        assert(until_still_on(s * 1000) == -1);                   /* no mains, no message */
        F.line_present = true;
        int ms = until_still_on(60000);
        assert(ms > 0 && ms <= (s < 3 ? 2300 : 400));
    }
    tests++;
}
/* The same moments with a sound stage. Nothing may be said, or the owner learns to ignore it. */
static uint32_t dice(uint32_t n) { static uint32_t r = 7; r = r * 1664525u + 1013904223u; return (r >> 8) % n; }
static void quiet(const char *what)
{
    n21_telemetry_t t;
    run_ms(1000);
    n21_telemetry(&B, &t);
    printf("sound stage, %s: fault %s, still on %d, %u halves seen\n", what, n21_fault_name(t.fault), t.still_on, (unsigned)t.halves_ok);
    assert(!t.still_on && t.fault != N21_FAULT_STUCK_ON);
}
static void plug(bool in)
{
    F.line_present = in;
    F.wall_scale = 1;
    if (!in) return;
    F.wall_scale = 40; run_ms(20); F.wall_scale = 1;              /* the surge into the supplies and the film: 12 A for 20 ms */
}
static void test_sound_stage_before_start(void)
{
    plug_in(0); run_ms(60000); quiet("nobody presses START for a minute");
    plug_in(0); F.bus_fault = true; run_ms(20000); quiet("BUS_FAULT standing");
    plug_in(0); F.vbus_force_mv = 30; F.bus_fault = true; run_ms(20000); quiet("no 24 V: no bus reading, BUS_FAULT standing");
    static const unsigned LATE[] = {500, 2900, 3100, 5000, 30000};
    for (unsigned k = 0; k < 5; k++) {
        plug_in(0); F.line_present = false; F.film_v = 0; run_ms(LATE[k]);
        plug(true); quiet("plug in late");
    }
    plug_in(0); run_ms(4000);
    for (int n = 0; n < 200; n++) {                               /* a loose plug: contact and no contact, 2 to 400 ms each */
        plug(false); run_ms(2 + dice(n % 2 ? 40 : 400));
        if (n % 5 == 0) F.film_v *= 0.2;
        plug(true); run_ms(2 + dice(n % 3 ? 60 : 400));
    }
    quiet("plug wiggled 200 times");
    static const double RAMP[] = {0.1, 1, 5, 30};                 /* seconds from 0 to 120 V and back, on a variac */
    for (unsigned k = 0; k < 4; k++) {
        plug_in(0); F.film_v = 0; run_ms(4000);
        int n = (int)(RAMP[k] * 1000 / 5);
        for (int d = 0; d < 2; d++)
            for (int i = 0; i <= n; i++) { F.vbus_peak = 1 + 169 * (float)(d ? n - i : i) / (float)n; run_ms(5); }
        quiet("mains turned up and down");
    }
    plug_in(0); F.wall_noise_a = 0.8; run_ms(60000); quiet("20.8 mV rms on the wall pin");
    tests++;
}
static void test_failed_stage_is_reported(void)
{
    static const double W[] = {60, 150, 650, 1750};
    for (unsigned k = 0; k < 4; k++)
        for (int why = 0; why < 3; why++) {
            int ms = still_on_ms(W[k], why, true, true);
            printf("failed stage at %4.0f W, stop %d: still on after %d ms\n", W[k], why, ms);
            assert(ms > 0 && ms <= 400);
        }
    assert(still_on_ms(650, 1, false, true) > 0 && still_on_ms(650, 1, true, false) > 0);
    for (int why = 0; why < 3; why++) assert(still_on_ms(0, why, true, true) == -1); /* a stop that worked */
    tests++;
}
/* Noise on the wall pin alone, nothing flowing, a minute at idle: how much is too much. */
static bool noise_trips(double mv)
{
    n21_telemetry_t t;
    fake_reset(true);
    s59_pan(3.6);
    F.film = true; F.film_t = F.now;
    F.wall_noise_a = mv / 26.0;
    n21_config_t c = s59_cfg();
    assert(bind_commissioned(c));
    run_ms(60000);
    n21_telemetry(&B, &t);
    printf("noise %.1f mV rms on the wall pin, 60 s at idle: %s\n", mv, n21_fault_name(t.fault));
    return t.fault != N21_FAULT_NONE;
}
static void test_wall_noise_margin(void)
{
    assert(!noise_trips(8) && !noise_trips(20.8) && noise_trips(26));
    tests++;
}
#if CONFIG_TEMPER_BENCH_SPRUNG_MAX_C > 0
/* Over 100 C the firmware does not start without the check, nor without the wall sensor. */
static void test_no_start_without_the_check(void)
{
    for (int k = 0; k < 3; k++) {
        fake_reset(true);
        s59_pan(3.6);
        n21_config_t c = s59_cfg();
        if (k == 1) c.off_check = false;                          /* on by default */
        if (k == 2) { c.wall_sensor = false; c.inlet_target_a = 13.5f; c.freq.zvs_lag_deg = 45; assert(n21_config_set_tank_ceiling(&c, 17.5f)); }
        assert(bind_commissioned(c) == (k == 0));
    }
    tests++;
}
#endif
/* Why it stopped, for the panel: a missing half cycle, or one under 100 V with the timing still there. */
static void test_line_loss_is_named(void)
{
    static const double DEPTH[] = {1.0, 0.25};
    n21_telemetry_t t;
    for (int d = 0; d < 2; d++) for (int k = 0; k < 4; k++) {
        dip_start(false, 3.6);
        n21_telemetry(&B, &t);
        assert(t.line_loss == N21_LINE_OK);
        dip_depth = DEPTH[d]; dip_from = next_line_zero() + (uint64_t)k * 2083; dip_to = dip_from + 6 * 8333;
        run_ms(200);
        n21_telemetry(&B, &t);
        assert(power_service_tripped() && inhibited() && t.fault == N21_FAULT_NONE);
        assert(t.line_loss == (d ? N21_LINE_LOW : N21_LINE_LOST));
    }
    dip_start(false, 3.6);                                            /* another cause is not the line's */
    F.permit = false; F.trip_input = true;
    run_ms(100);
    n21_telemetry(&B, &t);
    assert(power_service_tripped() && t.line_loss == N21_LINE_OK);
    tests++;
}
#if CONFIG_TEMPER_LINE_PAUSE
/* ============================================================ a pause for a lost line (owner's option) */
static uint64_t lose(double depth, unsigned halves, unsigned quarter)
{
    dip_depth = depth; dip_from = next_line_zero() + (uint64_t)quarter * 2083; dip_to = dip_from + (uint64_t)halves * 8333;
    return dip_to;
}
/* Runs until the gate is up again or ms are over. */
static bool gate_back(unsigned ms) { for (unsigned i = 0; i < ms && !F.gate; i += 10) run_ms(10); return F.gate; }

static void test_pause_rides_through(void)
{
    static const struct { double depth; unsigned halves; } LOSS[] = {{1, 1}, {1, 2}, {1, 5}, {0.25, 1}, {0.25, 6}, {0.3, 60}, {1, 120}};
    unsigned paused = 0;
    for (int raised = 0; raised < 2; raised++) for (unsigned d = 0; d < sizeof LOSS / sizeof LOSS[0]; d++) for (unsigned q = 0; q < 4; q++) {
        dip_start(raised, 3.6);
        n21_telemetry_t t;
        n21_telemetry(&B, &t);
        float before = t.last_half.est.tank_rms_a;
        uint32_t rises = t.gate_rises;
        uint64_t back = lose(LOSS[d].depth, LOSS[d].halves, q);
        while (F.now < dip_from) run_ms(1);
        uint64_t off = 0;
        while (F.now < back || F.now < dip_from + 45000) { run_ms(1); if (!F.gate && !off) off = F.now; }
        assert(!power_service_tripped());
        if (!off) { assert(LOSS[d].depth < 1); continue; }              /* a single low half can be too short to see */
        paused++;
        assert(off <= dip_from + 45000 && !F.pads_live && n21_line_paused(&B));                /* off as fast as the lock-out was */
        while (F.now < back + 1750000) { run_ms(1); assert(!F.gate && !F.pads_live); }
        assert(gate_back(400) && !power_service_tripped() && !n21_line_paused(&B));
        assert(NEAR(80e6 / F.programmed.period, 60000, 700));           /* from the top frequency, the least current */
        run_ms(500);
        n21_telemetry(&B, &t);
        assert(t.last_half.est.p_inv_w > 60);                           /* before current_sense_check.h could call it dead */
        run_ms(5000);
        n21_telemetry(&B, &t);
        assert(t.gate_rises == rises + 1 && t.fault == N21_FAULT_NONE && t.last_half.est.tank_rms_a > 0.95f * before);
        assert(t.line_loss == N21_LINE_OK);                             /* a later stop is not the mains' */
    }
    assert(paused >= 48);
    tests++;
}

static void test_pause_gives_up(void)
{
    /* The fourth loss in ten minutes locks, as every loss does without the option; ten minutes later there are new tries. */
    dip_start(false, 3.6);
    for (int i = 0; i < 4; i++) {
        (void)lose(1, 3, (unsigned)i);
        run_ms(4000);
        assert(power_service_tripped() == (i == 3) && F.gate == (i < 3));
    }
    run_ms(20000);
    assert(power_service_tripped() && inhibited());
    dip_start(false, 3.6);
    for (int i = 0; i < 5; i++) { (void)lose(1, 3, 0); run_ms(210000); assert(!power_service_tripped() && F.gate); }
    /* The line stays away, comes back too late, or stays too low. */
    static const struct { double depth; unsigned halves; } BAD[] = {{1, 100000}, {1, 400}, {0.16, 100000}};
    for (int i = 0; i < 3; i++) {
        dip_start(false, 3.6);
        if (i == 2) { (void)lose(1, 3, 0); run_ms(60); dip_depth = 0.16; dip_from = 0; dip_to = UINT64_MAX; F.held_v = 0; }
        else (void)lose(BAD[i].depth, BAD[i].halves, 0);
        run_ms(3200);
        assert(power_service_tripped() && inhibited());
        run_ms(5000);
        assert(inhibited());
    }
    /* STOP in the pause stays a stop. */
    dip_start(false, 3.6);
    (void)lose(1, 3, 0);
    run_ms(200);
    power_set_level(0);
    run_ms(4000);
    assert(!power_service_tripped() && !F.gate);
    power_set_level(100);
    run_ms(4000);
    assert(F.gate);
    tests++;
}

/* A fault of the power stage, a sensor or the controller, before, in and at the end of a pause, for one tick or for good: never a restart. */
enum { PF_BUS, PF_BUS_NO_LATCH, PF_LATCH, PF_RAIL, PF_SUP, PF_PERMIT, PF_STATUS, PF_ADC, PF_EXT, PF_CT, PF_OVERV, PF_STUCK, PF_N };
static void pause_fault(int f, bool on)
{
    switch (f) {
    case PF_BUS: F.bus_fault = on; if (on) F.permit = false; break;     /* the hardware latch drops with it */
    case PF_BUS_NO_LATCH: F.bus_fault = on; break;
    case PF_LATCH: if (on) F.permit = false; break;                     /* a trip that came and went: only the latch tells */
    case PF_RAIL: F.rail_ok = !on; break;
    case PF_SUP: F.sup_run_ok = !on; break;
    case PF_PERMIT: F.permit_stuck_high = on; break;
    case PF_STATUS: F.status_fail = on; break;
    case PF_ADC: F.adc_fail = on; break;
    case PF_EXT: F.ext_fail = on; break;
    case PF_CT: F.ct_mon_extra_a = on ? 80 : 0; break;
    case PF_OVERV: F.vbus_force_mv = on ? 3000 : 0; break;
    case PF_STUCK: F.stuck_a = on ? 5 : 0; break;
    }
}
static void test_pause_never_hides_a_fault(void)
{
    /* When: with the loss, inside it, as the line comes back, half way through the good halves, just before the restart. */
    static const int AT_MS[] = {0, 15, 30, 60, 900, 1810};
    unsigned runs = 0, restarts = 0, named = 0;
    for (int f = 0; f < PF_N; f++) for (unsigned a = 0; a < sizeof AT_MS / sizeof AT_MS[0]; a++) for (int stays = 0; stays < 2; stays++) for (unsigned q = 0; q < 4; q++) {
        if (f == PF_STUCK && !stays && AT_MS[a] < 60) continue;         /* gone before the coil's own current has died down */
        dip_start(q & 1, 3.6);
        (void)lose(1, 4, q);
        while (F.now < dip_from + (uint64_t)AT_MS[a] * 1000) run_ms(1);
        n21_telemetry_t t;
        n21_telemetry(&B, &t);
        uint32_t rises = t.gate_rises;
        pause_fault(f, true);
        while (f == PF_PERMIT && F.gate) run_ms(1);                      /* PERMIT up with the gate up is how it should be */
        run_ms(20);                                                     /* two control ticks see it */
        if (!stays) pause_fault(f, false);
        run_ms(20000);
        n21_telemetry(&B, &t);
        runs++;
        named += AT_MS[a] >= 60 && t.fault == N21_FAULT_NONE && t.line_loss != N21_LINE_OK;
        if (t.gate_rises != rises || F.gate || !power_service_tripped()) { restarts++; printf("fault %d at %d ms, stays %d, quarter %u: restart\n", f, AT_MS[a], stays, q); }
    }
    printf("faults in a pause: %u runs, %u restarts, %u blamed on the mains\n", runs, restarts, named);
    assert(runs == PF_N * 2 * 24 - 12 && restarts == 0 && named == 0);
    tests++;
}
int main(void)
{
    test_pause_rides_through();
    test_pause_gives_up();
    test_pause_never_hides_a_fault();
    assert(c39_gate_rise_with_pads_live == 0 && c39_pads_released_early == 0 && pads_low_under_gate == 0);
    printf("n21 line pause: %u tests passed\n", tests);
    return 0;
}
#else
int main(void)
{
#if CONFIG_TEMPER_POWER_NO_OFF_CHECK
    test_off_check_left_out();
#else
#if CONFIG_TEMPER_BENCH_SPRUNG_MAX_C > 0 /* the other tests use boards this range does not start on */
    test_no_start_without_the_check();
    if (tests == 1) { printf("n21 binding: over 100 C no start without the check\n"); return 0; }
#endif
    test_stuck_on_is_found();
    test_off_check_stays_quiet();
    test_failed_before_power_up();
    test_sound_stage_before_start();
    test_failed_stage_is_reported();
    test_wall_noise_margin();
#endif
    test_line_loss_is_named();
    test_line_share();
    test_sag_does_not_trip();
    test_s59_limits();
    test_s59_starts_with_the_old_limits();
    test_s59_trim_taken_twice();
    test_s59_holds_15_a();
    test_s59_no_overshoot();
    test_s59_full_power_ignores_estimate();
    test_s59_sensor_faults_while_running();
    test_s59_unplugged_at_start();
    test_s59_sensor_settles_at_switch_on();
    test_s59_surge_at_idle();
    test_no_sensor_ignored();
    test_hardware_capture_clock();
    test_bench_guard();
    test_bench_proof();
    test_scaling();
    test_mcp3208();
    test_u15_others();
    test_cos_phi();
    test_half_cycle();
    test_feedback();
    test_default_is_inhibited();
    test_runs_and_reports();
    test_first_fault_wins();
    test_any_fault_inhibits();
    test_pre_arm_and_permit();
    test_reset_rate_limit();
    test_arm_from_power_up();
    test_line_turned_up();
    test_plug_in_surge();
    test_pan_seen_at_start_level();
    test_normal_stop();
    test_start_stop_phases();
    test_thermal_frame_ranges();
    test_ct_unread_frames();
    test_ct_stale_frames();
    test_vbus_single_sample();
    test_vbus_qualification();
    test_bench_session();
    test_hw_failures();
    test_tank_ceiling_config();
    test_rms_trip_is_half_cycle();
    test_freq_loop_live();
    test_thermal_tank_limit_live();
    test_no_pan_clamp_live();
    test_no_pan_stop_live();
    test_freq_update_failure();
    test_power_level_live();
    test_aux_allowance_live();
    test_rms_plausibility();
    test_start_check_default_matches_config();
    test_start_order_c39();
    test_start_refused_bias_low();
    test_start_check_timing_and_read_failure();
    test_start_not_fitted();
    test_permit_rb_follows_gate();
    test_latch_trip_during_start();
    test_bench_start_order();
    /* Over every test above: RUN_EN never rose with the pads live, and the pads were never
     * released with RUN_EN up before the start check. */
    assert(c39_gate_rise_with_pads_live == 0 && c39_pads_released_early == 0 && pads_low_under_gate == 0);
    printf("n21 binding: %u tests passed\n", tests);
    return 0;
}
#endif
