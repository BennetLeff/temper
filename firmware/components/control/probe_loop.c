/** @file probe_loop.c  See probe_loop.h. Gains tried only on the model in test/water_pan_sim.h. */
#include "probe_loop.h"

#include <math.h>
#include <string.h>

#define KP            8.0f   /* pan degrees above target per degree the liquid is below it */
#define KI_PER_S      0.02f
#define LEAD_S        60.0f  /* aim at where the liquid will be in this time: heat already in the pan still arrives */
#define RATE_TAU_S    20.0f
#define INTEG_BAND_K  5.0f   /* integrate only this near the target: no wind-up on the way there */
#define INTEG_MIN_K  -30.0f  /* a pan sensor under solid glass reads 10 to 17 C low when holding */
#define INTEG_MAX_K  30.0f
#define HELD_TAU_S    60.0f
#define IDLE_FAR_K   10.0f   /* liquid this far below target, */
#define IDLE_HOT_K   20.0f   /* and the pan this much hotter than the probe */

void probe_loop_init(probe_loop_t *p) { memset(p, 0, sizeof *p); }

uint32_t probe_loop_used_ms(const probe_loop_t *p)
{
    const uint32_t ran = p->started ? p->last_ms - p->begun_ms : 0u;
    return p->used_ms + (ran > p->timer_ms ? ran - p->timer_ms : 0u);
}

bool probe_loop_doubt(const probe_loop_t *p, uint32_t now_ms) { return p->fell && (uint32_t)(now_ms - p->fell_ms) > PROBE_IDLE_REACHED_MS; }

probe_loop_status_t probe_loop_step(probe_loop_t *p, float target_c, bool probe_ok, float probe_c, float pan_c,
                                    float pan_min_c, float pan_max_c, uint32_t now_ms, float *pan_sp_c)
{
    probe_ok = probe_ok && isfinite(probe_c);
    if (!p->started) {
        p->started = true;
        p->last_ms = p->begun_ms = p->idle_since_ms = now_ms;
        p->pan_sp_c = pan_min_c;
        p->idle_ref_c = probe_ok ? probe_c : -INFINITY;
    }
    const float dt = fminf((float)(uint32_t)(now_ms - p->last_ms) / 1000.0f, 1.0f);
    p->last_ms = now_ms;

    if (probe_loop_used_ms(p) > PROBE_COOK_MAX_MS) {
        *pan_sp_c = NAN;
        return PROBE_LOOP_TIME_OUT;
    }
    if (probe_ok && probe_c > PROBE_TOO_HOT_C) {
        *pan_sp_c = NAN;
        return PROBE_LOOP_TOO_HOT;
    }

    const float top = fminf(pan_max_c, target_c + PROBE_PAN_OVER_C);
    if (!probe_ok) {
        if (!p->lost) {
            p->lost = true;
            p->lost_since_ms = now_ms;
        }
        const bool gone = (uint32_t)(now_ms - p->lost_since_ms) > PROBE_LOST_MS;
        *pan_sp_c = gone ? NAN : fmaxf(fminf(p->pan_sp_c, top), pan_min_c); /* a missed reading holds the last target */
        return gone ? PROBE_LOOP_LOST : PROBE_LOOP_OK;
    }
    p->lost = false;
    if (!p->has_slow) {
        p->has_slow = true;
        p->slow_c = p->was_c = probe_c;
        p->top_c = probe_c;
        p->top_ms = now_ms;
        p->stall_ms = PROBE_STALL_MAX_MS;
        p->held_sp_c = NAN;
    }
    p->slow_c += (probe_c - p->slow_c) * fminf(dt / RATE_TAU_S, 1.0f);
    const float rise_k = (probe_c - p->slow_c) / RATE_TAU_S * LEAD_S;

    const float e = target_c - probe_c;
    if (e <= PROBE_REACHED_C) p->reached = true;
    /* Where it was: the warmest reading, but never over the target. While food above a lowered target cools, that comes down with it. */
    /* A target turned down lets go of the old high; not while the probe is down, or turning it down and up would forget the fall. */
    p->was_c = p->fell ? fmaxf(p->was_c, probe_c) : fminf(fmaxf(p->was_c, probe_c), fmaxf(probe_c, target_c));
    const bool fell = probe_c < p->was_c - (p->reached ? PROBE_FELL_K : PROBE_FELL_EARLY_K);
    if (fell && !p->fell) p->fell_ms = now_ms;
    p->fell = fell;
    if (fabsf(e) < INTEG_BAND_K && !(fell && e > 0.0f)) p->integ_k = fminf(fmaxf(p->integ_k + KI_PER_S * e * dt, INTEG_MIN_K), INTEG_MAX_K);
    p->pan_sp_c = fmaxf(fminf(target_c + KP * (e - rise_k) + p->integ_k, top), pan_min_c);
    p->top_c = fminf(p->top_c, p->was_c);
    if (e <= PROBE_REACHED_C) {
        p->top_c = probe_c;
        p->top_ms = now_ms;
        p->stall_ms = PROBE_STALL_MAX_MS;
        p->stalled = false;
    } else if (probe_c >= p->top_c + PROBE_IDLE_RISE_C) {
        const uint32_t took = now_ms - p->top_ms, most = p->stall_ms + p->stall_ms / 4u; /* it may slow down, but not at one stroke */
        p->stalled = took > p->stall_ms; /* a late degree does not count: a probe in warm air gives some too */
        p->stall_ms = 3u * took < PROBE_STALL_MIN_MS ? PROBE_STALL_MIN_MS : 3u * took > most ? most : 3u * took;
        if (p->stall_ms > PROBE_STALL_MAX_MS) p->stall_ms = PROBE_STALL_MAX_MS;
        p->top_c = probe_c;
        p->top_ms = now_ms;
    }
    if ((uint32_t)(now_ms - p->top_ms) > p->stall_ms) p->stalled = true;
    if (fell || p->stalled || p->was_c >= target_c - PROBE_REACHED_C) p->pan_sp_c = fminf(p->pan_sp_c, target_c + PROBE_OVER_C);
    if (fell && isfinite(p->held_sp_c)) p->pan_sp_c = fminf(p->pan_sp_c, fmaxf(p->held_sp_c, target_c));
    else p->held_sp_c = isfinite(p->held_sp_c) ? p->held_sp_c + (p->pan_sp_c - p->held_sp_c) * fminf(dt / HELD_TAU_S, 1.0f) : p->pan_sp_c;
    *pan_sp_c = p->pan_sp_c;

    /* The probe has stopped rising short of the target. Far off beside a hot pan: it is not in the food. Otherwise this
     * is as warm as it gets (water boils lower here, or the probe reads low), and the timer may start. */
    if (fell && probe_c < p->idle_ref_c) p->idle_ref_c = probe_c; /* a fall does not start the time over: only a rise from its lowest does */
    if (e <= PROBE_REACHED_C || probe_c >= p->idle_ref_c + PROBE_IDLE_RISE_C || probe_c < p->idle_ref_c - PROBE_IDLE_RISE_C) {
        p->idle_since_ms = now_ms;
        p->idle_ref_c = probe_c;
    } else if ((uint32_t)(now_ms - p->idle_since_ms) > (p->reached ? PROBE_IDLE_REACHED_MS : PROBE_IDLE_MS)) {
        if (e > IDLE_FAR_K && pan_c > probe_c + IDLE_HOT_K) {
            *pan_sp_c = NAN;
            return PROBE_LOOP_NOT_IN_FOOD;
        }
        if (e <= IDLE_FAR_K) p->reached = true;
    }
    return PROBE_LOOP_OK;
}
