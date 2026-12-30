#ifndef TEMPER_N21_BINDING_H
#define TEMPER_N21_BINDING_H
/*
 * Native-21 power-stage binding for the integrated SELV controller (zapote/controller).
 *
 * It implements power_binding_t (power_service.h) over a small HAL table (n21_hw_ops_t), so all of
 * the logic here is host-testable with fakes; firmware/components/power/n21_hw_esp32.c is the
 * ESP32-S3 implementation of the table. Two execution contexts share one n21_binding_t:
 *   - n21_acquire_step(): the acquisition context, every acq_period_us (625 us = 13 samples per
 *     half line cycle). Reads VBUS/CT_MON (ADC1), the AD8436 tank RMS (U15, MCP3208), CT_ZC phase and
 *     LINE_ZC edges; assembles each half line cycle and runs input_limits_half_cycle on it.
 *   - power_service_tick() -> sample()/backend: the control task (10 ms), the adapter's sole owner.
 * ops.lock/unlock guard the shared state.
 *
 * Safety properties (each has a host test):
 *   - commissioned=false by default: n21_config_default() is N21_MODE_INHIBITED and nothing binds.
 *   - Firmware never asserts PERMIT. The HAL table has no PERMIT output; the only interlock output
 *     is the IL_RESET_N request, issued solely by n21_request_interlock_reset() with an explicit
 *     operator confirmation, never from a fault, sample or tick path, and never while PWM is live.
 *   - Any input fault (BUS_FAULT, RAIL_OK, PERMIT, SUP_RUN_OK, VBUS invalid/over-range, CT_MON,
 *     RMS channel, CT_ZC phase, tank RMS over the envelope, LINE_ZC loss) or a stale sample makes
 *     sample() return false, which power_service turns into a latched inhibit.
 *   - Tank ceiling (tank_freq.h): one commissioned value, limits.tank_limit_a (17.5 A default,
 *     <= 24 A for the s57 H bank), set with n21_config_set_tank_ceiling(), which derives the RMS trip (1.05 x, on the
 *     half-cycle RMS), the per-sample crest guard (1.5 x) and the peak trip (min(2.17 x + 3, 62)).
 *   - The half-cycle RMS is time weighted (n21_half_close); a stuck-low AD8436 channel (RMS below
 *     max|CT_MON| / (1.20 x 2.17) for 6 halves while the bridge runs) latches N21_FAULT_RMS_CHANNEL
 *     (tank_freq.h). The bench shadow RMS (rms_shadow.h) is telemetry only.
 *   - Frequency (COMMISSIONED only): the per-pan loop (tank_freq_step, once per closed half while
 *     the gate is on) sets a target in [f_min, f_max]; the control tick slews the live frequency
 *     towards it by at most step_up_hz per tick, and apply_cycle refuses any other plan or step.
 *     The loop's power target is the adapter's requested_w, handed over by that same tick.
 *     A live change goes through ops.pwm_update (period and compares from shadow registers at
 *     timer zero); with the bridge stopped, through pwm_program. With the gate off the loop is
 *     reset and the frequency returns to f_max.
 *
 * Run gate (COMMISSIONING.md H1): fullbridge_apply qualifies the four PWM captures on every tick,
 * including idle, and expects a separate request/enable to gate the drivers (round-5 REQUEST ->
 * SUP_RUN_OK). Controller layout L2 provides it: RUN_EN (GPIO14) ANDed with the interlock latch by
 * U37 (DECISIONS C23), so the gate can only remove permission. With run_gate == NULL (an earlier
 * capture without U37) the binding refuses N21_MODE_COMMISSIONED; bench bring-up uses the bounded
 * bench session instead.
 *
 * Interlock read-backs (n21_status_rb_t): the latch (latch_ok) qualifies arming and idle as
 * before; the final PERMIT read-back must follow the gate: high while it is on, low while it is
 * off. PERMIT_RB high with RUN_EN low means the gate can no longer remove permission (U37 or a
 * PERMIT short): N21_FAULT_HW.
 *
 * Start sequence (controller DECISIONS C39; power-stage option P, c50-permit-gate; OPEN-ITEMS B13
 * H2 check 2). Idle keeps the pads live with the gate off (capture qualification). The gate rises
 * only with the pads forced low: RUN_EN rising re-arms the controller's capacitive-mode detector,
 * and under option P the power board's BIAS_GOOD = bias_ok AND PERMIT starts only then. After
 * cfg.start_check_us (config.yaml BIAS_GOOD_PERMIT_RISE_MS) PERMIT_RB must read high and BIAS_GOOD
 * (ops.read_bias_good) must read high; only then are the pads released. If BIAS_GOOD is low or
 * unreadable, RUN_EN drops again, the pads return to idle qualification and the request is held
 * refused (telemetry bias_refused, "NO POWER BIAS") until it is withdrawn: no fault, and no retry
 * per tick. The sequence runs at every gate rise (a start, or a restart after the request went to
 * zero); with read_bias_good == NULL (no J4.1 input) the same order and wait apply without the
 * check.
 *
 * Pan refusals (coil study temper-coil-r1 F3 / F4; telemetry pan_refusal). A refusal stops the
 * bridge the way a BIAS_GOOD refusal does: RUN_EN low, the pads back to (or kept in) idle
 * qualification, no fault, and the request held refused until it is withdrawn. It clears only
 * when the adapter's request has gone to zero (set_request(false) with requested power 0), so a
 * refused start never restarts on its own: the user starts again (UL 858 47.8 manual reset).
 *   - N21_PAN_NO_PAN_STOP: the loop's no-pan stop (tank_freq.h "No-pan stop", TF_STOP_NO_PAN),
 *     2 s of no-pan evidence with the bridge running: an empty coil, or a pan lifted mid-cook.
 *     The acquisition context records it; the next control tick (<= 10 ms) drops RUN_EN.
 */
