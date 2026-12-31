/* A pan as 24 rings, heated in a ring, read in its unheated middle: the sensor study's own model (output/temper-sensor-r2/
 * estimator_study.py, class Truth, and temper-sensor-r3/screen.py), in C. It shows the hot ring that water_pan_sim.h cannot.
 * Pans, 0.82 to 0.92 of the power into the pan, losses, 0.5 kg of food at 5 C: from the study. Oil 550 W/m2K, the rim bead's offset
 * and lag: water_pan_sim.h (study 08). C1: 40.4 mJ/K disc, 8.2 mJ/K chip, contact 888 to 21946 W/m2K (sensor-c1/study).
 * Added here: a thick iron pan (8 mm), as heavy as water_pan_sim.h's heaviest. Everything is a model; nothing is measured. */
#ifndef RING_PAN_SIM_H
#define RING_PAN_SIM_H
#include <math.h>
#include "pan_sim_knobs.h"
#include <stdbool.h>
#include <stdint.h>
#include <string.h>
#define RP_N 24
#define RP_DT 0.02f
typedef struct { const char *name; float r, kt, rct, eps, wall_h, wall_rct; } ring_pan_kind_t;
enum { RP_STEEL, RP_CLAD, RP_POT, RP_IRON, RP_THICK, RP_KINDS };
static const ring_pan_kind_t RP_KIND[RP_KINDS] = {
    {"2 mm steel", 0.100f, 50.0f * 2e-3f, 7850.0f * 470.0f * 2e-3f, 0.7f, 0.05f, 7850.0f * 470.0f * 2e-3f}, /* the lightest: 464 J/K */
    {"clad", 0.090f, 0.336f, 7888.0f, 0.15f, 0.06f, 7888.0f},
    {"disc pot", 0.080f, 0.8192f, 14520.0f, 0.15f, 0.12f, 2400.0f},
    {"5 mm iron", 0.105f, 0.25f, 7200.0f * 460.0f * 5e-3f, 0.8f, 0.05f, 7200.0f * 460.0f * 4.5e-3f},
    {"8 mm iron", 0.105f, 0.40f, 7200.0f * 460.0f * 8e-3f, 0.8f, 0.05f, 7200.0f * 460.0f * 8e-3f}, /* the heaviest: 1.8 kJ/K */
};
typedef enum { RP_C1, RP_FLAT } rp_sensor_t;
typedef struct {
    /* set by the test */
    const ring_pan_kind_t *k;
    float eta, stage_w;
    float water_kg, oil_kg;
    rp_sensor_t sensor;
    float h_c;          /* C1's contact, W/m2K */
    float gap_mm;       /* pan to glass at the bead, 0 to 0.5 */
    float flat_gap_mm;  /* the same at the flat sensor; over 0.5 the study's lines are drawn on */
    float bead_err_k;
    float coil_tau_s;   /* the coil's heat on both sensors, study 08's hot row: comes and goes this slowly, by the watts. 0: at once, by the share of stage_w */
    float g_side, g_cold; /* C1's leaks, W/K: to the glass beside it, and down */
    float gain, stuck_at, drift_k_s; /* faults: reading times gain over 25 C; held at stuck_at; or drifting from there */
    bool stuck;
    float stuck_w;      /* a power stage that ignores its command: this much all the time. 0: it obeys */
    /* state */
    float t[RP_N], c[RP_N], area[RP_N], loss_a[RP_N], g[RP_N], heat[RP_N];
    float t_bulk, bulk_c, bulk_h, food_c, t_food;
    float t_bead, t_flat, t_cap, t_el, t_s, p_w, coil_x;
    float peak_ring, peak_mid;
    uint32_t rng, n;
    float missed; /* one conversion in this many is missed (0: none) */
    float odd;    /* one in this many is off by up to 2.5 K (0: none); over 3 K the reading guard already stops the cook */
} ring_pan_t;

