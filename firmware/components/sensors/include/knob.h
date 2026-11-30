/**
 * @file knob.h
 * @brief Magnetic knob interpretation from TMAG5170 field sets (zapote/ui-board DECISIONS U23-U25), pure.
 *
 * - Angle: atan2(y, x) of the raw field. Steps of KNOB_STEP_DEG (the 24 detents of the superseded
 *   encoder, so one TEMP_UP / TEMP_DOWN per 15 degrees as before) with KNOB_HYST_DEG of hysteresis on
 *   each threshold (U24: >= 1 degree, above the 0.69 degree worst-case p-p jitter). Reversing after a
 *   step needs step + 2 x hysteresis, so jitter at a threshold cannot chatter.
 * - Removal (U25): |B| < 23.7 mT (half the weakest seated field) in a valid set = knob absent at once.
 *   No valid set for KNOB_LOST_MS (100 ms, 20 updates) = absent. Any invalid set inhibits steps at that
 *   sample. Re-acceptance needs KNOB_ACQUIRE_MS (200 ms) of uninterrupted valid sets whose |B| stays
 *   within KNOB_ACQ_STABLE_FRAC of the first; the angle reference is then taken fresh (no step burst).
 *   The SPEC's "and an explicit Start" is the state machine's: the knob never starts anything.
 * - Push (U25): |B| more than KNOB_PUSH_RISE (8 %) above a slow baseline (time constant KNOB_BASELINE_TAU_MS
 *   = 10 s, frozen while pushed); released below KNOB_PUSH_RELEASE (4 %).
 * - Direction: seen from the front the sensor is top-up (package top toward the fascia), so a clockwise
 *   turn decreases atan2(y, x). KNOB_CW_SIGN maps clockwise to TEMP_UP. Bench item: confirm the sign.
 */
#ifndef KNOB_H
#define KNOB_H

#include <stdbool.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define KNOB_REMOVAL_MT       23.7f
#define KNOB_LOST_MS          100u
#define KNOB_ACQUIRE_MS       200u
#define KNOB_ACQ_STABLE_FRAC  0.04f
#define KNOB_STEP_DEG         15.0f
#define KNOB_HYST_DEG         1.0f
#define KNOB_MAX_JUMP_DEG     60.0f  /* between two valid sets: re-reference instead of stepping */
#define KNOB_PUSH_RISE        0.08f
#define KNOB_PUSH_RELEASE     0.04f
#define KNOB_BASELINE_TAU_MS  10000u
#define KNOB_CW_SIGN          (-1)   /* +1 step (TEMP_UP) per clockwise detent = -1 x d(atan2) sign */

typedef enum { KNOB_ABSENT = 0, KNOB_ACQUIRING, KNOB_PRESENT } knob_state_t;
const char *knob_state_name(knob_state_t s);

typedef struct {
    knob_state_t state;
    uint32_t last_valid_ms;   /* last valid set with the knob seated */
    uint32_t last_sample_ms;  /* last valid set (baseline integration step) */
    uint32_t run_start_ms;
    float run_b0;
    float ref_deg, last_deg;
    float baseline_mt;
    bool pushed;
    uint32_t n_pushes, n_rereference;
} knob_t;

typedef struct {
    int steps;          /* + = TEMP_UP, - = TEMP_DOWN */
    knob_state_t state;
    bool state_changed;
    bool pushed;
    bool push_edge;     /* became pushed at this sample */
    float angle_deg;    /* atan2(y, x), degrees (NaN without a valid set) */
    float b_mt;         /* |B| (NaN without a valid set) */
} knob_out_t;

void knob_init(knob_t *k, uint32_t now_ms);
/* One 200 Hz update. valid = the set passed every tmag5170 check. */
void knob_update(knob_t *k, uint32_t now_ms, bool valid, float x_mt, float y_mt, float z_mt, knob_out_t *out);

#ifdef __cplusplus
}
#endif

#endif
