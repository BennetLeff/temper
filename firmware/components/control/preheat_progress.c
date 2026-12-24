/**
 * @file preheat_progress.c
 * @brief Goes on past the preheat limit only with a pan that answers the heat (see header).
 */
#include "preheat_progress.h"

#include <math.h>
#include <string.h>

void preheat_progress_init(preheat_progress_t *p)
{
    memset(p, 0, sizeof *p);
    p->since_s = PP_AGAIN_S; /* the first test is due at once */
}

static void begin_test(preheat_progress_t *p)
{
    p->testing = true;
    p->test_s = 0u;
    p->bent = p->n_s = 0u;
    p->sum = 0.0f;
    /* the last 30 s, and the value now: the newest mean is 5 s old */
    p->rate = (p->pan[PP_BLOCKS - 1u] - p->pan[0]) / 30.0f;
    p->line_c = p->pan[PP_BLOCKS - 1u] + 5.0f * p->rate;
}

pp_result_t preheat_progress_step(preheat_progress_t *p, bool due, float pan_c)
{
    if (p->stopped) return PP_STOP;
    if (!isfinite(pan_c)) pan_c = p->blocks > 0u ? p->pan[PP_BLOCKS - 1u] : 0.0f;
    if (p->testing) {
        p->sum += pan_c;
        if (++p->n_s < 10u) return PP_POWER_OFF;
        const float y = p->sum / 10.0f;
        p->n_s = 0u;
        p->sum = 0.0f;
        p->test_s++;
        p->bent = y <= p->line_c - fmaxf(PP_FALL_K, PP_BEND_K - p->rate * (float)p->test_s) ? (uint8_t)(p->bent + 1u) : 0u;
        if (p->bent >= 2u) {
            preheat_progress_init(p);
            p->since_s = 0u;
            return PP_GO;
        }
        if (p->test_s < PP_TEST_S) return PP_POWER_OFF;
        p->stopped = true;
        return PP_STOP;
    }

    p->acc += pan_c;
    if (++p->n >= 100u) {
        memmove(p->pan, p->pan + 1, (PP_BLOCKS - 1u) * sizeof *p->pan);
        p->pan[PP_BLOCKS - 1u] = p->acc / 100.0f;
        if (p->blocks < PP_BLOCKS) p->blocks++;
        p->acc = 0.0f;
        p->n = 0u;
        if (p->since_s < PP_AGAIN_S) p->since_s = (uint16_t)(p->since_s + 10u);
    }
    if (due && p->since_s >= PP_AGAIN_S) {
        if (p->blocks < PP_BLOCKS) { /* no history: nothing to go by */
            p->stopped = true;
            return PP_STOP;
        }
        begin_test(p);
        return PP_POWER_OFF;
    }
    return PP_GO;
}