static inline float rp_rand(ring_pan_t *p) /* 0 to 1 */
{
    p->rng = p->rng * 1664525u + 1013904223u;
    return (float)(p->rng >> 8) / 16777216.0f;
}
static inline float rp_gauss(ring_pan_t *p)
{
    float s = 0.0f;
    for (int i = 0; i < 12; i++) s += rp_rand(p);
    return s - 6.0f;
}
static inline void ring_pan_init(ring_pan_t *p, const ring_pan_kind_t *k, float t0)
{
    memset(p, 0, sizeof *p);
    p->k = k;
    p->eta = 0.87f;
    p->stage_w = 1750.0f;
    p->h_c = 1300.0f;
    p->g_side = 0.00459f; /* sensor-c1/study/thermal-axisym.json, G_hot and G_cold */
    p->g_cold = 0.00032f;
    p->bead_err_k = 5.0f;
    p->gain = 1.0f;
    p->rng = 12345u;
    const float dr = k->r / RP_N, pi = 3.14159265f;
    float sum = 0.0f;
    for (int i = 0; i < RP_N; i++) {
        const float lo = i * dr, hi = lo + dr, mid = 0.5f * (lo + hi);
        p->area[i] = p->loss_a[i] = pi * (hi * hi - lo * lo);
        p->c[i] = k->rct * p->area[i];
        p->g[i] = 2.0f * pi * k->kt * hi / dr;
        p->heat[i] = mid > 0.020f && mid < 0.114f ? sinf(pi * (mid - 0.020f) / 0.094f) * p->area[i] : 0.0f;
        sum += p->heat[i];
        p->t[i] = t0;
    }
    for (int i = 0; i < RP_N; i++) p->heat[i] /= sum;
    const float wall = 2.0f * pi * k->r * k->wall_h;
    p->c[RP_N - 1] += k->wall_rct * wall;
    p->loss_a[RP_N - 1] += 2.0f * wall;
    p->t_bulk = p->t_food = p->t_bead = p->t_flat = p->t_cap = p->t_el = t0;
}
static inline float rp_total_c(const ring_pan_t *p) { float c = 0; for (int i = 0; i < RP_N; i++) c += p->c[i]; return c; }
static inline void ring_pan_food(ring_pan_t *p) { p->food_c = 0.5f * 3500.0f; p->t_food = 5.0f; }
static inline float ring_pan_hottest(const ring_pan_t *p) { float m = p->t[0]; for (int i = 1; i < RP_N; i++) m = fmaxf(m, p->t[i]); return m; }

/* Glass over a sensor: study 08's steady offset and lag, at a gap of 0 to 0.5 mm (water_pan_sim.h). */
static inline float rp_glass(float t_pan, float x, float g)
{
    const float a = -9.5f + 7.8f * x, b = -16.8f + 14.2f * x, c = -26.4f + 7.7f * x, d = -44.2f + 12.8f * x;
    const float at100 = a + (b - a) * g, at200 = c + (d - c) * g;
    return t_pan + at100 + (at200 - at100) * (t_pan - 100.0f) / 100.0f;
}
static inline float rp_lag(float g) { return 18.4f + 81.0f * g; }
/* near room temperature the offset fades out: study 08 has rows only for 100 and 200 C */
static inline float rp_start(float t_pan, float ss) { return t_pan < 60.0f ? t_pan - (t_pan - ss) * fmaxf(t_pan - 25.0f, 0.0f) / 35.0f : ss; }

