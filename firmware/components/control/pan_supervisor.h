/**
 * @file pan_supervisor.h
 * @brief Firmware runaway supervision for the sensor-r3 C1 pan sensor.
 *
 * Replaces, in TEMPER_PAN_CONTROL_C1 builds, the two legacy firmware checks
 * that C1 trips falsely (output/temper-sensor-r3/firmware/DECISIONS.md D-RUN):
 *
 *   legacy rate latch   15 K/s between two consecutive 10 ms reads. A preheated
 *                       pan placed on the 40 mJ/K disc moves the reading at
 *                       300-460 K/s for about a second, and sensor noise alone
 *                       exceeds 15 K/s over 10 ms. No real pan can be heated
 *                       at 15 K/s by 1.8 kW (lightest modelled pan: 3.2 K/s).
 *   legacy over-target  reading > setpoint + 10 K latches FAULT_THERMAL_RUNAWAY.
 *                       A hot pan placed above the setpoint, or a contact
 *                       change (h_c drop: T_c up to SP + 13 K), trips it.
 *
 * R1, sustained rise (feeds the RUNAWAY latch in check_runaway_boundary):
 *   1 s block means of the raw reading; trip when the block-to-block rise
 *   exceeds rate_max for blocks_required consecutive blocks. A placement
 *   transient decays with the disc's tau63 (<= 1.35 s at the C1 contact
 *   floor) and cannot sustain it; a real runaway that fast still trips within
 *   blocks_required seconds and meets the absolute 300 degC check first.
 *
 * R2, over-target supervision (10 Hz, in PREHEAT/HEATING):
 *   stage 1  max(T_hat, reading) > sp + margin: force the power command to 0
 *            (non-latching; the PID would normally command 0 there anyway);
 *   stage 2a the power stage is not obeying the command -> latch
 *            FAULT_THERMAL_RUNAWAY, when for disobey_hold_s either
 *              - the command has been 0 for settle_s and the bus current still
 *                exceeds disobey_current_a, or
 *              - the bus current exceeds the most the command of the last
 *                settle_s could draw (P_cmd / cmd_v_min) by disobey_excess_a.
 *            This is the failure the legacy over-target latch was a proxy
 *            for, detected directly and usually before the pan reaches the
 *            setpoint;
 *   stage 2b current-independent backup: over target, command 0 for at least
 *            rise_hold_s, and still rising >= rise_min_k over rise_window_s
 *            -> latch FAULT_THERMAL_RUNAWAY. A pan cools with no power; the
 *            hold outlasts a hot-pan placement transient and the pan-centre
 *            lag that keeps the centre rising briefly after the power stops.
 *            Values from the runaway_checks.py sweep (20 s / 5 s / 2 K: no
 *            false trip, and none at half the hold either).
 *            A sensor that finds the pan again after lost contact jumps from the glass's temperature to the pan's, at power 0: a
 *            rise like that one. If the reading passed the target within regain_s of lost contact, 2b looks at it otherwise. Over the
 *            target it waits until the reading has settled, at most regain_s; from there on any rise of rise_min_k above its lowest
 *            latches, however slow. In the wait a rise that does not die away latches. If it was over the target all along (the setting
 *            was lowered) and the jump comes only then, it gets the wait once more. One loss of contact earns this one time: when
 *            the contact flickers, and the reading passes the target again, the rule of the first sentence counts beside this one as soon
 *            as regain_s are over since the first time. The next wait is earned by regood_s of contact in one piece.
 *            So a stage that is on is found a few seconds later than without lost contact. 2a, R1 and the absolute limit do not wait.
 *            Without the sprung sensor's range (CONFIG_TEMPER_BENCH_SPRUNG_MAX_C) lost contact is not told here: 2b as before.
 *
 * Hardware protection is unchanged and independent: the runaway comparator
 * (299-322 degC), the rim-NTC trip (262-288 degC, CR-5), the TCO, and the
 * firmware absolute 300 degC check, which still evaluates every 10 ms read.
 */

#ifndef PAN_SUPERVISOR_H
#define PAN_SUPERVISOR_H

