/**
 * @file pan_bead_check.c
 * @brief Takes power away when the rim bead warms up though the pan reading does not (see header).
 */
#include "pan_bead_check.h"

#include <math.h>
#include <string.h>

void pan_bead_check_init(pan_bead_check_t *b) { memset(b, 0, sizeof *b); }

static void follow(float *v, float x, float tau_s) { *v += 0.1f / tau_s * (x - *v); }

/* The setting was raised after the doubt. The power that held the pan before, grown with the setting, may not get it there: a thin pan loses more
 * than that when hotter. So it stood under its new setting for good. While the bead agrees with the reading, and the pan stands still at the
 * limit, that power is what holds it as hot as it is now: go on from there. Slowly, for the bead is late; back to the old limit in a new doubt. */
static float raised_since(pan_bead_check_t *b, float set_c, float most)
{
    if (!b->gentle) b->doubt_set = 0.0f;
    else if (b->doubt_set <= 0.0f) b->doubt_set = set_c;
    if (!b->gentle || b->rise > PBC_FREE_K || set_c <= b->doubt_set + PBC_SET_K) {
        b->lift = 0.0f;
        b->stands = 0u;
        return most;
    }
    most = fmaxf(most, fminf(b->lift, 1.0f));
    const bool stands = b->rise <= 0.0f && b->y < set_c - 3.0f && fabsf(b->y - b->y_late) < PBC_STANDS_K && b->part > 0.8f * most;
    b->stands = stands ? b->stands + 1u : 0u;
    if (b->stands >= PBC_STANDS_S * 10u) {
        b->stands = 0u;
        b->lift = PBC_GENTLE * b->part * (set_c - 25.0f) / fmaxf(b->y - 25.0f, 50.0f);
    }
    return fmaxf(most, fminf(b->lift, 1.0f));
}

float pan_bead_check_step(pan_bead_check_t *b, float set_c, float pan_c, bool rim_valid, float rim_c, float power_part)
{
    b->rise = 0.0f;
    b->allow = 1.0f;
    b->reads_glass = b->doubt = false;
    follow(&b->part, power_part, 40.0f);
    if (!rim_valid || !isfinite(rim_c) || !isfinite(pan_c)) { /* too cold to read, or broken: that is the bead's own fault */
        b->started = false;
        b->steady = b->glass = 0u;
        return b->allow = b->gentle ? fminf(1.0f, fmaxf(PBC_BLIND * b->ref_part, PBC_BLIND_LEAST)) : 1.0f; /* cold: it has to warm up */
    }
    if (!b->started) {
        b->started = true;
        b->y = b->y_late = pan_c;
        b->rim = b->rim_slow = rim_c;
    }
    follow(&b->y, pan_c, 10.0f);
    follow(&b->y_late, pan_c, PBC_LAG_S);
    follow(&b->rim, rim_c, 10.0f);
    follow(&b->rim_slow, rim_c, 30.0f);
    if (b->learned && b->y < b->ref_y - PBC_NEW_PAN_K && b->rim < b->ref_rim) b->learned = b->settled = false;

    /* A hold. The bead may still be on its way up: expect it PBC_LAG_S of its present rate higher, and keep the lowest such value until
     * it stands still. */
    const bool near = b->y > set_c - PBC_UNDER_K && b->y < set_c + PBC_NEAR_K && b->y - b->rim > PBC_TOUCH_K;
    if (!near || fabsf(set_c - b->set_now) > PBC_SET_K) {
        b->steady = b->still = 0u;
        b->set_now = set_c;
    } else b->steady++;
    const bool moved = fabsf(set_c - b->set_c) > PBC_SET_K;
    if (b->steady >= PBC_STEADY_S * 10u && (!b->learned || !b->settled || moved)) {
        const float going_up = b->rim - b->rim_slow;
        float goes_to = b->rim + PBC_LAG_S / 20.0f * fmaxf(going_up, 0.0f);
        goes_to = fminf(goes_to, b->y - PBC_OFF_K * fmaxf(b->y - PBC_OFF_C, 0.0f));
        /* Learned before in this cook: contact cannot have become worse unseen. A cooler pan is nearer to the glass. Always from the
         * cook's first hold: from the last one, every change of the setting would allow 5 K more. */
        if (b->known) goes_to = fminf(goes_to, b->y - b->first_off + 0.25f * fmaxf(b->first_y - b->y, 0.0f) + PBC_FREE_K);
        if (!b->learned || moved || goes_to < b->ref_rim + fmaxf(b->y - b->ref_y, 0.0f)) {
            b->ref_y = b->y;
            b->ref_rim = goes_to;
            b->ref_part = b->part;
        }
        if (!b->known || (!b->anchored && b->ref_y - b->ref_rim > b->first_off)) {
            b->first_y = b->ref_y;
            b->first_off = b->ref_y - b->ref_rim;
        }
        b->learned = b->known = true;
        b->set_c = set_c;
        b->still = fabsf(going_up) < PBC_STILL_K ? b->still + 1u : 0u;
        b->settled = b->still >= PBC_STEADY_S * 10u;
        b->anchored |= b->settled;
    }
    /* No hotter than the glass: it reads the glass. Only after a hold: on the way up the other checks judge the contact. */
    b->glass = b->y - b->rim < PBC_TOUCH_K - 0.2f * fmaxf(PBC_HOT_C - b->y, 0.0f) ? b->glass + 1u : 0u;
    b->reads_glass = b->known && (b->glass >= PBC_COOL_S * 10u || (b->glass >= PBC_GLASS_S * 10u && b->rim > b->ref_rim - PBC_FOOD_K));
    if (b->reads_glass) b->gentle = true; /* a retry can take a poor contact for a good one */
    /* Once in doubt, the pan is soon under its setting and the loop asks for all it can get. A poor contact also reads late: full power
     * would take the pan far over before the reading shows it. */
    /* What holds a pan grows with how far it is over the room. Never eased with time: a poor contact learned as good would then heat on. */
    const float hotter = fmaxf(1.0f, (set_c - 25.0f) / fmaxf(b->set_c - 25.0f, 50.0f));
    float most = b->gentle ? fminf(1.0f, fmaxf(PBC_GENTLE * b->ref_part, 0.1f) * hotter) : 1.0f;
    b->allow = most;
    if (!b->learned) return most;
    /* The bead is late: after a probe has cooled the pan it still stands where the hotter pan had it. */
    b->rise = b->rim - b->ref_rim - fmaxf(fmaxf(b->y, b->y_late) - b->ref_y, 0.0f) - PBC_COIL_K * fmaxf(b->part - b->ref_part, 0.0f);
    if (b->ask_in > 0u) b->ask_in--;
    if (b->rise > PBC_FREE_K && b->ask_in == 0u) {
        b->doubt = true;
        b->ask_in = PBC_ASK_S * 10u;
    }
    if (b->rise > PBC_FREE_K) b->gentle = true;
    most = raised_since(b, set_c, most);
    if (b->rise <= 0.0f && b->steady >= PBC_STEADY_S * 10u && b->y > set_c - 3.0f) b->gentle = false;
    b->allow = fmaxf(0.0f, fminf(most, 1.0f - (b->rise - PBC_FREE_K) / PBC_BAND_K));
    return b->allow;
}