#ifdef ESP_PLATFORM
#include "sdkconfig.h" /* the structs below depend on it: every file must see the same */
#endif
#include "power_service.h"
#include "line_zc.h"
#include "n21_pins.h"
#include "n21_signal.h"
#include "tank_freq.h"
#include "wall_current.h"
#include "off_check.h"
#include "relay24.h"
#if CONFIG_TEMPER_BENCH_EDGE
#include "edge_shot.h"
#endif
/* The stored verdict on the power stage. Anything else, also none at all: not known to be sound, K2 stays open. */
#define N21_STAGE_SOUND 0x5A17E0C1u
#define N21_STAGE_STUCK 0xA5E81F3Eu
#include <stdatomic.h>

typedef enum { N21_MODE_INHIBITED = 0, N21_MODE_BENCH = 1, N21_MODE_COMMISSIONED = 2 } n21_mode_t;

typedef struct {
    n21_mode_t mode;           /* zero = INHIBITED: no binding, pads held low */
    bool calibrated;           /* every bench-measured field below has been entered */
    uint32_t timer_hz;         /* MCPWM resolution, 80 MHz */
    tank_freq_cfg_t freq;      /* loop; freq.f_max_hz is the start and the bench-session frequency */
    uint32_t input_deadtime_ns;/* MCU input non-overlap, 200 ns (DECISIONS 2026-10-03 O07) */
    float max_power_w, inlet_target_a, auxiliary_reserve_w;
    bool wall_sensor;          /* s59's wall-current sensor is on J14 (n21_config_power_s59) */
    float wall_outside_a;     /* current on the same cord that the sensor cannot see: the 15 V adapter: what it adds to the rms at up to 55 W from the wall */
    float wall_gain_trim;      /* 0 => 1.0 and the untrimmed error; bench: wall meter vs reading, one point */
    bool off_check;            /* look for power that still flows with the bridge switched off (off_check.h). On by default */
    input_limits_cfg_t limits; /* input_limits_native21(); est_error from the bench */
    n21_analog_cal_t analog;
    uint32_t vbus_error_bound_uv; /* measured 12 dB residual at ADC input, 0 = unknown */
    bool vbus_trips_verified;    /* independent raw thresholds and loaded accuracy */
    int32_t vsw_delay_ns, ct_zc_delay_ns;
    bool ct_zc_inverted;
    float min_lag_deg;
    line_zc_config_t line_zc;
    float rectifier_drop_v, startup_budget_w;
    /* Derived from limits.tank_limit_a by n21_config_set_tank_ceiling(); may only be lowered. */
    float tank_rms_trip_a;     /* half-cycle RMS trip: 1.05 x ceiling */
    float tank_crest_guard_a;  /* per AD8436 sample: 1.5 x ceiling */
    float tank_peak_trip_a;    /* raw CT_MON instantaneous: min(2.17 x ceiling + 3, 62) A, kept
                                * below TANK_PEAK_TRIP_MAX_A (62.5 A, under the CT band low corner:
                                * 64.55 A to stage 53, 67.36 A with R44 / R45 11 k); the hardware
                                * CT/shunt bands are the backstop */
    float cos_phi_min_current_a; /* below this CT_ZC is undefined: cos(phi) := 1 (conservative) */
    uint32_t acq_period_us, sample_max_age_us, ct_zc_max_age_us, capture_age_us, half_max_gap_us;
    uint32_t bench_max_ms;
    /* Auxiliary allowance schedule (stage 16, blower_aux.h). The allowance in force starts at the
     * worst case (limits.aux_max_a) and follows n21_set_aux_allowance(): up by at most aux_slew_a
     * per closed half line cycle, down at once (the scheduler already delays releases). A value
     * older than aux_max_age_us, or outside [aux_min_a, aux_max_a], means the worst case. */
    float aux_slew_a;
    uint32_t aux_max_age_us;
    /* Start sequence wait between RUN_EN rising (pads forced low) and the BIAS_GOOD check / pad
     * release: config.yaml BIAS_GOOD_PERMIT_RISE_MS (2 ms). 500..10000 us. */
    uint32_t start_check_us;
} n21_config_t;

