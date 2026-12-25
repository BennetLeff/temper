#include "wall_current.h"
#include <math.h>
float wall_fs_hz(uint32_t requested_hz)
{
    uint32_t interval = requested_hz ? 2500000u / requested_hz : 0;
    return interval ? 250000.0f / (float)interval : WALL_FS_HZ;
}
bool wall_gap(wall_gap_t *g, uint32_t lost)
{
    if (lost != g->lost) { g->lost = lost; g->left = WALL_GAP_FRAMES; }
    if (g->left == 0) return false;
    g->left--;
    return true;
}
/* The input filter is one pole: what went in is x + tau dx/dt. The slope is taken over two sample steps, so the result is one
 * sample (124 us) late and random noise grows about six-fold (nine-fold with neighbouring samples). It must be done here and
 * not on a finished half: only the corrected current is zero at the line zero, where a half may close up to 0.8 ms late. */
void wall_sum_add(wall_sum_t *s, wall_unfilter_t *f, float mv)
{
    if (!isfinite(mv)) { s->invalid = true; f->have = 0; return; }
    if (!s->seen || mv < s->lo) s->lo = mv;
    if (!s->seen || mv > s->hi) s->hi = mv;
    s->seen = true;
    /* float here: the ESP32-S3 has no double hardware, and this runs 8000 times a second in the ADC task */
    float x0 = mv - WALL_IDLE_MV, x1 = f->x1, x2 = f->x2; /* less idle: keeps the variance clear of rounding */
    f->x2 = x1;
    f->x1 = x0;
    if (f->have < 2) { f->have++; return; }
    double d = (double)(x1 + 0.5f * WALL_FILTER_S * (f->fs_hz > 0 ? f->fs_hz : WALL_FS_HZ) * (x0 - x2));
    s->sum += d;
    s->sumsq += d * d;
    s->n++;
}
void wall_sum_merge(wall_sum_t *s, const wall_sum_t *a)
{
    s->invalid |= a->invalid;
    if (a->seen) {
        if (!s->seen || a->lo < s->lo) s->lo = a->lo;
        if (!s->seen || a->hi > s->hi) s->hi = a->hi;
        s->seen = true;
    }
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
    *rms_a = (float)(sqrt(fmax(var, 0)) / (WALL_MV_PER_A * WALL_UNFILTER_60)) * (gain_trim > 0 ? gain_trim : 1.0f);
    return WALL_OK;
}
static float floor_a(float est_ps_a, float fixed_a, float est_error) { return est_ps_a * (1 - est_error) + fixed_a; }
float wall_bound(float wall_a, bool trimmed, float est_ps_a, float fixed_a, float est_error)
{
    return fmaxf(wall_a * (1 + (trimmed ? WALL_ERROR : WALL_ERROR_RAW)), floor_a(est_ps_a, fixed_a, est_error));
}
bool wall_disagrees(float wall_a, float est_ps_a, float fixed_a, float est_error, float est_bound_a)
{
    float least = floor_a(est_ps_a, fixed_a, est_error);
    bool low = least > 2.0f && wall_a < 0.75f * least;
    /* The capacitors across the rectified line add about 1 A the estimate does not see. */
    bool high = wall_a > 4.0f && wall_a > 1.4f * est_bound_a;
    return low || high;
}