/* One 20 ms step with this command, 0 to 100 % of 1800 W. */
static inline void ring_pan_step(ring_pan_t *p, float cmd_pct)
{
    const float want = cmd_pct * 18.0f, amb = 25.0f;
    p->p_w = want <= 0.0f ? 0.0f : fminf(fmaxf(want, 175.0f), p->stage_w);
    if (p->stuck_w > 0.0f) p->p_w = fminf(p->stuck_w, p->stage_w);
    const float sink = amb + 50.0f * (1.0f - expf(-p->t_s / 300.0f)), q_in = p->eta * p->p_w;
    const float bulk_kg = p->water_kg + p->oil_kg;
    const float h = p->water_kg > 0.0f ? 2000.0f * (float)g_wet : 550.0f, cb = p->water_kg > 0.0f ? 4186.0f * fmaxf(p->water_kg, 0.004f) /* the last drops: else the 20 ms step runs away */ : 2100.0f * p->oil_kg;
    float flow = 0.0f, q_bulk = 0.0f, q_food = 0.0f;
    for (int i = 0; i < RP_N; i++) {
        const float t = p->t[i], next = i < RP_N - 1 ? p->g[i] * (p->t[i + 1] - t) : 0.0f;
        const float k4 = (t + 273.15f) * (t + 273.15f);
        float q = q_in * p->heat[i] + next - flow - 15.0f * p->area[i] * (t - sink);
        const float open = bulk_kg > 0.0f ? p->loss_a[i] - p->area[i] : p->loss_a[i];
        q -= open * ((float)g_draft * 10.0f * (t - amb) + p->k->eps * 5.670e-8f * (k4 * k4 - 7.901e9f));
        if (bulk_kg > 0.0f) {
            const float b = h * p->area[i] * (t - p->t_bulk);
            q -= b;
            q_bulk += b;
        }
        if (p->food_c > 0.0f && (i + 0.5f) / RP_N < 0.7f) {
            const float f = 600.0f * p->area[i] * (t - p->t_food);
            q -= f;
            q_food += f;
        }
        p->t[i] = t + RP_DT * q / p->c[i];
        flow = next;
    }
    if (p->food_c > 0.0f) p->t_food += RP_DT * q_food / p->food_c;
    if (bulk_kg > 0.0f) {
        q_bulk -= (p->water_kg > 0.0f ? 20.0f : 13.0f) * 3.1416f * p->k->r * p->k->r * (p->t_bulk - amb);
        if (p->water_kg > 0.0f && p->t_bulk >= (float)g_boil && q_bulk > 0.0f) p->water_kg = fmaxf(0.0f, p->water_kg - fmaxf(q_bulk, 0.0f) / 2.257e6f * RP_DT);
        else {
            if (g_evap > 1.0 && p->water_kg > 0.0f) { /* this model has the ordinary losses without it */
                const float ev = (float)((g_evap - 1.0) * 2.5e-8 * fmax(133.322 * pow(10.0, 8.07131 - 1730.63 / (233.426 + p->t_bulk)) - 1600.0, 0.0)) * 3.1416f * p->k->r * p->k->r;
                q_bulk -= ev * 2.3e6f;
                p->water_kg = fmaxf(0.0f, p->water_kg - ev * RP_DT);
            }
            p->t_bulk += RP_DT * q_bulk / cb;
        }
    }
    p->t_s += RP_DT;
    const float hot = ring_pan_hottest(p);
    p->peak_ring = fmaxf(p->peak_ring, hot);
    p->peak_mid = fmaxf(p->peak_mid, p->t[0]);
    /* the bead sits 10 mm off the middle */
    if (p->coil_tau_s > 0.0f) p->coil_x += RP_DT * (fminf(p->p_w / 1800.0f, 1.0f) - p->coil_x) / p->coil_tau_s;
    else p->coil_x = fminf(p->p_w / p->stage_w, 1.0f);
    const float x = p->coil_x, near_t = p->t[(int)(0.010f / (p->k->r / RP_N))];
    const float gb = p->gap_mm / 0.5f, gf = p->flat_gap_mm / 0.5f;
    p->t_bead += RP_DT * (rp_start(near_t, rp_glass(near_t, x, gb)) - p->t_bead) / rp_lag(gb);
    p->t_flat += RP_DT * (rp_start(p->t[0], rp_glass(p->t[0], x, gf)) - p->t_flat) / (g_lag * rp_lag(gf));
    const float bond = 0.0612f * (p->t_cap - p->t_el);
    /* two halves keep the 20 ms step stable at the best contact */
    const float gc = p->h_c * 45.4e-6f, a = (gc + p->g_side + p->g_cold) / 0.0404f;
    const float ss = (gc * p->t[0] + p->g_side * p->t_bead + p->g_cold * sink - bond) / (gc + p->g_side + p->g_cold);
    p->t_cap = ss + (p->t_cap - ss) * expf(-a * RP_DT);
    p->t_el += RP_DT * bond / 0.008175f;
    p->n++;
}
/* The reading, with 0.2 K of noise. false: this conversion was missed. */
static inline bool ring_pan_read(ring_pan_t *p, float *c)
{
    float y = p->sensor == RP_FLAT ? p->t_flat : p->t_el;
    y = 25.0f + (y - 25.0f) * p->gain;
    if (p->stuck) {
        p->stuck_at += p->drift_k_s * RP_DT;
        y = p->stuck_at;
    }
    y += 0.2f * rp_gauss(p);
    if (p->odd > 0.0f && rp_rand(p) * p->odd < 1.0f) y += 5.0f * rp_rand(p) - 2.5f;
    *c = y;
    return !(p->missed > 0.0f && rp_rand(p) * p->missed < 1.0f);
}
#endif
