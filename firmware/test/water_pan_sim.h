/* A pan of water on the bench cooker: undrilled glass, Pt100 pressed on its underside.
 * Sensor numbers: study 08 (output/temper-r33-studies/08-undrilled-glass-sensor), first-order lag and steady offset,
 * at a pan-to-glass gap of 0 and 0.5 mm. Everything here is a model; nothing is measured. */
#ifndef WATER_PAN_SIM_H
#define WATER_PAN_SIM_H
#include <math.h>
typedef struct {
    float pan_j_k, water_kg, stage_w;  /* stage_w: the most the pan draws at the 17.5 A tank limit */
    float gap_mm;                      /* 0 to 0.5 */
    float t_pan, t_water, t_read, p_w; /* state */
    float peak_c;
    float oil_kg, t_oil;               /* oil instead of water */
    float sprung_tau_s;                /* over 0: sprung sensor C1 through drilled glass, its contact lag; t_read is then its reading */
    float t_under;                     /* what a sensor under the glass reads: the rim bead */
    float dry_s, dry_heat_s;           /* time since dry, and heating time since dry */
} water_pan_t;
static inline float lerp_(float a, float b, float x) { return a + (b - a) * x; }
static inline void water_pan_step(water_pan_t *w, float cmd_pct, float dt)
{
    float want = cmd_pct / 100.0f * 1800.0f, g = w->gap_mm / 0.5f;
    w->p_w = want <= 0.0f ? 0.0f : fminf(fmaxf(want, 175.0f), w->stage_w);
    float in = 0.85f * w->p_w, loss = 1.0f * (w->t_pan - 25.0f);
    if (w->oil_kg > 0.0f) {
        float q = 25.0f * (w->t_pan - w->t_oil); /* 0.045 m2, 550 W/m2K: assumed */
        w->t_pan += (in - loss - q) / w->pan_j_k * dt;
        w->t_oil += (q - 0.6f * (w->t_oil - 25.0f)) / (2100.0f * w->oil_kg) * dt;
    } else if (w->water_kg > 0.0f) {
        float ua = w->t_pan > 100.0f ? 110.0f : 65.0f; /* 0.045 m2 base: convection, then boiling */
        float q = ua * (w->t_pan - w->t_water);
        w->t_pan += (in - loss - q) / w->pan_j_k * dt;
        if (w->t_water < 100.0f || q < 0.8f * (w->t_water - 25.0f)) w->t_water += (q - 0.8f * (w->t_water - 25.0f)) / (4186.0f * w->water_kg) * dt;
        else w->water_kg -= fmaxf(q, 0.0f) / 2.257e6f * dt;
    } else {
        w->t_pan += (in - loss) / w->pan_j_k * dt;
        w->dry_s += dt;
        if (w->p_w > 0.0f) w->dry_heat_s += dt;
    }
    if (w->t_pan > w->peak_c) w->peak_c = w->t_pan;
    /* steady reading minus pan: low hold and 17 A rows, at 100 and 200 C */
    float x = fminf(w->p_w / w->stage_w, 1.0f);
    float at100 = lerp_(lerp_(-9.5f, -1.7f, x), lerp_(-16.8f, -2.6f, x), g);
    float at200 = lerp_(lerp_(-26.4f, -18.7f, x), lerp_(-44.2f, -31.4f, x), g);
    float ss = w->t_pan + at100 + (at200 - at100) * (w->t_pan - 100.0f) / 100.0f;
    float tau = lerp_(18.4f, 99.4f, g);
    if (w->sprung_tau_s > 0.0f) {
        /* C1: 0.8 % low at the roughest pan (hardware/cooker-set/sensor-c1/summary.txt) */
        w->t_under += (ss - w->t_under) / tau * dt;
        w->t_read += (w->t_pan - 0.008f * (w->t_pan - 40.0f) - w->t_read) / w->sprung_tau_s * dt;
        return;
    }
    w->t_read += (ss - w->t_read) / tau * dt;
    w->t_under = w->t_read;
}
#endif
