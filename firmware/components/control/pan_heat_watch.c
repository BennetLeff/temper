/**
 * @file pan_heat_watch.c
 * @brief Stops heating when the pan reading does not follow the heat (see header).
 */
#include "pan_heat_watch.h"

#include <math.h>
#include <string.h>

void pan_heat_watch_init(pan_heat_watch_t *w)
{
    memset(w, 0, sizeof *w);
    w->could_be_c = NAN;
    for (uint8_t i = 0; i < PHW_BLOCKS; i++) w->rim[i] = NAN;
}

/* Rate per second over the last n blocks, and the line's value at the newest one. */
static float rate(const float *v, uint8_t n, float *end)
{
    float m = 0.0f, sxy = 0.0f, sxx = 0.0f;
    v += PHW_BLOCKS - n;
    for (uint8_t i = 0; i < n; i++) m += v[i] / (float)n;
    for (uint8_t i = 0; i < n; i++) {
        const float x = (float)i - 0.5f * (float)(n - 1u);
        sxy += x * (v[i] - m);
        sxx += x * x;
    }
    if (end != NULL) *end = m + sxy / sxx * 0.5f * (float)(n - 1u);
    return sxy / sxx;
}
static float mean(const float *v, uint8_t n)
{
    float m = 0.0f;
    for (uint8_t i = 0; i < n; i++) m += v[PHW_BLOCKS - 1u - i] / (float)n;
    return m;
}
static void push(float *v, float x)
{
    memmove(v, v + 1, (PHW_BLOCKS - 1u) * sizeof *v);
    v[PHW_BLOCKS - 1u] = x;
}

/* The bead's rate, only if it was readable all along. */
static bool rim_rate(const pan_heat_watch_t *w, float *r)
{
    for (uint8_t i = 0; i < PHW_BLOCKS; i++) if (!isfinite(w->rim[i])) return false;
    *r = rate(w->rim, PHW_BLOCKS, NULL);
    return true;
}

/* The hottest pan this bead allows, from the slowest and coolest reading in study 08 (0.5 mm under the pan) and 10 K for the
 * bead's own error. Unreadable means under 92 C; 45 s with the power off is not enough to trust that further than 150. */
static float bead_allows(const pan_heat_watch_t *w)
{
    float r;
    if (!rim_rate(w, &r)) return isfinite(w->rim[PHW_BLOCKS - 1u]) ? 999.0f : 150.0f;
    return 1.38f * (w->rim[PHW_BLOCKS - 1u] + 10.0f) - 14.6f + 99.0f * fmaxf(r, 0.0f);
}

static void proven(pan_heat_watch_t *w)
{
    const float y = w->y[PHW_BLOCKS - 1u];
    const bool bent = w->bent >= 2u; /* or only the bead's word */
    float bead;
    if (bent && w->steady_w <= 0.0f && w->round_s >= PHW_ROUND_S && fabsf(y - w->round_c) < PHW_STEADY_K_S * (float)w->round_s && rim_rate(w, &bead)) {
        /* The dips themselves keep a thin or slow pan from ever standing still before one, so each called for the next, 45 s later. */
        w->steady_w = w->round_j / (float)w->round_s;
        w->steady_c = fmaxf(y, w->line_c);
        w->steady_cold = false;
        w->steady_rim_rate = 0.0f;
        w->extra_j = -w->steady_w * (float)w->dip_s;
    }
    w->round_s = bent ? 1u : 0u;
    w->round_j = 0.0f;
    w->round_c = y;
    w->state = PHW_RUN;
    w->proof_s = 0u;
    w->could_be_c = y;
}

void pan_heat_watch_doubt(pan_heat_watch_t *w)
{
    if (w->state != PHW_RUN) return; /* a test is running: it answers this, too */
    w->steady_w = w->gain = 0.0f;
    w->round_s = 0u;
    w->could_be_c = 999.0f;
}

bool pan_heat_watch_soon(const pan_heat_watch_t *w)
{
    return w->state == PHW_RUN && w->blocks > 0u && w->could_be_c >= fmaxf(PHW_LIMIT_C, w->y[PHW_BLOCKS - 1u] + PHW_ROOM_K) - PHW_SOON_K;
}

void pan_heat_watch_no_contact(pan_heat_watch_t *w)
{
    w->back = true;
    w->round_s = 0u;
    w->back_on_s = w->back_all_s = 0u;
}

