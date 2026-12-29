/** @file slow_burst.c  See slow_burst.h. */
#include "slow_burst.h"

#include <math.h>

void slow_burst_init(slow_burst_t *b) { *b = (slow_burst_t){.off_s = SLOW_BURST_OFF_S, .owed_j = SLOW_BURST_J}; }

void slow_burst_cut(slow_burst_t *b)
{
    if (b->on) b->off_s = 0.0f;
    b->on = false;
    b->owed_j = 0.0f;
}

void slow_burst_follow(slow_burst_t *b, float ask_w)
{
    if (ask_w > 0.0f) *b = (slow_burst_t){.on = true};
    else slow_burst_cut(b);
}

float slow_burst_step(slow_burst_t *b, float dt_s, float ask_w, float most_w, float drew_w)
{
    if (!(ask_w > 0.0f)) ask_w = 0.0f;
    if (!(most_w > 0.0f)) { /* a NAN too */
        slow_burst_cut(b);
        b->off_s += dt_s;
        return 0.0f;
    }
    ask_w = fminf(ask_w, most_w);
    if (b->on) b->owed_j -= dt_s * (isfinite(drew_w) ? fmaxf(drew_w, SLOW_BURST_READ_W) : SLOW_BURST_LEAST_W);
    else b->off_s += dt_s;
    b->owed_j = fminf(b->owed_j + dt_s * ask_w, SLOW_BURST_J);
    if (b->on && ask_w >= SLOW_BURST_LEAST_W) b->owed_j = fmaxf(b->owed_j, 0.0f); /* the stage follows: nothing to pay back */
    if (!b->on) {
        b->on = b->off_s >= SLOW_BURST_OFF_S - 1e-3f && (ask_w >= SLOW_BURST_LEAST_W || b->owed_j >= SLOW_BURST_J - 1e-3f);
    } else if (b->owed_j <= -SLOW_BURST_J) {
        b->on = false;
        b->off_s = 0.0f;
    }
    return b->on ? fmaxf(ask_w, fminf(SLOW_BURST_LEAST_W, most_w)) : 0.0f;
}
