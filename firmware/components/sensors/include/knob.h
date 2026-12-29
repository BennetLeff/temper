/**
 * @file knob.h
 * @brief Magnetic knob interpretation from TMAG5170 field sets (zapote/ui-board DECISIONS U23-U25), pure.
 *
 * - Angle: atan2(y, x) of the raw field. Steps of KNOB_STEP_DEG (the 24 detents of the superseded
 *   encoder, so one TEMP_UP / TEMP_DOWN per 15 degrees as before) with KNOB_HYST_DEG of hysteresis on
 *   each threshold (U24: >= 1 degree, above the 0.69 degree worst-case p-p jitter). Reversing after a
 *   step needs step + 2 x hysteresis, so jitter at a threshold cannot chatter.
 * - Removal (U25): |B| < 23.7 mT (half the weakest seated field) in a valid set = knob absent at once.
 *   Any invalid set = absent at that sample (owned-controls SPEC line 50: an invalid sample latches the
 *   heating inhibit at once); no sample at all for KNOB_LOST_MS (100 ms) = absent. Re-acceptance needs KNOB_ACQUIRE_MS (200 ms) of uninterrupted valid sets whose |B| stays
 *   within KNOB_ACQ_STABLE_FRAC of the first; the angle reference is then taken fresh (no step burst).
 *   The SPEC's "and an explicit Start" is knob_gate's (below): the knob never starts anything.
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
#define KNOB_RELEASE_MS       300u   /* before a START counts */
#define KNOB_PRESS_MS         1000u  /* a START down for longer is held, not pressed */
#define KNOB_FIRST_MS         10000u /* after the switch-on START must have been up for this long before the first one counts */
#define KNOB_WET_SHUT         3u     /* so many STARTs for nothing: a click of the knob counts only ... */
#define KNOB_WET_QUIET_MS     30000u /* ... after this long without another */
#define KNOB_CW_SIGN          (-1)   /* +1 step (TEMP_UP) per clockwise detent = -1 x d(atan2) sign */

typedef enum { KNOB_ABSENT = 0, KNOB_ACQUIRING, KNOB_PRESENT } knob_state_t;
const char *knob_state_name(knob_state_t s);

typedef struct {
    knob_state_t state;
    uint32_t last_sample_ms;  /* last update, valid or not (gap detection, baseline step) */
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

/* Heating interlock (owned-controls SPEC lines 50-52; DECISIONS U23 "Inhibit"). The UI task feeds one
 * sample per knob update (seated = knob PRESENT; false for every invalid set, a lifted knob or a lost UI
 * board); the control task asks through STOP and START, which it already polls.
 * - Not seated (now, or for KNOB_LOST_MS without a sample): STOP reads pressed, so the state machine's
 *   existing stop path ends heating. Leaving the seated state also latches one STOP until it is taken,
 *   so an inhibit shorter than the control task's poll is not lost.
 * - Never starts by itself. A START counts once, and only as a fresh press: the knob seated, every control
 *   (START, STOP, BACK, the knob's push) seen released for the KNOB_RELEASE_MS right before it, and taken
 *   within KNOB_PRESS_MS of going down. So a START that jams or stays wet, at any moment, starts nothing: not
 *   after STOP, a timer's end, a cleared fault or at power-up. Nor does any START while STOP is held.
 * - A wet START that opens for longer than that looks like a finger each time. So a START that did nothing (during a cook, in COOLING, without
 *   the knob, too soon after the switch-on) blocks every later one until knob_gate_reuse(): a click of the knob, which water cannot do. BACK is
 *   no such sign: it gets wet with START. But a click is also how the next temperature is set, with START still wet. So after three STARTs for
 *   nothing it counts only once START has been quiet for 30 s.
 *   What is left: the first closure of a START that gets wet where a START would be right, or that has closed less than three times before the
 *   click, or not at all in the cook or in the first 10 s after the switch-on. No program can tell those from a finger.
 * - An accepted Start clears a STOP latched while nothing was heating (START is read in IDLE only). */
typedef struct {
    bool seated;
    bool armed;       /* everything was released for long enough: the next START down is a press */
    bool released;    /* released_ms counts */
    bool start_down;
    bool press;       /* START went down while armed, and nobody took it yet */
    bool stop_pending;
    uint32_t last_sample_ms, released_ms, press_ms;
    bool begun;       /* START was up once, KNOB_RELEASE_MS after the switch-on or later: one held since before has asked for nothing */
    bool first;       /* it was up for KNOB_FIRST_MS on end, or a click came: it may count */
    uint32_t begin_ms, down_ms; /* down_ms: when START was last down, or the switch-on */
    uint8_t shut;     /* STARTs for nothing since the last one that did something, or the last click that counted */
    bool unused;      /* a START went down and nobody took it: none counts */
} knob_gate_t;

void knob_gate_init(knob_gate_t *g, uint32_t now_ms);
void knob_gate_sample(knob_gate_t *g, uint32_t now_ms, bool seated, bool start_down, bool others_down);
/* STOP for the control task: true while not seated, and once for a latched inhibit. */
bool knob_gate_take_stop(knob_gate_t *g, uint32_t now_ms);
bool knob_gate_start_permitted(knob_gate_t *g, uint32_t now_ms);
/* START for the control task: `pressed` is the debounced button; true once for each fresh press. */
bool knob_gate_take_start(knob_gate_t *g, uint32_t now_ms, bool pressed);
/* The knob was turned where the panel asked for it. If START is up and not wet, it counts again. */
void knob_gate_reuse(knob_gate_t *g);
/* START went down for nothing again and again, and not long ago: wipe it. */
bool knob_gate_wet(const knob_gate_t *g);

#ifdef __cplusplus
}
#endif

#endif
