#ifndef TEMPER_TANK_FREQ_H
#define TEMPER_TANK_FREQ_H
/*
 * Native-21 tank ceiling, the trips derived from it, and the per-pan frequency loop
 * (power-stage DECISIONS.md item 10; stage-15 PLAN section 4). Pure functions, no HAL: the binding
 * (n21_binding.c) calls tank_freq_step() once per closed half line cycle while the bridge runs.
 *
 * Ceiling. The commissioned tank RMS ceiling is a configuration value: 17.5 A ships (power-stage
 * OPEN-ITEMS S17: with B3 copper loss taken at the copper's solved temperature, board s45 in still
 * air at the worst bay air, 61 C, keeps +1.0 K on its binding row, R10's 2512 terminal derating, at
 * 17.5 A and fails by 0.7 K at the earlier 18.0 A release, DECISIONS 55 / 56). The s57 H bank imposes
 * a hard 24 A configuration maximum; s59's two groups of seven capacitors allow 28 A, and only with its
 * wall-current sensor fitted (n21_binding.c config_ok). No higher setting is permitted by airflow or an older
 * board's sizing study. See COMMISSIONING-S57.md for the independent qualification hold.
 * Everything else derives from it:
 *   peak trip   = min(2.17 x ceiling + 3, 62) A   (2.17 = round 6's largest peak / line RMS; 3 A pickup)
 *   RMS trip    = 1.05 x ceiling on the half-cycle RMS from input_limits_half_cycle()
 *   crest guard = 1.5 x ceiling on each AD8436 sample (crest sample ~ 1.41 x line RMS)
 * The historical 62 A peak cap cannot bind within this board's configuration range.
 *
 * Loop (round 6 "firmware frequency rule"). Approach from f_max (60 kHz) downwards and stop at the
 * lowest f that keeps all of:
 *   f >= max(f_min (35 kHz), 1.05 x f_res)  -- see "ZVS" below
 *   half-cycle tank RMS <= effective ceiling (no-pan clamp below)
 *   inlet bound <= inlet hold (adapter inlet_target_a: 11.1 A power-stage share at e_est 10 %)
 *   tank peak estimate <= peak trip - 3 A
 * Above resonance P and I fall monotonically with f, so the lowest such f is the maximum-power
 * point. Each half: step down by step_down_hz if every limit holds with `hyst` to spare; hold inside
 * a hysteresis band or at the floor; step up if a limit is exceeded, f is below the floor, or any
 * input is missing (invalid half, no CT_ZC lag). A limit exceeded by more than `hyst` retreats
 * step_up_hz, a marginal excess step_down_hz; either way the frequency that exceeded it is not
 * re-approached for block_halves (one 250 Hz step can move a low-R pan's current by more than the
 * band; without the block the loop limit-cycles). Steps are taken from the frequency that was live
 * at the end of the half, so a lagging actuator cannot wind the target up.
 *
 * ZVS. Two conditions, both required to step down:
 *  (a) measured lag >= zvs_lag_deg (45 deg). For a series RLC, tan(phi) = Q (f/f0 - f0/f), so
 *      phi >= 45 deg proves f >= 1.05 f_res for any loaded Q <= 10 (10 x (1.05 - 1/1.05) = 0.976).
 *      Loads with Q > 10 are the empty or weakly coupled coil, whose f_res (25.0-26.3 kHz for the
 *      coil of record, 77 uH installed on the 0.475-0.525 uF bank; coil study temper-coil-r1) is
 *      below f_min / 1.05. Round 6: every grid operating point has phi >= 50 deg. The lag
 *      is measured to one capture tick (0.27 deg at 60 kHz), so (a) is well conditioned everywhere.
 *  (b) f >= 1.05 x f_res once f_res is estimated. Series-RLC first harmonic:
 *      tan(phi) = (L/R)(w - w0^2/w). Two lags at frequencies at least fit_sep_hz apart give w0^2 and
 *      L/R in closed form; C cancels, so no bank tolerance enters. Only lags <= fit_lag_max_deg (80)
 *      are used: near 90 deg one capture tick moves tan(phi) as much as a 2 kHz step does. Between
 *      fits, w0 follows each half's lag with the last L/R; a lag the last L/R cannot explain
 *      (tan(phi) >= w L/R) discards the fit.
 * Power board s59 runs (a) at 30 deg (hardware/cooker-set/tank/values_1800.py): its reference pan reaches 1710 W only below
 * 45 deg. 30 deg alone proves 1.05 f_res up to Q 5.9; above that (b) does. n21_binding.c refuses it on other boards.
 * n21_cos_phi()'s min_lag latch (5 deg) stays the hard ZVS backstop underneath.
 *
 * No-pan clamp (enclosure ferrite study: 28 A with no pan drives the N87 bars to ~205 / 264 mT and
 * 5.4-7.7 W core loss). Until a pan is established the effective ceiling is
 * min(ceiling, TANK_CEILING_DEFAULT_A). A pan is established after pan_confirm_halves consecutive
 * halves that each show: a valid f_res estimate, a lag <= fit_lag_max_deg, loaded Q = w0 L/R <=
 * pan_q_max, half-cycle RMS >= pan_min_rms_a, and delivered power per amp squared
 * p_inv / I_rms^2 >= pan_r_min_ohm. Any half without that evidence, or any invalid half, drops it at
 * once (fail safe to the lower limit). Both criteria are bench-tunable ESTIMATES (empty coil of
 * record: 77 uH / 0.13 ohm, Q ~ 250, lag ~ 89 deg at 35 kHz; a pan that needs 28 A for the 1239 W
 * hold: R ~ 1.4 ohm, Q ~ 4-8; the coil study's ferrous pans: 33-63 uH / 2.1-6.2 ohm, Q 2-4).
 * Power request. The user's setting (adapter requested_w, input-side watts) is the fifth limit,
 * the softest: the loop targets input power = min(request, the limit-bound maximum). It stops
 * stepping down once input power reaches (1 - power_band) x request and steps up when it exceeds
 * (1 + power_band) x request (marginal retreat + block, as for any limit). Power goes as I^2, so
 * one 250 Hz step moves it by up to ~5.7 % on a low-R pan near the floor (2.8 % in current); the
 * dead band (2 x 6 % = 12 %) is wider than one step, so the loop cannot jump across it and chatter.
 * A request raised by more than the band clears the re-approach block. Every other limit wins over
 * the request. A request below what the pan draws at f_max cannot be met continuously: the loop
 * holds f_max (TF_POWER_AT_FMAX) and delivers that minimum (pulse-skipping / burst is not
 * implemented). A request of 0 stops the bridge in the adapter (gate off, loop reset).
 * Regulation overrun: more than overrun_halves consecutive halves above 1.05 x the effective
 * ceiling returns TF_FAULT_OVERRUN, which the binding latches as N21_FAULT_TANK_RMS.
 *
 * No-pan stop (coil study temper-coil-r1 F4; config.yaml TANK_NO_PAN_*). The clamp alone leaves an
 * empty coil running: the loop walks to the 35 kHz floor and holds 11.7-16.1 A, 19-28 W, for as
 * long as power is requested. A half is no-pan evidence when its lag was measured, the lag is at
 * least no_pan_lag_deg (84), the half RMS is at least no_pan_min_rms_a (2.5 A) and the series R
 * from the lag, r_lag_ohm = |Z| cos(lag) with |Z| = 0.9 x line RMS / half RMS, is below
 * no_pan_r_max_ohm (0.5 ohm). (p_inv / I^2 is not used: p_inv takes cos(phi) = 1 for samples under
 * the 2 A CT_ZC floor, which reads the empty coil at ~0.6 ohm near 60 kHz.) After no_pan_halves
 * (240 = 2 s) consecutive evidence halves the loop returns TF_STOP_NO_PAN and keeps returning it
 * until tank_freq_reset(): the binding stops the bridge and holds the request refused until it is
 * withdrawn (UL 858 47.8: off within 30 s of vessel removal, manual reset; OPEN-ITEMS B10). A half
 * with a measured lag that is not evidence clears the count; an invalid half or one without a lag
 * holds it (no information either way). It covers a pan lifted mid-cook the same way: the loop is
 * then at the pan's frequency, where the empty coil reads lag ~89 deg and p_inv / I^2 ~0.13 ohm.
 * The evidence is exclusive with the pan evidence (lag >= 84 > fit_lag_max_deg, R < 0.5 <=
 * pan_r_min_ohm). Sources of the thresholds (config.yaml): empty coil 0.13 ohm, lag >= 89.0 deg at
 * 35 kHz; aluminium 0.24-0.28 ohm, lag >= 85.5 deg; heatable pans >= 0.9 ohm (priors offset / small
 * pan; the model's ferrous pans >= 2.1 ohm, lag <= 76 deg at 60 kHz). At 35 kHz the empty coil's
 * p_inv / I^2 stays under 0.5 ohm for lag errors up to 2.8 deg (|Z| 7.84 ohm).
 *
 * Pan seen (application start check; telemetry pan_seen). pan_present above needs an f_res fit: two lags
 * <= 80 deg at least 2 kHz apart. A low request settles before that (5 %: the 55 uH pan holds near 84 deg,
 * cast iron holds at f_max), so it never comes true there. pan_seen uses the series R from one lag instead:
 * r_lag_ohm >= pan_r_min_ohm at >= no_pan_min_rms_a, for pan_seen_halves halves in which the loop had
 * settled. While the loop still steps down a half does not count: at 60 kHz the empty coil's |Z| is
 * ~24 ohm and a 1.6 deg lag error would read 0.8 ohm; settled at its 35 kHz floor it takes ~5 deg.
 * Use it at the 5 % detection request only: at 1 to 2 % the loop settles higher and a -2 deg error is enough.
 * It clears after pan_seen_halves measured halves below pan_r_min_ohm and on tank_freq_reset(). It never
 * raises a limit: the ceiling and the no-pan stop use only the evidence above.
 */
