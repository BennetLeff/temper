#include "pan_boil_budget.h"
#include <math.h>

static void rise_from(pan_boil_budget_t *b, float c)
{
    b->from_c = c;
    b->rise_j = b->rise_s = 0.0f;
}

void pan_boil_budget_init(pan_boil_budget_t *b)
{
    *b = (pan_boil_budget_t){0};
    b->from_c = NAN;
}

void pan_boil_budget_start(pan_boil_budget_t *b, float pan_c)
{
    const float a = !b->hot && pan_c >= BOIL_BACK_C ? b->a_k_per_j : 0.0f;
    pan_boil_budget_init(b);
    b->a_k_per_j = a;
}

static void end(pan_boil_budget_t *b)
{
    b->boils = false;
    b->boil_j = 0.0f;
}

/* Of the heat that boils away the most water there can be */
static float part(const pan_boil_budget_t *b)
{
    if (!b->boils || b->a_k_per_j <= 0.0f) return 0.0f;
    const float all_j_k = 1.0f / b->a_k_per_j; /* pan and water */
    return b->boil_j / (BOIL_K * fmaxf(all_j_k - BOIL_PAN_J_K, 0.5f * all_j_k));
}

static float most(const pan_boil_budget_t *b, float pan_c, float most_w)
{
    const float p = part(b);
    if (p < BOIL_PART) return most_w;
    const float f = pan_c < BOIL_BACK_C ? 0.0f : fminf((p - BOIL_PART) / (BOIL_END - BOIL_PART), 1.0f); /* off the boil it must come back */
    return fminf(most_w, BOIL_CAP_W - f * (BOIL_CAP_W - BOIL_END_W));
}

void pan_boil_budget_again(pan_boil_budget_t *b)
{
    if (part(b) < BOIL_PART) return;
    b->boil_j = b->short_s = 0.0f;
    b->low = false;
}

static float limit(pan_boil_budget_t *b, float dt_s, float pan_c, float power_w, float most_w)
{
    const float p = part(b), w = most(b, pan_c, most_w);
    if (p < BOIL_PART) {
        b->short_s = 0.0f;
        b->low = false;
    } else if (p >= BOIL_LOW && b->cap_w > 0.0f && power_w >= 0.85f * b->cap_w) { /* the stage's steps and its meter */
        b->short_s += dt_s;
        b->low |= b->short_s >= BOIL_LOW_S;
    }
    b->cap_w = p < BOIL_PART ? 0.0f : w;
    return w;
}

float pan_boil_budget_step(pan_boil_budget_t *b, float dt_s, float setpoint_c, float pan_c, float power_w, float most_w)
{
    const float j = isfinite(power_w) ? fmaxf(power_w, 0.0f) * dt_s : 0.0f;
    b->dry = false;
    b->rise_j += j;
    b->rise_s += dt_s;
    b->high_s += dt_s;
    b->off_j += j;
    b->off_s += dt_s;
    if (b->off_s >= BOIL_OFF_S) {
        if (b->off_j < BOIL_OFF_W * b->off_s && pan_c < BOIL_BACK_C) end(b);
        b->off_j = b->off_s = 0.0f;
    }
    if (b->boils) b->boil_j += j;
    if (!isfinite(pan_c)) return limit(b, dt_s, pan_c, power_w, most_w);

    if (pan_c >= BOIL_LO_C) {
        rise_from(b, pan_c);
        if (pan_c > BOIL_HI_C) {
            b->dry = part(b) >= BOIL_DRY;
            end(b);
            if (pan_c > BOIL_HOT_C) {
                b->hot = true;
                b->a_k_per_j = 0.0f;
                b->climb = false;
            }
        } else {
            b->boils = true;
        }
    } else {
        if (pan_c < BOIL_NEW_C && setpoint_c <= BOIL_HI_C) b->hot = false;
        if (!isfinite(b->from_c) || pan_c < b->from_c || b->rise_s > BOIL_RISE_S) rise_from(b, pan_c);
        if (pan_c >= b->from_c + BOIL_RISE_K && b->rise_j > 0.0f) {
            const float a = (pan_c - b->from_c) / b->rise_j;
            if (!b->hot && b->rise_j >= BOIL_RISE_W * b->rise_s && (!b->climb || a > b->a_k_per_j)) {
                b->a_k_per_j = a;
                b->climb = true;
            }
            rise_from(b, pan_c);
        }
    }
    if (b->high_c - pan_c >= BOIL_FAST_K) {
        b->climb = false; /* more in the pan now */
        if (b->a_k_per_j > 0.0f) b->boil_j = fmaxf(0.0f, b->boil_j - BOIL_BACK_K * (b->high_c - pan_c) / b->a_k_per_j);
        b->high_c = pan_c;
        b->high_s = 0.0f;
        rise_from(b, pan_c);
    }
    if (b->high_s >= BOIL_FAST_S || pan_c >= b->high_c) {
        b->high_c = pan_c;
        b->high_s = 0.0f;
    }
    return limit(b, dt_s, pan_c, power_w, most_w);
}
