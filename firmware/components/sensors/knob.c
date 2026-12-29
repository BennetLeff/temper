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

    uint32_t dt = now_ms - k->last_sample_ms;
    k->last_sample_ms = now_ms;
    /* No sample for KNOB_LOST_MS (a stalled poll): whatever comes next starts from absent. */
    if (dt >= KNOB_LOST_MS) set_state(k, KNOB_ABSENT, out);

    if (!valid) { /* SPEC line 50: an invalid sample inhibits at that sample; acquisition starts over */
        set_state(k, KNOB_ABSENT, out);
        goto done;
    }

    float b = sqrtf(x_mt * x_mt + y_mt * y_mt + z_mt * z_mt);
    float a = atan2f(y_mt, x_mt) * RAD2DEG;
    out->b_mt = b;
    out->angle_deg = a;

    if (b < KNOB_REMOVAL_MT) { /* lifted (U25): absent at once */
        set_state(k, KNOB_ABSENT, out);
        goto done;
    }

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

/* ---------------------------------------------------------------- heating interlock */
void knob_gate_init(knob_gate_t *g, uint32_t now_ms)
{
    memset(g, 0, sizeof *g); /* boot: not seated, not armed, no STOP of its own */
    g->last_sample_ms = now_ms;
}

static void gate_unseat(knob_gate_t *g)
{
    if (g->seated) g->stop_pending = true;
    g->seated = g->armed = g->released = g->press = false;
}

/* Missing samples: seated only while the UI task keeps reporting it. True if this call unseated it. */
static bool gate_refresh(knob_gate_t *g, uint32_t now_ms)
{
    if (!g->seated || (uint32_t)(now_ms - g->last_sample_ms) < KNOB_LOST_MS) return false;
    gate_unseat(g);
    return true;
}

/* Every START that goes down, with the knob on or off. */
static void gate_wet(knob_gate_t *g, uint32_t now_ms, bool seated, bool went_down, bool down)
{
    if (went_down) {
        if (g->n_shut > 0u) g->unused[0] = !g->taken;
        unsigned any = 0, unused = 0;
        for (unsigned i = 0; i < g->n_shut; i++) {
            if ((uint32_t)(now_ms - g->shut_ms[i]) > KNOB_WET_WINDOW_MS) continue;
            any++;
            unused += g->unused[i];
        }
        g->wet = g->wet || any >= KNOB_WET_ANY || unused >= KNOB_WET_UNUSED;
        for (unsigned i = KNOB_WET_ANY - 1u; i > 0u; i--) { g->shut_ms[i] = g->shut_ms[i - 1u]; g->unused[i] = g->unused[i - 1u]; }
        g->shut_ms[0] = now_ms;
        g->unused[0] = false;
        g->taken = !seated; /* pressed without the knob: the panel asks for it, and that is no sign of water */
        if (g->n_shut < KNOB_WET_ANY) g->n_shut++;
    }
    if (down) g->up_ms = now_ms;
    else if ((uint32_t)(now_ms - g->up_ms) >= KNOB_WET_QUIET_MS && g->wet) {
        g->wet = false;
        g->n_shut = 0u;
    }
}

void knob_gate_sample(knob_gate_t *g, uint32_t now_ms, bool seated, bool start_down, bool others_down)
{
    bool stalled = gate_refresh(g, now_ms);
    const bool went_down = start_down && !g->start_down;
    g->start_down = start_down;
    g->last_sample_ms = now_ms;
    gate_wet(g, now_ms, seated, went_down, start_down);
    /* The sample that ends a stall does not re-seat (knob.c restarts its 200 ms there too). */
    if (!seated || stalled) {
        gate_unseat(g);
        return;
    }
    g->seated = true;
    if (!start_down && !others_down) {
        if (!g->released) g->released_ms = now_ms;
        g->released = true;
        g->press = false;
        if ((uint32_t)(now_ms - g->released_ms) >= KNOB_RELEASE_MS) g->armed = true;
        return;
    }
    if (went_down && g->armed && !g->wet) {
        g->press = true;
        g->press_ms = now_ms;
    }
    if (others_down) g->press = false;
    g->armed = g->released = false; /* one press, one start: the next needs its own release */
}

bool knob_gate_take_stop(knob_gate_t *g, uint32_t now_ms)
{
    (void)gate_refresh(g, now_ms);
    bool stop = !g->seated || g->stop_pending;
    g->stop_pending = false;
    return stop;
}

bool knob_gate_start_permitted(knob_gate_t *g, uint32_t now_ms)
{
    (void)gate_refresh(g, now_ms);
    return g->seated && g->press && (uint32_t)(now_ms - g->press_ms) <= KNOB_PRESS_MS;
}

bool knob_gate_take_start(knob_gate_t *g, uint32_t now_ms, bool pressed)
{
    if (!pressed || !knob_gate_start_permitted(g, now_ms)) return false;
    g->stop_pending = false;
    g->press = false;
    g->taken = true;
    return true;
}