typedef struct {
    uint64_t (*now_us)(void *);
    void (*lock)(void *);
    void (*unlock)(void *);
    /* PWM. program: only while the pads are not live. outputs(false) must leave all four pads
     * low (force + GPIO low, D-25) and is attempted even after a failure. */
    bool (*pwm_program)(void *, const bridge_cycle_t *);
    /* Live retiming while the pads run: same dead time, period and compares loaded from shadow
     * registers at the next timer zero (TEZ) so every period is whole. The binding bounds the step
     * (<= step_up_hz). Required for COMMISSIONED. */
    bool (*pwm_update)(void *, const bridge_cycle_t *);
    bool (*pwm_outputs)(void *, bool live);
    /* BENCH only. Install an asynchronous cutoff before releasing pads. Zero cancels. */
    bool (*bench_guard)(void *, uint32_t ms);
    /* Required for BENCH reset and gate sessions. Recheck application and
     * cooling proof after waits, without holding the acquisition lock. */
    bool (*bench_permit)(void);
    bool (*pwm_capture)(void *, n21_pwm_capture_t *);
    /* Firmware driver enable ANDed into PERMIT. NULL on the controller as captured (gap H1). */
    bool (*run_gate)(void *, bool on);
    /* Control-context wait inside the start sequence: at least us, yielding so the acquisition
     * context keeps sampling. Required for BENCH and COMMISSIONED. */
    void (*delay_us)(void *, uint32_t us);
    /* Power board BIAS_GOOD on J4.1 (B13 H2). false: unreadable. NULL: the controller has no J4.1
     * input (CTRL_GPIO_BIAS_GOOD_RB undefined): no check, nothing claimed. */
    bool (*read_bias_good)(void *, bool *high);
    bool (*read_status)(void *, n21_status_rb_t *);
    /* IL_RESET_N falling edge. The latch grants PERMIT only with every source healthy. */
    bool (*interlock_reset_pulse)(void *);
    bool (*read_adc1)(void *, float *vbus_mv, float *ct_mon_mv);
    bool (*read_ext_adc)(void *, unsigned channel, uint16_t *code); /* U15, MCP3208 (CTRL_U15_CH_*), under bus lock */
    bool (*read_ct_zc)(void *, uint32_t *zc_ticks, uint64_t *t_us);
    size_t (*line_zc_edges)(void *, uint64_t *t_us, bool *level, size_t max);
    /* Optional, bench-only (Kconfig TEMPER_POWER_SHADOW_RMS; NULL otherwise). Called once per closed
     * line half in the acquisition context: returns the shadow tank RMS of the half just ended and the
     * ADC clock it ran at, and is told the commanded bridge frequency for the next half's clock
     * choice (rms_shadow.h). The result goes into telemetry only; it never reaches a limit or trip. */
    bool (*shadow_half)(void *, uint32_t next_f_hz, float *rms_a, uint32_t *fs_hz);
    /* Required with cfg.wall_sensor: hands over and clears the sum (wall_sum_add) of the J14 samples since the last call. Called once
     * per line half in the acquisition context. */
    void (*wall_half)(void *, wall_sum_t *);
    /* Required. relay_24v: EN_24V; false if the pin does not follow. The record is one word that outlives a power cut; the write
     * returns true only once it reads back. Control context, except the write from n21_stage_repaired(). */
    bool (*relay_24v)(void *, bool closed);
    bool (*stage_record_read)(void *, uint32_t *);
    bool (*stage_record_write)(void *, uint32_t);
#if CONFIG_TEMPER_BENCH_EDGE
    /* EDGE-TEST.md step 2, image "bench-edge" only. Fires the plan once, timed and ended by hardware, reads the pads and PERMIT back meanwhile
     * and leaves all four pads low. false: nothing was fired. live false: the trial, refused by the hardware side if RUN_EN is up. */
    bool (*edge_fire)(void *, const edge_plan_t *, bool live, edge_seen_t *);
    bool (*line_dark)(void *); /* the mains' zero detector answers, and sees no voltage now */
#endif
    void *ctx;
} n21_hw_ops_t;

