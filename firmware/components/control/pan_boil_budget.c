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

/* Not known what is in the pan now: the count starts over, with little water */
static void unknown(pan_boil_budget_t *b)
{
    b->a_k_per_j = 0.0f;
    b->boil_j = 0.0f;
    b->climb = false;
}

/* A gain so high may be the pan's own: then it does not say how little water there is. Set over the boil it mostly is a pan to fry in. */
static bool known(const pan_boil_budget_t *b) { return b->a_k_per_j > 0.0f && (b->over || b->a_k_per_j < 1.0f / BOIL_LIGHT_J_K); }

/* The most water there can be, as the J/K that warm it */
static float water_j_k(const pan_boil_budget_t *b)
{
    if (!known(b)) return BOIL_FEW_J_K;
    const float all_j_k = 1.0f / b->a_k_per_j; /* pan and water */
    return fmaxf(all_j_k - BOIL_PAN_J_K, 0.5f * all_j_k);
}

/* Of the heat that boils it all away; not known: the limit holds from the first moment of the boil */
static float part(const pan_boil_budget_t *b)
{
    if (!b->boils || b->fry) return 0.0f;
    return (known(b) ? 0.0f : BOIL_PART) + b->boil_j / (BOIL_K * water_j_k(b));
}

void pan_boil_budget_start(pan_boil_budget_t *b, float pan_c)
{
    const float p = pan_c < BOIL_BACK_C ? 0.0f : part(b); /* without a reading: as at the boil */
    const bool spent = p > 0.0f && (b->spent || p >= BOIL_PART);
    pan_boil_budget_init(b);
    b->spent = spent;
    b->boils = p > 0.0f;
    b->boil_j = fmaxf(p - BOIL_PART, 0.0f) * BOIL_K * BOIL_FEW_J_K;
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
    if (!b->low) return;
    unknown(b);
    b->spent = true;
    b->short_s = 0.0f;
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
    b->over = setpoint_c > BOIL_HI_C;
    b->fry = b->hot && b->over;
    b->rise_j += j;
    b->rise_s += dt_s;
    b->high_s += dt_s;
    b->off_j += j;
    b->off_s += dt_s;
    if (b->off_s >= BOIL_OFF_S) {
        if (b->off_j < BOIL_OFF_W * b->off_s && pan_c < BOIL_BACK_C) {
            b->boils = b->spent = false;
            unknown(b);
        }
        b->off_j = b->off_s = 0.0f;
    }
    if (b->boils) b->boil_j += j;
    if (!isfinite(pan_c)) return limit(b, dt_s, pan_c, power_w, most_w);

    if (pan_c >= BOIL_LO_C) {
        rise_from(b, pan_c);
        if (pan_c > BOIL_HI_C) {
            b->dry = b->boils && !b->fry && (b->spent || b->boil_j >= BOIL_DRY * BOIL_K * water_j_k(b));
            b->boils = b->spent = false;
            b->boil_j = b->dry ? BOIL_K * BOIL_FEW_J_K : b->dried ? b->boil_j : 0.0f; /* once dry, it comes back to the boil as good as dry, until something cold says otherwise */
            b->dried |= b->dry;
            if (b->dry || pan_c > BOIL_HOT_C) {
                b->a_k_per_j = 0.0f;
                b->climb = false;
            }
            b->hot |= pan_c > BOIL_HOT_C;
        } else {
            b->boils = true;
        }
    } else {
        if (pan_c < BOIL_NEW_C && setpoint_c <= BOIL_HI_C) b->hot = false;
        if (!isfinite(b->from_c) || pan_c < b->from_c) rise_from(b, pan_c);
        const bool slow = b->rise_s > BOIL_RISE_S; /* a big pot at low heat: count only what is left of the heat after the most it can lose */
        const float net_j = b->rise_j - (slow ? BOIL_LOSS_W * b->rise_s : 0.0f);
        if (slow && (pan_c < b->from_c + BOIL_SLOW_K || net_j <= 0.0f)) {
            rise_from(b, pan_c);
        } else if ((slow || pan_c >= b->from_c + BOIL_RISE_K) && net_j > 0.0f) {
            const float a = (pan_c - b->from_c) / net_j;
            if (!b->hot && b->rise_j >= BOIL_RISE_W * b->rise_s && (!b->climb || a > b->a_k_per_j)) {
                b->a_k_per_j = a;
                b->climb = true;
            }
            rise_from(b, pan_c);
        }
    }
    if (b->high_c - pan_c >= BOIL_FAST_K) {
        b->climb = b->spent = b->dried = false; /* more in the pan now */
        b->boil_j = fmaxf(0.0f, b->boil_j - BOIL_BACK_K * (b->high_c - pan_c) * (known(b) ? 1.0f / b->a_k_per_j : BOIL_FEW_J_K));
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