#include <stdbool.h>
#include <stdint.h>

#define TANK_CEILING_DEFAULT_A 17.5f /* shipping commissioned ceiling (OPEN-ITEMS S17, hot copper); also the no-pan clamp */
#define TANK_CEILING_MAX_A     28.0f /* power board s59, not a release rating */
#define TANK_CEILING_S57_MAX_A 24.0f /* s57 H bank: the most without s59's wall-current sensor */
#define TANK_CEILING_MAX_DA    ((int)(TANK_CEILING_MAX_A * 10.0f))
#define TANK_CEILING_MIN_A     10.0f
#define TANK_PEAK_PER_RMS      2.17f /* round 6 board-side-protection.csv, 22 A row */
#define TANK_PEAK_PICKUP_A     3.0f
#define TANK_PEAK_TRIP_CAP_A   62.0f
/* config cap: just above TANK_PEAK_TRIP_CAP_A, the highest trip tank_peak_trip_for() returns, so it never
 * binds on a derived trip (power-stage OPEN-ITEMS S29, 11-candidates/c54-ct-band). It stays under the CT
 * comparators' low corner with room for the firmware's own CT_MON error (ESP32-S3 ATTEN3 +/-50 mV = 3.3 A):
 * 2.05 A under 64.55 A (R44 / R45 10 k, boards to stage 53), 4.86 A under 67.36 A (R44 / R45 11 k). The
 * hardware trip stays the backstop. CT_MON range is 80 A (62 A -> 2.58 V < 2.85 V). Was 64.5 A (0.05 A). */