typedef enum {
    N21_FAULT_NONE = 0, N21_FAULT_HW, N21_FAULT_VBUS_OVERRANGE, N21_FAULT_CT_MON,
    N21_FAULT_TANK_PEAK, N21_FAULT_RMS_CHANNEL, N21_FAULT_TANK_RMS, N21_FAULT_PHASE,
    N21_FAULT_CT_ZC_STALE, N21_FAULT_PWM,
    N21_FAULT_WALL_SENSOR,    /* s59: missing, wrong idle level, off the scale, or at odds with the estimate */
    N21_FAULT_STUCK_ON,       /* power still flows with the bridge switched off (off_check.h) */
    N21_FAULT_K2_WELDED,      /* the 24 V is there with K2 open */
    N21_FAULT_STAGE_FAILED,   /* stored: a stage was stuck on, and nobody has said it was repaired */
    N21_FAULT_STAGE_UNKNOWN,  /* no readable record */
    N21_FAULT_K1_OPEN,        /* the line sags under a small load as if it came through R147 */
} n21_fault_t;

/* Why the current request is held refused (n21_binding.h "Pan refusals"). */
typedef enum {
    N21_PAN_OK = 0,
    N21_PAN_NO_PAN_STOP,      /* no pan (or lifted) while running: the loop's no-pan stop */
    N21_PAN_K1_OPEN,          /* not about the pan: relay K1 looks open. Held the same way; K1_STOPS in a row are N21_FAULT_K1_OPEN */
} n21_pan_refusal_t;

/* Why sample() gave up on the line, for the panel's words: no LINE_ZC timing, or timing but no half cycle of 100 V or more. */
typedef enum { N21_LINE_OK = 0, N21_LINE_LOST, N21_LINE_LOW } n21_line_loss_t;

/* Relay K1 bridges the soft start (R147, F3) and hangs on the 24 V; nothing reads it back. BUS_FAULT clears when the 24 V has passed
 * about 5 V. After that: at most 30 ms to its full height (Mean Well MPM-20: rise time), K1 pulls in at 20.4 V at worst
 * (power-s59/circuit.txt), 15 ms to close at its rated voltage (Hongfa HF105F). 200 ms leaves three times that.
 * After a gap in the line: 1.5 s set-up (MPM-20, typical), then the same, 1.8 s. */
