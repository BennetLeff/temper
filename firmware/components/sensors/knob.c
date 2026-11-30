/* Magnetic knob interpretation (zapote/ui-board DECISIONS U24, U25). See knob.h; tests:
 * firmware/test/test_knob.c. */
#include "knob.h"

#include <math.h>
#include <string.h>

#define RAD2DEG 57.29577951f

const char *knob_state_name(knob_state_t s)
{
    switch (s) {
    case KNOB_ABSENT: return "absent";
    case KNOB_ACQUIRING: return "acquiring";
    case KNOB_PRESENT: return "present";
    default: return "?";
    }
}

/* (-180, 180] */
static float wrap180(float d)
{
    while (d > 180.0f) d -= 360.0f;
    while (d <= -180.0f) d += 360.0f;
    return d;
}

void knob_init(knob_t *k, uint32_t now_ms)
{
    memset(k, 0, sizeof *k);
    k->state = KNOB_ABSENT;
    k->last_valid_ms = now_ms;
    k->last_sample_ms = now_ms;
}

static void set_state(knob_t *k, knob_state_t s, knob_out_t *out)
{
    if (k->state != s) out->state_changed = true;
    k->state = s;
    if (s != KNOB_PRESENT) k->pushed = false;
}

void knob_update(knob_t *k, uint32_t now_ms, bool valid, float x_mt, float y_mt, float z_mt, knob_out_t *out)
{
    memset(out, 0, sizeof *out);
    out->angle_deg = NAN;
    out->b_mt = NAN;

    if (!valid) {
        /* This sample inhibits (no steps). An interrupted acquisition starts over; a seated knob with no
         * valid set for KNOB_LOST_MS is absent. */
        if (k->state == KNOB_ACQUIRING) set_state(k, KNOB_ABSENT, out);
        else if (k->state == KNOB_PRESENT && (uint32_t)(now_ms - k->last_valid_ms) >= KNOB_LOST_MS)
            set_state(k, KNOB_ABSENT, out);
        goto done;
    }

    float b = sqrtf(x_mt * x_mt + y_mt * y_mt + z_mt * z_mt);
    float a = atan2f(y_mt, x_mt) * RAD2DEG;
    out->b_mt = b;
    out->angle_deg = a;
    uint32_t dt = now_ms - k->last_sample_ms;
    k->last_sample_ms = now_ms;

    if (b < KNOB_REMOVAL_MT) { /* lifted (U25): absent at once */
        set_state(k, KNOB_ABSENT, out);
        goto done;
    }
    k->last_valid_ms = now_ms;

    switch (k->state) {
    case KNOB_ABSENT:
        set_state(k, KNOB_ACQUIRING, out);
        k->run_start_ms = now_ms;
        k->run_b0 = b;
        break;
    case KNOB_ACQUIRING:
        if (fabsf(b - k->run_b0) > KNOB_ACQ_STABLE_FRAC * k->run_b0) {
            k->run_start_ms = now_ms; /* not stable yet: the window starts again here */
            k->run_b0 = b;
        } else if ((uint32_t)(now_ms - k->run_start_ms) >= KNOB_ACQUIRE_MS) {
            set_state(k, KNOB_PRESENT, out);
            k->ref_deg = a; /* fresh reference: no step burst from a turn while absent */
            k->last_deg = a;
            k->baseline_mt = b;
            k->pushed = false;
        }
        break;
    case KNOB_PRESENT: {
        float jump = wrap180(a - k->last_deg);
        k->last_deg = a;
        if (fabsf(jump) > KNOB_MAX_JUMP_DEG) {
            k->ref_deg = a;
            k->n_rereference++;
        } else {
            int raw = 0;
            float d = wrap180(a - k->ref_deg);
            while (d >= KNOB_STEP_DEG + KNOB_HYST_DEG) {
                raw++;
                k->ref_deg = wrap180(k->ref_deg + KNOB_STEP_DEG);
                d = wrap180(a - k->ref_deg);
            }
            while (d <= -(KNOB_STEP_DEG + KNOB_HYST_DEG)) {
                raw--;
                k->ref_deg = wrap180(k->ref_deg - KNOB_STEP_DEG);
                d = wrap180(a - k->ref_deg);
            }
            out->steps = KNOB_CW_SIGN * raw;
        }
        /* Push: relative rise over a slow baseline that is frozen while pushed. */
        if (!k->pushed && b > k->baseline_mt * (1.0f + KNOB_PUSH_RISE)) {
            k->pushed = true;
            k->n_pushes++;
            out->push_edge = true;
        } else if (k->pushed && b < k->baseline_mt * (1.0f + KNOB_PUSH_RELEASE)) {
            k->pushed = false;
        }
        if (!k->pushed) {
            float alpha = (float)(dt < KNOB_BASELINE_TAU_MS ? dt : KNOB_BASELINE_TAU_MS) / (float)KNOB_BASELINE_TAU_MS;
            k->baseline_mt += alpha * (b - k->baseline_mt);
        }
        break;
    }
    default:
        break;
    }

done:
    out->state = k->state;
    out->pushed = k->pushed;
}
