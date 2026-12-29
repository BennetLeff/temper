/**
 * @file pan_supervisor.c
 * @brief C1 runaway supervision (see header).
 */

#include "pan_supervisor.h"

#include <math.h>
#include <stddef.h>
#include <string.h>

#define NOT_SETTLED 1.0e6f
#define LONG_AGO_S  1.0e6f

void psup_default_params(psup_params_t *p)
{
    if (p == NULL) {
        return;
    }
    p->rate_block_ms = 1000u;
    p->rate_max_k_per_s = 15.0f;
    p->rate_blocks_required = 5u;
    p->dt_s = 0.1f;
    p->margin_k = 10.0f;
    p->settle_s = 0.3f;
    p->disobey_current_a = 0.5f;
    p->disobey_hold_s = 0.5f;
    p->disobey_excess_a = 2.5f;
    p->cmd_v_min = 100.0f;
    p->rise_hold_s = 20.0f;
    p->rise_window_s = 5.0f;
    p->rise_min_k = 2.0f;
    p->regain_s = 10.0f;
    p->regood_s = 30.0f;
}

bool psup_init(psup_t *s, const psup_params_t *p)
{
    if (s == NULL || p == NULL || p->rate_block_ms == 0u || p->rate_blocks_required == 0u ||
        !(p->dt_s > 0.0f) || !(p->rise_window_s >= 1.0f) || !(p->cmd_v_min > 0.0f) ||
        p->settle_s / p->dt_s > 8.0f ||
        (uint32_t)p->rise_window_s + 1u > PSUP_MAX_BLOCKS) {
        return false;
    }
    memset(s, 0, sizeof(*s));
    s->p = *p;
    s->low_c = NOT_SETTLED;
    s->since_lost_s = LONG_AGO_S;
    return true;
}

void psup_rate_reset(psup_t *s)
{
    memset(&s->rate, 0, sizeof(s->rate));
}

void psup_r2_reset(psup_t *s)
{
    s->latched = PSUP_OK;
    s->zero_cmd_s = 0.0f;
    s->disobey_s = 0.0f;
    s->p_hist_n = 0u;
    s->blk_acc = 0.0f;
    s->blk_n = 0u;
    s->blk_head = 0u;
    s->blk_count = 0u;
    s->over_s = 0.0f;
    s->low_c = NOT_SETTLED;
    s->since_lost_s = LONG_AGO_S;
    s->regaining = s->again = s->fell = false;
}

bool psup_rate_sample(psup_t *s, float t_raw_c, uint32_t now_ms)
{
    psup_rate_t *r = &s->rate;
    if (!isfinite(t_raw_c)) {
        return false;   /* the absolute check owns non-finite readings */
    }
    if (!r->r1_have_block) {
        r->r1_have_block = true;
        r->r1_block_start_ms = now_ms;
        r->r1_sum = 0.0;
        r->r1_n = 0u;
    }
    r->r1_sum += (double)t_raw_c;
    r->r1_n++;
    const uint32_t age = now_ms - r->r1_block_start_ms;
    if (age < s->p.rate_block_ms) {
        return false;
    }
    const float mean = (float)(r->r1_sum / (double)r->r1_n);
    const float block_s = (float)age / 1000.0f;
    bool trip = false;
    if (r->r1_have_prev) {
        r->r1_last_rise = (mean - r->r1_prev_mean) / block_s;
        if (r->r1_last_rise > s->p.rate_max_k_per_s) {
            if (r->r1_count < 255u) {
                r->r1_count++;
            }
        } else {
            r->r1_count = 0u;
        }
        trip = r->r1_count >= s->p.rate_blocks_required;
    }
    r->r1_prev_mean = mean;
    r->r1_have_prev = true;
    r->r1_block_start_ms = now_ms;
    r->r1_sum = 0.0;
    r->r1_n = 0u;
    return trip;
}

/* 2b while the reading comes back to the pan, on 1 s means. A jump dies away by a third or more each second; a stage that is on does not.
 * The estimate rings after a jump: far over the reading for 3 s, then under it, and over it again by up to 5 K at 7 to 10 s. */
static void step_regaining(psup_t *s, const psup_input_t *in, float now_b, float rise_k)
{
    const psup_params_t *p = &s->p;
    const float b1 = s->blk[(s->blk_head + PSUP_MAX_BLOCKS - 2u) % PSUP_MAX_BLOCKS];
    const float b2 = s->blk[(s->blk_head + PSUP_MAX_BLOCKS - 3u) % PSUP_MAX_BLOCKS];
    const float b3 = s->blk[(s->blk_head + PSUP_MAX_BLOCKS - 4u) % PSUP_MAX_BLOCKS];
    const float d1 = now_b - b1, d2 = b1 - b2;
    const bool may_latch = s->latched == PSUP_OK && s->zero_cmd_s >= p->rise_hold_s;
    if (may_latch && s->over_s >= 3.0f && s->over_s < (s->again ? 0.7f : 1.0f) * p->regain_s && d1 >= 0.6f && d2 >= 0.6f && d1 >= 0.75f * d2 && rise_k >= p->rise_min_k) {
        s->latched = PSUP_LATCH_RISING;
        return;
    }
    if (s->low_c >= NOT_SETTLED && s->over_s < p->regain_s && (s->again || s->over_s < 2.0f || fabsf(d1) >= 0.5f)) return;
    /* Settled: with no command it can only fall. Any rise from its lowest, however slow, is heat nobody asked for, */
    s->low_c = fminf(s->low_c, now_b);
    if (now_b < s->low_c + p->rise_min_k) return;
    /* unless it was over the target all along (a lowered setting) and the pan is put back only now: that comes at once. Wait again, one time. */
    if (in->contact_lost && !s->again && now_b - fminf(b1, fminf(b2, b3)) >= p->rise_min_k) {
        s->again = true;
        s->over_s = 0.0f;
        s->low_c = NOT_SETTLED;
    } else if (may_latch) {
        s->latched = PSUP_LATCH_RISING;
    }
}