#define K1_AFTER_BUS_FAULT_US 200000u
#define K1_AFTER_LINE_US      1800000u
#define K1_LINE_V             85.0f   /* MPM-20: from 80 V */
/* And K1 that never closes at all (coil, contact, R152). R147 and F3, at least 33 ohm, then stand between the line and the bus: the power is
 * line x (idle - line) / 33 ohm at most, 130 W at the very best, and over about 35 W the bus peaks K1_SAG under its idle value. A house with 2 ohm
 * of wiring loses 5 % where that check would believe in K1. So from the first start after arming the line's reading under load is compared with
 * the last idle one:
 *   under K1_SAG of it, and no more power than K1_MARGIN times what fits through K1_OPEN_OHM, for K1_SAG_HALVES in a row, or once
 *   under 100 V, where the stage stops anyway: the stage stops, and the request is held refused like
 *   one without a pan (N21_PAN_K1_OPEN): a new START is enough. The third such stop with no proof in between is N21_FAULT_K1_OPEN, until
 *   a restart. Not stored.
 *   not under it, at K1_PROOF_W or more by a measured lag, as often in a row: K1 is closed. It hangs on the same 24 V, whose
 *   loss takes the pads down, and so does a gap in the mains; until then it is not asked again, however often the heat goes off and on.
 * It only ever stops. Another appliance that pulls the line down by 8 % just before or within those few halves looks the same, and the
 * cook is stopped by mistake (test_k1_open.c, `wide`). */
#define K1_SAG         0.92f
#define K1_OPEN_OHM    33.0f
#define K1_MARGIN      2.0f
#define K1_PROOF_W     80.0f
#define K1_SAG_HALVES  2u
#define K1_STOPS       3u      /* three starts 2.5 s apart take F3 to 0.36 of its typical melting curve (test_k1_open.c) */
#define N21_K1_OPEN_WORDS "RELAY K1 NOT CLOSED"
#define N21_K1_AGAIN_WORDS "RELAY K1? START AGAIN"
#define K2_WALL_US            30000u  /* 20 ms after K2 moved (power board R2), and the half cycle that was open */

/* Line pause (CONFIG_TEMPER_LINE_PAUSE, off by default). When the line is the only thing lost, the control tick that would have
 * locked the stage takes the gate and the pads down instead and drops the line record, so the stage must arm again. It may after
 * LINE_PAUSE_GOOD_HALVES in a row, each with its timing, LINE_PAUSE_BACK_V or more. Everything else locks as it
 * does without the option, at once: a latched fault, the interlock, its trip or fault inputs, PERMIT up with the gate down, coil
 * current with the gates off, a bad reading; so do LINE_PAUSE_MAX_US without a restart, and a loss after LINE_PAUSE_TRIES in LINE_PAUSE_WINDOW_US.
 * Relay K1 hangs on the board's 24 V. If that goes, the 5 V behind it goes and BUS_FAULT locks: a pause never spans the bus filling
 * again. If the 24 V only sags, K1 may open and close again on a bus that is still full; the second of good halves covers that. */
#define LINE_PAUSE_GOOD_HALVES 120u     /* and K1_AFTER_LINE_US, the longer of the two */
#define LINE_PAUSE_BACK_V      104.0f
#define LINE_PAUSE_NO_COIL_A   1.0f
#define LINE_PAUSE_QUIET_US    20000u
#define LINE_PAUSE_MAX_US      3000000u
#define LINE_PAUSE_TRIES       3u
#define LINE_PAUSE_WINDOW_US   600000000u
struct n21_binding;
bool n21_line_paused(const struct n21_binding *); /* control context; always false without the option */

typedef enum {
    N21_INIT_ERROR = 0,      /* bad config/HAL: pads low, nothing bound */
    N21_INIT_INHIBITED,      /* default: pads low, acquisition for telemetry only */
    N21_INIT_BENCH,          /* bench sessions allowed, adapter not bound */
    N21_INIT_BIND,           /* *out is ready for power_service_bind (commissioned) */
    N21_INIT_NO_RUN_GATE,    /* COMMISSIONED refused: hardware gap H1 */
    N21_INIT_NOT_CALIBRATED  /* COMMISSIONED refused: calibration record incomplete */
} n21_init_t;