#include <stdbool.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define PSUP_MAX_BLOCKS 64u

typedef struct {
    /* R1 */
    uint32_t rate_block_ms;      /**< 1000 */
    float rate_max_k_per_s;      /**< 15 */
    uint8_t rate_blocks_required;/**< 5 */
    /* R2 */
    float dt_s;                  /**< 0.1 */
    float margin_k;              /**< 10: stage 1 and the over-target test */
    float settle_s;              /**< 0.3: command-zero time before 2a looks */
    float disobey_current_a;     /**< 0.5 */
    float disobey_hold_s;        /**< 0.5 */
    float disobey_excess_a;      /**< 2.5 A above the command's current (~250-300 W) */
    float cmd_v_min;             /**< 100 V: lowest bus voltage for the expected
                                      current P_cmd / V (placeholder until the
                                      bus-current sense scaling is fixed)     */
    float rise_hold_s;           /**< stage 2b command-zero hold */
    float rise_window_s;         /**< stage 2b rise window (whole seconds) */
    float rise_min_k;            /**< stage 2b minimum rise */
    float regain_s;              /**< 2b: a reading that comes back to the pan gets this long over the target to settle */
    float regood_s;              /**< 2b: contact this long, and lost contact earns that wait anew: contact lost in the check's hold-off (10 s) is found within about 25 s */
} psup_params_t;

typedef enum {
    PSUP_OK = 0,
    PSUP_LATCH_DISOBEY = 1,      /**< 2a: current while commanded off */
    PSUP_LATCH_RISING = 2,       /**< 2b: still rising with no command */
} psup_latch_t;

typedef struct {
    /* R1 */
    bool r1_have_block;
    bool r1_have_prev;
    uint32_t r1_block_start_ms;
    double r1_sum;
    uint32_t r1_n;
    float r1_prev_mean;
    uint8_t r1_count;
    float r1_last_rise;
} psup_rate_t;

typedef struct {
    psup_params_t p;
    psup_rate_t rate;
    /* R2 */
    float zero_cmd_s;
    float disobey_s;
    float p_hist[8];             /**< effective command, last periods  */
    uint8_t p_hist_n;
    float blk_acc;
    uint16_t blk_n;
    float blk[PSUP_MAX_BLOCKS];
    uint16_t blk_head;
    uint16_t blk_count;
    psup_latch_t latched;
    float over_s;                /**< over the target for so long */
    float low_c;                 /**< the lowest 1 s mean since it settled */
    float since_lost_s;          /**< since the contact was last known or thought to be gone */
    bool again;                  /**< a jump that came while it was over already has had its wait */
    bool regaining;              /**< it was, when the reading passed the target */
    float waited_s;              /**< since this loss of contact's first wait began, 0: none */
    bool fell;                   /**< the reading was under the target since: not over it all along */
} psup_t;

typedef struct {
    float t_hat_c;
    float t_raw_c;
    float setpoint_c;
    float p_cmd_w;             /**< power the loop asks for this period */
    float bus_current_a;
    bool current_valid;
    bool contact_lost;         /**< the sensor is known or thought not to touch the pan; false without the sprung sensor's range */
} psup_input_t;

typedef struct {
    bool force_zero;           /**< stage 1: command 0 this period      */
    psup_latch_t latch;        /**< latched result (sticky)              */
    float rise_k;              /**< 2b window rise, for logging          */
} psup_output_t;

void psup_default_params(psup_params_t *p);
bool psup_init(psup_t *s, const psup_params_t *p);

/** R1: feed every raw reading (10 ms ticks). Returns true when it trips. */
bool psup_rate_sample(psup_t *s, float t_raw_c, uint32_t now_ms);
/** R1: forget history (state_machine_reset_temp_baseline). */
void psup_rate_reset(psup_t *s);

/** R2: one 10 Hz period. */
void psup_step(psup_t *s, const psup_input_t *in, psup_output_t *out);
/** R2: forget history and the latch at PREHEAT entry (the state machine
 *  holds the latched fault). */
void psup_r2_reset(psup_t *s);

#ifdef __cplusplus
}
#endif

#endif /* PAN_SUPERVISOR_H */