void psup_step(psup_t *s, const psup_input_t *in, psup_output_t *out)
{
    const psup_params_t *p = &s->p;
    memset(out, 0, sizeof(*out));

    float t_hi = in->t_hat_c;
    if (isfinite(in->t_raw_c) && (!isfinite(t_hi) || in->t_raw_c > t_hi)) {
        t_hi = in->t_raw_c;
    }
    const bool over = isfinite(t_hi) && t_hi > in->setpoint_c + p->margin_k;
    out->force_zero = over;
    /* A sensor that finds the pan again jumps from the glass's temperature to the pan's, at power 0 for long: a rise, but one that is
     * over in seconds. A stage that is on keeps it rising. */
    s->since_lost_s = in->contact_lost ? 0.0f : s->since_lost_s + p->dt_s;
    if (s->since_lost_s >= p->regood_s) {
        s->waited_s = 0.0f;
        s->fell = false;
    } else if (s->waited_s > 0.0f || (over && s->regaining)) s->waited_s += p->dt_s; /* also under the target */
    if (!over) {
        s->over_s = 0.0f;
        s->low_c = NOT_SETTLED;
        s->again = false;
        s->regaining = s->since_lost_s < p->regain_s;
        s->fell = s->waited_s > 0.0f;
    } else {
        s->over_s += p->dt_s;
    }
    const float p_eff = over ? 0.0f : in->p_cmd_w;

    if (p_eff <= 0.0f) {
        s->zero_cmd_s += p->dt_s;
    } else {
        s->zero_cmd_s = 0.0f;
    }

    /* 2a: the power stage is not obeying. The expected current allows for the
     * largest command of the last settle_s (the stage follows a step down
     * within a period). */
    const uint8_t n_hist = (uint8_t)lroundf(p->settle_s / p->dt_s) + 1u;
    for (uint8_t i = (uint8_t)(n_hist - 1u); i > 0u; i--) {
        s->p_hist[i] = s->p_hist[i - 1u];
    }
    s->p_hist[0] = p_eff;
    if (s->p_hist_n < n_hist) {
        s->p_hist_n++;
    }
    float p_recent = 0.0f;
    for (uint8_t i = 0u; i < s->p_hist_n; i++) {
        p_recent = s->p_hist[i] > p_recent ? s->p_hist[i] : p_recent;
    }
    const bool zero_disobey = s->zero_cmd_s >= p->settle_s && in->bus_current_a > p->disobey_current_a;
    const bool excess = s->p_hist_n >= n_hist &&
                        in->bus_current_a > p_recent / p->cmd_v_min + p->disobey_excess_a;
    if (in->current_valid && (zero_disobey || excess)) {
        s->disobey_s += p->dt_s;
    } else {
        s->disobey_s = 0.0f;
    }
    if (s->latched == PSUP_OK && s->disobey_s >= p->disobey_hold_s) {
        s->latched = PSUP_LATCH_DISOBEY;
    }

    /* 2b: 1 s block means of the high reading, rise over the window. */
    if (isfinite(t_hi)) {
        s->blk_acc += t_hi;
        s->blk_n++;
    }
    const uint16_t per_block = (uint16_t)lroundf(1.0f / p->dt_s);
    if (s->blk_n >= per_block) {
        s->blk[s->blk_head] = s->blk_acc / (float)s->blk_n;
        s->blk_head = (uint16_t)((s->blk_head + 1u) % PSUP_MAX_BLOCKS);
        if (s->blk_count < PSUP_MAX_BLOCKS) {
            s->blk_count++;
        }
        s->blk_acc = 0.0f;
        s->blk_n = 0u;
    }
    const uint16_t w = (uint16_t)p->rise_window_s;
    if (s->blk_count > w) {
        const float now_b = s->blk[(s->blk_head + PSUP_MAX_BLOCKS - 1u) % PSUP_MAX_BLOCKS];
        const float old_b = s->blk[(s->blk_head + PSUP_MAX_BLOCKS - 1u - w) % PSUP_MAX_BLOCKS];
        out->rise_k = now_b - old_b;
        /* One wait for one loss of contact: contact that flickers takes the reading under the target and over it again, each time to wait anew. */
        const bool waits = s->regaining && !(s->fell && s->waited_s >= p->regain_s);
        if (s->latched == PSUP_OK && over && s->zero_cmd_s >= p->rise_hold_s && out->rise_k >= p->rise_min_k && !waits) {
            s->latched = PSUP_LATCH_RISING;
        }
        if (over && s->regaining) step_regaining(s, in, now_b, out->rise_k);
    }
    out->latch = s->latched;
}