typedef struct {
    float bus_v, ct_mon_a, tank_rms_a, cos_phi, phi_rad, v3v3;
    float vbus_mv, ct_mon_mv;  /* ADC input before range checks and trims, NaN if the read failed */
    float phase_meas_rad;      /* last phase actually measured (needs a session and >= cos_phi_min_current_a) */
    uint64_t phase_meas_us;    /* its time (0 = none yet) */
    uint64_t sample_us;        /* time of these readings (0 = none yet) */
    n21_half_result_t last_half;
    uint32_t halves_ok, halves_bad;
    bool have_half, zc_locked, pads_live, gate_on, armed_line, bench_active, sample_invalid;
    /* Start sequence: the current request was refused (BIAS_GOOD not high after the gate rose). */
    bool bias_refused;
    /* The current request is held refused for the pan (header "Pan refusals"). */
    n21_pan_refusal_t pan_refusal;
    uint64_t gate_edge_us;     /* last RUN_EN change (0 = none yet) */
    uint32_t gate_rises;       /* start sequences run */
    n21_fault_t fault;
    n21_line_loss_t line_loss; /* set with the stop, kept */
    /* frequency loop */
    uint32_t freq_hz, freq_target_hz, floor_hz;
    float f_res_hz, q, ceiling_eff_a;
    bool pan_present;
    bool pan_seen;             /* running, with fresh halves, and a pan's series R (tank_freq.h "Pan seen") */
    float pan_r_ohm;           /* last measured series R, 0 = none */
    tank_freq_reason_t freq_reason;
    float aux_a;               /* auxiliary allowance in force (inlet_bound_a includes it) */
    /* Bench shadow RMS from raw CT_MON (rms_shadow.h), next to the AD8436 reading in last_half.est:
     * telemetry only. shadow_valid false when absent or the half had too few samples. */
    bool shadow_valid;
    float shadow_rms_a;
    uint32_t shadow_fs_hz;
    float wall_a;              /* s59 wall-current sensor, A RMS over the last line cycle; NAN without a reading */
    float wall_raw_a;          /* the same before wall_gain_trim: the only figure a new trim may be worked out from */
    wall_state_t wall_state;
    bool still_on;             /* power still flows after a stop that also took the PWM away: only the plug is left. Latched */
    relay24_state_t k2;
    relay24_why_t k2_why;      /* of the last attempt that failed */
    uint32_t k2_closings, stage_writes;
} n21_telemetry_t;

/* U15's other inputs, for components/control/board_watch.h: one more channel every eighth sample, all five within 25 ms. They only
 * inform: a failed read latches nothing here, the reading just grows old. */
typedef struct {
    uint16_t code[8];           /* by CTRL_U15_CH_* */
    float rim_mean;             /* of the last 16 rim codes, NAN before that */
    uint64_t oldest_us;         /* when the oldest of the five was read, 0: one is still missing */
} n21_u15_t;