static void second(pan_heat_watch_t *w, bool may_dip)
{
    const float y = w->y[PHW_BLOCKS - 1u], p = w->p[PHW_BLOCKS - 1u];
    if (!isfinite(w->could_be_c)) w->could_be_c = y;
    if (w->round_s > 0u) {
        w->round_s = w->round_s < 1800u ? (uint16_t)(w->round_s + 1u) : 0u;
        w->round_j += p;
    }

    w->proof_s = w->steady_w > 0.0f ? (w->proof_s < PHW_OLD_S ? (uint16_t)(w->proof_s + 1u) : PHW_OLD_S) : 0u;

    if (w->state == PHW_DIP) {
        w->extra_j -= w->steady_w;
        if (p > 50.0f) return; /* the power is still going off */
        w->dip_s++;
        w->dip_total_s++;
        /* Bent away from its last 10 s, and from the last 6 s alone: a reading that stopped a moment before has a crooked line, and leaves
         * it by standing still. */
        const float off_long = y - (w->line_c + w->line_rate * (float)(w->dip_s + 1u)), off_short = y - (w->short_c + w->short_rate * (float)(w->dip_s + 1u));
        const float enough = fmaxf(PHW_BEND_K, 0.04f * (float)w->dip_s);
        w->bent_long = fabsf(off_long) >= enough ? (uint8_t)(w->bent_long + 1u) : 0u;
        w->bent = w->bent_long > 0u && off_long * off_short > 0.0f && fabsf(off_short) >= enough ? (uint8_t)(w->bent + 1u) : 0u;
        w->unsure |= w->bent_long >= 2u;
        if (w->bent >= 2u) proven(w);
        else if (w->dip_s >= PHW_DIP_S) {
            /* The unheated middle of a steel or iron pan of boiling water stays at 100 C, power or not. The bead then has to say
             * that no pan is hot. */
            const float most = bead_allows(w);
            if (w->line_c > 130.0f || most > fmaxf(w->line_c + 60.0f, 180.0f)) {
                w->state = w->unsure ? PHW_RUN : PHW_STUCK;
                if (!w->unsure) return;
                /* No proof and no fault: heat for a moment, and test again. */
                pan_heat_watch_doubt(w);
                pan_heat_watch_no_contact(w);
                return;
            }
            proven(w);
            w->could_be_c = fmaxf(w->could_be_c, most);
            w->gain = 0.0f;
        }
        return;
    }
    if (w->back) {
        w->back_on_s = p >= 200.0f ? (uint8_t)(w->back_on_s + 1u) : 0u;
        w->back_all_s = (uint8_t)(w->back_all_s + (p >= 200.0f));
        w->back = w->back_on_s < PHW_BACK_S && w->back_all_s < 2u * PHW_BACK_S;
    }
    if (w->blocks < PHW_BLOCKS) return;

    const float up = rate(w->y, 10u, NULL), p10 = mean(w->p, 10u);
    float bead = 0.0f;
    const bool bead_ok = rim_rate(w, &bead), cold_bead = !isfinite(w->rim[PHW_BLOCKS - 1u]) && y < 130.0f;
    if (cold_bead != w->steady_cold || (!bead_ok && !cold_bead) || mean(w->y, 5u) > w->steady_c + 3.0f || mean(w->y, 5u) < w->steady_c - 15.0f || bead > w->steady_rim_rate + 0.1f) w->steady_w = 0.0f;
    if (w->steady_w > 0.0f) {
        /* Energy beyond what held it steady, from minus what the dip took. Lost again: a shortfall as fast as steel loses it (270 s),
         * an excess no faster than any pan (PHW_LOSS). */
        w->extra_j += p - w->steady_w - w->extra_j * (w->extra_j > 0.0f ? PHW_LOSS_K_PER_S_K : 1.0f / 270.0f);
        w->could_be_c = w->steady_c + PHW_LIGHT_K_PER_J * fmaxf(w->extra_j, 0.0f);
    } else if (w->gain > 0.0f && up >= 0.02f && up >= 0.5f * w->gain * p10) {
        w->could_be_c += (1.5f * w->gain + 1e-4f) * p;
    } else {
        w->could_be_c += PHW_LIGHT_K_PER_J * p - PHW_LOSS_K_PER_S_K * fmaxf(w->could_be_c - 25.0f, 0.0f);
    }
    if (w->could_be_c < y) w->could_be_c = y;

    /* An old proof is renewed when the reading does not fall: a falling one may go on as it was, and a stopped one stands still. */
    const bool old = w->proof_s >= PHW_OLD_S && y > PHW_OLD_C && rate(w->y, PHW_BLOCKS, NULL) > -PHW_FLAT_K_S && up > -PHW_FLAT_K_S;
    if ((w->could_be_c >= fmaxf(PHW_LIMIT_C, y + PHW_ROOM_K) || old) && may_dip && !w->back && mean(w->p, 3u) >= 200.0f) {
        w->state = PHW_DIP;
        w->dip_s = w->bent = w->bent_long = 0u;
        w->unsure = false;
        w->dips++;
        w->line_rate = rate(w->y, 10u, &w->line_c);
        w->short_rate = rate(w->y, PHW_SHORT_S, &w->short_c);
        float end = 0.0f;
        const float flat = rate(w->y, PHW_BLOCKS, &end);
        if (fabsf(flat) < PHW_FLAT_K_S) {
            /* A reading that stops now leaves this line by 0.9 K in 45 s at most, half of what counts as a bend. */
            w->line_rate = w->short_rate = flat;
            w->line_c = w->short_c = end;
        }
        w->gain = up >= 0.02f ? up / p10 : 0.0f; /* used only if the dip proves it */
        w->steady_w = w->extra_j = 0.0f;
        if (fabsf(up) < 0.05f && (bead_ok || cold_bead)) {
            w->steady_w = mean(w->p, PHW_BLOCKS);
            w->steady_c = mean(w->y, 5u);
            w->steady_cold = cold_bead;
            w->steady_rim_rate = fmaxf(bead, 0.0f);
        }
    }
}

bool pan_heat_watch_step(pan_heat_watch_t *w, bool fresh, float pan_c, bool rim_valid, float rim_c, float power_w, bool may_dip)
{
    if (fresh && isfinite(pan_c)) {
        w->y_acc += pan_c;
        w->n_y++;
    }
    w->p_acc += power_w;
    w->n_p++;
    if (w->n_p >= 10u) {
        push(w->y, w->n_y > 0u ? w->y_acc / (float)w->n_y : w->y[PHW_BLOCKS - 1u]);
        push(w->p, w->p_acc / (float)w->n_p);
        push(w->rim, rim_valid ? rim_c : NAN);
        w->y_acc = w->p_acc = 0.0f;
        w->n_y = w->n_p = 0u;
        if (w->blocks < PHW_BLOCKS) {
            w->blocks++;
            if (w->blocks == 1u) for (uint8_t i = 0; i < PHW_BLOCKS; i++) w->y[i] = w->y[PHW_BLOCKS - 1u];
        }
        second(w, may_dip);
    }
    return w->state != PHW_RUN;
}