#define TANK_PEAK_TRIP_MAX_A   62.5f
#define TANK_RMS_TRIP_RATIO    1.05f
#define TANK_CREST_GUARD_RATIO 1.5f
/* Peak estimate from the AD8436 per-sample envelope: sqrt(2) x crest RMS sample x 1.05, until
 * bench calibration (PLAN section 4). */
#define TANK_PEAK_PER_CREST_RMS (1.41421356f * 1.05f)

/* Stuck-low plausibility of the AD8436 tank-RMS channel (n21_binding.c, evidence
 * build-evidence/rms-estimator). The CT_MON sample peak cannot exceed the half-cycle RMS by more
 * than the firmware's own crest bound TANK_PEAK_PER_RMS (2.17: round 6, 13 configs at 22 A, the
 * same ratio that sets the peak trip and the peak estimate) times a margin of 1.20, so the latch
 * threshold is 2.17 x 1.20 = 2.60. The margin is wide on purpose: at the ADC phase-lock frequencies
 * (40 kHz and k x 8.889 kHz, e.g. 53.33 kHz) the CT_MON samples land on the same tank phases every
 * half, and if those phases are near the crest max|CT_MON| equals the true crest in all
 * TANK_RMS_PLAUS_HALVES halves in a row. The study's synthetic crest is 2.30 at 50-55 kHz, which a
 * 5 % margin (2.28) would nuisance-latch. The check only has to catch gross failures (stuck at 0, a
 * half-scale reading: ratio 4 or more); 2.60 does, with a wide margin. A reading below
 * max|CT_MON| / (1.20 x 2.17) is impossible for a working channel.
 * It is only judged while the bridge runs and the tank current is clearly above the CT_MON noise
 * and offset floor (TANK_RMS_PLAUS_MIN_CT_A: > 3 x cos_phi_min_current_a), and only fires after
 * TANK_RMS_PLAUS_HALVES consecutive implausible halves: burst edges (a half that starts or ends
 * the bridge, the converter still settling) are single halves between plausible or idle ones. */