typedef struct n21_binding {
    n21_config_t cfg;
    n21_hw_ops_t ops;
    n21_mode_t mode;
    bridge_cycle_t cycle;
    n21_phase_cfg_t phase;
    line_zc_t zc;
    n21_half_t half;
    n21_line_agg_t agg;
    n21_line_ref_t line_ref;    /* the level a sag may jump back to (n21_signal.h) */
    n21_telemetry_t tm;
    atomic_uint fault; /* first fault wins across acquisition and control */
    tank_freq_t tf;             /* loop state (acquisition context, under lock) */
    uint32_t cycle_hz;          /* frequency of the programmed cycle */
    uint32_t freq_cmd_hz;       /* frequency last handed to the adapter */
    float request_w;            /* adapter requested power, the loop's power target */
    uint64_t last_sample_us, last_report_us, last_reset_us, bench_until_us;
    uint32_t serial, samples;
    uint16_t ref_code;
    uint16_t u15_code[8], u15_rim[16];
    uint64_t u15_us[8];
    uint32_t u15_turn, u15_rims;
    float pan_model_w;
    float thermal_limit_a;      /* thermal tank RMS clamp (coil-sensor fault), if thermal_limited */
    bool thermal_limited;
    float wall_cap_a;           /* n21_set_wall_cap */
    float aux_set_a;            /* last scheduled allowance (n21_set_aux_allowance) */
    uint64_t aux_set_us;
    bool have_aux;
    float aux_now_a;            /* allowance in force, ramped per half */
    bool initialized, programmed, armed_line, invalid, have_sample;
    /* Control writes these even when outside the acquisition mutex. */
    atomic_bool pads_live, gate_on;
    /* CT_ZC is meaningful only while the bridge drives a settled tank (read_phase in n21_binding.c). */
    atomic_bool gate_dropping;  /* set before RUN_EN falls: a read in progress may lose its edges */
    uint64_t phase_from_us;     /* under lock: no phase before this */
    unsigned lag_high_n;        /* consecutive samples past N21_MAX_LAG_RAD */
    bool invalid_pending; /* hand off a transient invalid ADC sample to the control tick */
    bool have_reset;
    atomic_bool bench_active;
    atomic_bool bias_refused;          /* start sequence refused this request (set_request(false) clears) */
    n21_pan_refusal_t pan_refusal; /* held until the request is withdrawn (header "Pan refusals") */
    uint64_t gate_edge_us;      /* last RUN_EN change */
    atomic_uint_least32_t gate_rises;
    bool half_live;             /* pads live at every sample of the open half */
    off_check_t off, stopped;   /* RUN_EN low with the pads toggling; and with the pads low too, after a stop */
    float bus_lo, bus_hi;       /* of the open half, also with a fault latched (half.s stops then) */
    unsigned bus_n;
    relay24_t k2;               /* control context */
    uint8_t quiet_n;            /* halves in a row, bridge off and the wall sensor read, without power */
    bool stuck_stored;
    bool stuck_on_record; /* at the start of this session */
    unsigned store_tries;
    bool k2_closed;             /* what EN_24V was last told */
    uint64_t k2_moved_us;       /* under the lock */
    uint64_t k1_from_us, k1_line_us; /* BUS_FAULT was last up then; the line is good enough for K1 from then on */
    uint32_t k1_bad;
    uint8_t k1_stops;           /* K1 looked open so often, with no proof in between */
    float k1_idle_v;            /* the line in the last half without RUN_EN, 0 = none */
    bool half_idle;             /* RUN_EN low at every sample of the open half */
    atomic_bool k1_proven;
    uint8_t k1_low_n, k1_fine_n;
    uint64_t store_us;
    wall_t wall;
    bool wall_seen;             /* one believable wall reading since init: needed to arm */
    uint64_t init_us;
    uint32_t wall_bad_n;        /* consecutive halves without a believable wall reading */
    uint32_t rms_implaus_n;     /* consecutive stuck-low halves (tank_rms_implausible) */
    bool resting;               /* power_service_rest(): nothing arms */
    bool line_paused;           /* TEMPER_LINE_PAUSE only; control context, as the next three */
    uint64_t pause_us[LINE_PAUSE_TRIES]; /* when the last ones began */
    uint32_t pauses, pause_ok, pause_bad; /* how many; halves counted when the good ones began */
#if CONFIG_TEMPER_BENCH_EDGE
    edge_ladder_t edge_ladder;
    uint64_t edge_last_us;      /* the last shot, 0: none since the start */
    uint64_t line_edge_us;      /* last edge of LINE_ZC, 0: none; under the lock */
    bool edge_bus_was_dead;     /* since n21_edge_fire() last looked: the coil may be another one now; under the lock */
    uint32_t edge_look_ns;      /* the slowest look of the read-back since the start, for the console */
#endif
} n21_binding_t;

n21_config_t n21_config_default(void);
/* Sets the commissioned tank ceiling (TANK_CEILING_MIN_A..TANK_CEILING_MAX_A) and every trip derived
 * from it. Out of range: false, and the config is made invalid (init refuses it). */
bool n21_config_set_tank_ceiling(n21_config_t *, float ceiling_a);
/* Power board s59: wall-current sensor on J14. Raises nothing: 13.5 A, 45 deg and the ceiling already set stay. */
void n21_config_power_s59(n21_config_t *);
/* Its three raised limits, for after the reviewer's second release: 15 A held on the sensor (trip 16.5), 28 A tank
 * ceiling, 30 deg least lag. Refused at init unless wall_gain_trim is set, that is, compared with a wall meter. */
void n21_config_s59_raised(n21_config_t *);
n21_init_t n21_binding_init(n21_binding_t *, const n21_config_t *, const n21_hw_ops_t *,
                            power_binding_t *out);
void n21_acquire_step(n21_binding_t *);
bool n21_set_pan_model(n21_binding_t *, float watts);
/* Thermal clamp on the tank RMS ceiling (controller L3: a latched coil-sensor fault derates the
 * tank to <= 17.5 A, thermal_mgmt.h COIL_SENSOR_FAULT_TANK_MAX_A). The frequency loop holds
 * min(commissioned ceiling, clamp); the derived trips stay those of the commissioned ceiling.
 * limited=true requires tank_ceiling_ok(a) (else false, nothing changes); false clears. */
