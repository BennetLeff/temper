#include "wall_current.h"
#include <math.h>
void wall_sum_add(wall_sum_t *s, float mv)
{
    if (!isfinite(mv)) { s->invalid = true; return; }
    if (s->n == 0 || mv < s->lo) s->lo = mv;
    if (s->n == 0 || mv > s->hi) s->hi = mv;
    double d = (double)mv - WALL_IDLE_MV; /* keeps the variance clear of rounding */
    s->sum += d;
    s->sumsq += d * d;
    s->n++;
}
void wall_sum_merge(wall_sum_t *s, const wall_sum_t *a)
{
    s->invalid |= a->invalid;
    if (a->n == 0) return;
    if (s->n == 0 || a->lo < s->lo) s->lo = a->lo;
    if (s->n == 0 || a->hi > s->hi) s->hi = a->hi;
    s->sum += a->sum;
    s->sumsq += a->sumsq;
    s->n += a->n;
}
static bool usable(const wall_sum_t *s) { return !s->invalid && s->n >= WALL_MIN_SAMPLES; }
wall_state_t wall_close(wall_t *w, const wall_sum_t *half, float gain_trim, float *rms_a)
{
    wall_sum_t both = w->last;
    bool ok = usable(&w->last) && usable(half);
    w->last = *half;
    *rms_a = NAN;
    if (!ok) {
        w->n_avg = 0;
        return WALL_NO_DATA;
    }
    wall_sum_merge(&both, half);
    w->n_avg = w->n_avg > 0 ? w->n_avg + (both.n - w->n_avg) / 16 : both.n;
    double mean = both.sum / both.n, var = (both.sumsq - mean * mean * both.n) / w->n_avg;
    if (fabs(mean) > WALL_IDLE_TOL_MV) return WALL_UNPLUGGED;
    if (both.lo < WALL_LOW_MV || both.hi > WALL_HIGH_MV) return WALL_CLIPPED;
    *rms_a = (float)(sqrt(fmax(var, 0)) / WALL_MV_PER_A) * (gain_trim > 0 ? gain_trim : 1.0f);
    return WALL_OK;
}
static float floor_a(float est_ps_a, float fixed_a, float est_error) { return est_ps_a * (1 - est_error) + fixed_a; }
float wall_bound(float wall_a, float est_ps_a, float fixed_a, float est_error)
{
    return fmaxf(wall_a * (1 + WALL_ERROR), floor_a(est_ps_a, fixed_a, est_error));
}
bool wall_disagrees(float wall_a, float est_ps_a, float fixed_a, float est_error, float est_bound_a)
{
    float least = floor_a(est_ps_a, fixed_a, est_error);
    bool low = least > 2.0f && wall_a < 0.75f * least;
    /* The capacitors across the rectified line add about 1 A the estimate does not see. */
    bool high = wall_a > 4.0f && wall_a > 1.4f * est_bound_a;
    return low || high;
}