#define TANK_RMS_PLAUS_MARGIN    1.20f
#define TANK_RMS_PLAUS_MIN_CT_A  6.0f
#define TANK_RMS_PLAUS_HALVES    6u /* 50 ms; the 100 ms overrun latch is 12 halves */
bool tank_rms_implausible(float half_rms_a, float ct_abs_max_a);

float tank_peak_trip_for(float ceiling_a);
float tank_rms_trip_for(float ceiling_a);
float tank_crest_guard_for(float ceiling_a);
bool tank_ceiling_ok(float ceiling_a); /* finite, TANK_CEILING_MIN_A..TANK_CEILING_MAX_A */

typedef struct {
    uint32_t f_min_hz, f_max_hz;  /* 35000 / 60000; bridge_plan_cycle's window */
    uint32_t step_down_hz;        /* approach step per closed half, 50..1000 */
    uint32_t step_fine_hz;        /* 0: none. Approach step within 7 % of a limit, as at f_max; it shrinks with f^2 as one timer
                                   * tick does (90 Hz at 60 kHz, 40 at 40 kHz), so a step always moves the period */
    uint32_t step_up_hz;          /* retreat step per closed half, step_down..2000 */
    uint32_t fit_sep_hz;          /* min spacing of the two lags in an f_res fit */
    float f_res_margin;           /* >= 1.05 */
    float zvs_lag_deg;            /* (a): lag needed to step down: 45, or 30 on s59 */
    float fit_lag_max_deg;        /* lags above this do not feed the f_res fit, 80 */
    float hyst;                   /* relative hold band at each limit */
    float peak_margin_a;          /* >= 3 A coil pickup */
    float pan_q_max, pan_r_min_ohm, pan_min_rms_a;
    uint32_t pan_confirm_halves, overrun_halves;
    uint32_t block_halves;        /* re-approach lock-out after a limit was exceeded */
    float power_band;             /* relative half-width of the power dead band, 0.03..0.2 */
    /* No-pan stop (header "No-pan stop"). no_pan_stop false leaves the clamp alone (host tests'
     * negative control; production keeps the default, true). */
    bool no_pan_stop;
    float no_pan_lag_deg;         /* evidence: lag at least this, (fit_lag_max_deg, 89.5] */
    float no_pan_r_max_ohm;       /* evidence: p_inv / I^2 below this, (0, pan_r_min_ohm] */
    float no_pan_min_rms_a;       /* evidence: half RMS at least this */
    uint32_t no_pan_halves;       /* consecutive evidence halves to stop, <= 3000 (25 s) */
    uint32_t pan_seen_halves;     /* header "Pan seen", 6..120 */
} tank_freq_cfg_t;