bool n21_set_thermal_tank_limit(n21_binding_t *, bool limited, float a);
/* The person's own limit of the wall current, for a shared circuit: the frequency loop holds the lower of this and the commissioned
 * inlet_target_a. It never raises anything, and every trip stays that of the commissioned limit. Under N21_WALL_CAP_MIN_A or not a number:
 * N21_WALL_CAP_MIN_A. */
#define N21_WALL_CAP_MIN_A 8.0f
void n21_set_wall_cap(n21_binding_t *, float a);
/* Auxiliary inlet allowance scheduled from the blower drive (blower_aux_step(), every blower
 * tick). Out of range or NaN is stored as is and read as the worst case. False only for NULL. */
bool n21_set_aux_allowance(n21_binding_t *, float aux_a);
/* Record plausibility only. Cannot prove that the physical assembly was measured. */
bool n21_vbus_qualified(const n21_config_t *);
bool n21_request_interlock_reset(n21_binding_t *, bool operator_confirmed);
/* Start-up of a COMMISSIONED binding (state_init_update). The interlock latch powers up tripped
 * (controller DECISIONS C6) and only an operator may clear it, so POST's PWM check cannot pass until
 * then. NOT_USED: another mode, nothing to wait for. BLOCKED: a latched binding fault. */
typedef enum {
    N21_ARM_NOT_USED = 0, N21_ARM_BLOCKED,
    N21_ARM_SOURCE_BAD,   /* latch tripped and a source is still unhealthy: a reset cannot hold */
    N21_ARM_NEEDS_RESET,  /* latch tripped, every source healthy: ask the operator */
    N21_ARM_SETTLING,     /* latch granted, waiting for line records */
    N21_ARM_ARMED
} n21_arm_t;
n21_arm_t n21_arm_state(n21_binding_t *);
void n21_telemetry(n21_binding_t *, n21_telemetry_t *);
bool n21_u15(n21_binding_t *, n21_u15_t *); /* any task; false only for NULL */
/* Control task, once per tick after power_service_tick(), in every mode: K2 (relay24.h) and the stored verdict. */
void n21_relay_tick(n21_binding_t *);
/* The owner's word that the stage was repaired, from the USB console only. Counts from the next restart. Refused while this
 * session has seen the stage stuck: switch off first. After a recorded POWER STAGE FAILED it takes replaced as well: what releases a
 * new controller is no answer to that. */
bool n21_stage_repaired(n21_binding_t *, bool replaced);
const char *n21_fault_name(n21_fault_t);
/* Faults that must be heard even in an image that never heats: power that will not go off, or a part that failed that way. */
static inline bool n21_fault_is_alarm(n21_fault_t f) { return f == N21_FAULT_STUCK_ON || f == N21_FAULT_K2_WELDED || f == N21_FAULT_STAGE_FAILED; }
/* Bench sessions (N21_MODE_BENCH only, adapter not bound): bounded live PWM with every fault
 * check of the acquisition path plus capture timing checked against the programmed cycle. */
bool n21_bench_qualify(n21_binding_t *, bool operator_confirmed);
/* The asynchronous timer path must never write binding state, owned by the control task. */
bool n21_bench_cutoff(const n21_hw_ops_t *ops);
bool n21_bench_start(n21_binding_t *, uint32_t duration_ms, bool operator_confirmed);
bool n21_bench_poll(n21_binding_t *);  /* false once stopped (time-out or fault) */
void n21_bench_stop(n21_binding_t *);
#if CONFIG_TEMPER_BENCH_EDGE
/* One double pulse (edge_shot.h), in the control context; returns with everything off. Before it, the same pulses are fired with the drivers
 * off and must read back as ordered. n21_bench_start() does nothing in this image. cut_ns: when PERMIT fell, for EDGE_FIRED_CUT. */
edge_result_t n21_edge_fire(n21_binding_t *, const edge_order_t *, bool operator_confirmed, uint32_t *cut_ns);
/* In place of n21_bench_qualify(): the trial of all four transistors, drivers off, on a dead bus with K1 shut. *why: if refused. */
bool n21_edge_qualify(n21_binding_t *, bool operator_confirmed, edge_result_t *why);
#endif
#endif