typedef struct {
    float ceiling_a;   /* commissioned tank RMS ceiling */
    float inlet_max_a; /* hold on est.inlet_bound_a (adapter inlet_target_a) */
    float peak_trip_a; /* firmware peak trip */
    float request_w;   /* requested input power (adapter requested_w); <= 0 retreats */
} tank_freq_limits_t;

typedef struct {
    bool valid;        /* a complete half cycle with fresh samples */
    bool phase_valid;  /* CT_ZC lag measured over it */
    bool fit_ok;       /* frequency spread over the half <= one approach step: may feed the fit */
    uint32_t f_hz;     /* frequency live at the end of the half (the step basis) */
    float f_fit_hz;    /* mean frequency over the half (the fit's abscissa) */
    float phi_rad;     /* mean lag of the tank current behind the bridge voltage */
    float tank_rms_a, inlet_a, peak_a, p_inv_w;
    float p_in_w;      /* input-side power estimate (input_limits p_in_w) */
    float r_lag_ohm;   /* series R from the lag: (0.9 x line RMS / half RMS) x cos(phi); NAN if unknown */
} tank_freq_obs_t;

typedef enum {
    TF_DOWN = 0,
    TF_HOLD_LIMIT,     /* inside the hysteresis band of a limit, or re-approach blocked */
    TF_HOLD_FLOOR_MIN, /* at f_min */
    TF_HOLD_FLOOR_ZVS, /* at 1.05 f_res */
    TF_UP_INVALID,     /* invalid / stale half */
    TF_UP_NO_PHASE,    /* no CT_ZC lag */
    TF_UP_BELOW_FLOOR, /* below 1.05 f_res */
    TF_UP_LAG,         /* lag below zvs_lag_deg */
    TF_UP_RMS,
    TF_UP_INLET,
    TF_UP_PEAK,
    TF_UP_POWER,       /* input power above (1 + power_band) x request */
    TF_HOLD_POWER,     /* input power inside the request's dead band */
    TF_POWER_AT_FMAX,  /* request below the f_max minimum: capped at f_max */
    TF_FAULT_OVERRUN,  /* effective ceiling exceeded for too long: latch */
    TF_STOP_NO_PAN,    /* no_pan_halves of no-pan evidence: stop the bridge (until reset) */
} tank_freq_reason_t;

typedef struct {
    uint32_t f_hz;            /* target */
    uint32_t floor_hz;
    bool have_anchor, have_fit, pan_present;
    float anchor_hz, anchor_tan;
    float l_over_r_s;         /* L/R from the last two-point fit */
    float f_res_hz, q;        /* current estimate */
    float ceiling_eff_a;
    uint32_t pan_count, overrun;
    uint32_t block_hz, block_left; /* no step down to <= block_hz while block_left > 0 */
    float last_request_w;
    uint32_t no_pan_count;    /* consecutive no-pan evidence halves */
    uint32_t seen_count, unseen_count;
    bool pan_seen;            /* header "Pan seen" */
    float r_ohm;              /* last measured series R, 0 = none */
    bool no_pan_stopped;      /* TF_STOP_NO_PAN returned; held until tank_freq_reset() */
    tank_freq_reason_t reason;
} tank_freq_t;

tank_freq_cfg_t tank_freq_default(void);
bool tank_freq_config_ok(const tank_freq_cfg_t *);
/* Back to f_max; forgets the fit, the pan and any block (call whenever the bridge is not running). */
void tank_freq_reset(tank_freq_t *, const tank_freq_cfg_t *);
tank_freq_reason_t tank_freq_step(tank_freq_t *, const tank_freq_cfg_t *, const tank_freq_limits_t *,
                                  const tank_freq_obs_t *);
/* Two-point series-RLC fit. Both lags inductive (tan > 0), tan(phi) * w increasing with w, and the
 * resonance below both points; otherwise false. */
bool tank_freq_fit(float f1_hz, float tan1, float f2_hz, float tan2, float *w0sq, float *l_over_r_s);
/* Move `from` towards `to` by at most max_step. */
uint32_t tank_freq_slew(uint32_t from, uint32_t to, uint32_t max_step);
#endif
