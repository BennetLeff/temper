/* A second pan, glass and sensor model, written on its own by an independent reviewer of pan_dry_guard.c (2026-12-24, mypan.h), who
 * did not use ring_pan_sim.h or the guard's own pans: a check that the guard does not only agree with its own model.
 *  - pan base: 40 rings from the material (k, rho c, thickness); wall: a fin of 5
 *  - glass-ceramic: 5 mm rings, 4 layers of 1 mm, k 1.6, rho c 2.08e6
 *  - pan to glass: air gap, even or dished, and radiation; under the glass: foam (r < 15 mm) or moving air
 *  - flat sensor: a lump of 60 mJ/K pressed on the underside at the centre, contact h_c over 20 mm2, and its leads; the bead: the
 *    same at r = 10 mm
 * Everything is a model; nothing is measured. */
#ifndef PLATE_PAN_SIM_H
#define PLATE_PAN_SIM_H
#include <math.h>
#include "pan_sim_knobs.h"
#include <stdbool.h>
#include <stdint.h>
#include <string.h>
#define MP_NR 40
#define MP_NW 5
#define MP_GR 26
#define MP_GZ 4
#define MP_PI 3.14159265358979
typedef struct { const char *name; double R, th, k, rhoc, wall_h, wall_th, eps; } plate_kind_t;
typedef struct {
    plate_kind_t k;
    double eta, stage_w, floor_w;
    double water_kg, oil_kg, t_bulk;
    double gap_mm; int dished;
    double h_b, h_foam, h_c, g_back, cav_rise;
    int prof; double r_in, r_out;
    double read_offset, read_gain;
    bool detached; /* the sensor hangs in the cavity air */
    double tp[MP_NR], tw[MP_NW], tg[MP_GZ][MP_GR], ts, tbead, q[MP_NR];
    double food_c, t_food; /* 0.5 kg on the inner 70 % of the base: J/K, C */
    double p_w, peak_ring, peak_mid, t_s, e_in;
    uint32_t rng;
} plate_pan_t;

static inline double mp_rand(plate_pan_t *p) { p->rng = p->rng * 1664525u + 1013904223u; return (double)(p->rng >> 8) / 16777216.0; }
static inline double mp_gauss(plate_pan_t *p) { double s = 0; for (int i = 0; i < 12; i++) s += mp_rand(p); return s - 6.0; }

static inline double mp_profile(const plate_pan_t *p, double r)
{
    if (r <= p->r_in || r >= p->r_out) return 0.0;
    const double x = (r - p->r_in) / (p->r_out - p->r_in);
    if (p->prof == 0) return sin(MP_PI * x);
    if (p->prof == 2) { const double s = sin(MP_PI * x); return s * s; }
    if (p->prof == 3) { /* two sections: inner 2/3 of the turns, a 10 mm space, outer 1/3 */
        const double a = fabs(x - 0.36) < 0.30 ? cos(MP_PI * (x - 0.36) / 0.60) : 0.0, b = fabs(x - 0.84) < 0.14 ? cos(MP_PI * (x - 0.84) / 0.28) : 0.0;
        return a + 0.8 * b;
    }
    const double e = 0.010 / (p->r_out - p->r_in); /* flat top, 10 mm edges */
    return x < e ? x / e : (x > 1 - e ? (1 - x) / e : 1.0);
}

static inline void plate_pan_init(plate_pan_t *p, const plate_kind_t *k, double t0)
{
    memset(p, 0, sizeof *p);
    p->k = *k;
    p->eta = 0.90; p->stage_w = 1800.0; p->floor_w = 175.0;
    p->h_b = 15.0; p->h_foam = 6.0; p->h_c = 1000.0; p->g_back = 1.0e-3;
    p->r_in = 0.020; p->r_out = 0.114;
    p->read_gain = 1.0;
    p->rng = 4242u;
    for (int i = 0; i < MP_NR; i++) p->tp[i] = t0;
    for (int i = 0; i < MP_NW; i++) p->tw[i] = t0;
    for (int z = 0; z < MP_GZ; z++) for (int i = 0; i < MP_GR; i++) p->tg[z][i] = t0;
    p->ts = p->tbead = p->t_bulk = t0;
}
static inline void plate_pan_profile(plate_pan_t *p)
{
    const double dr = p->k.R / MP_NR;
    double sum = 0;
    for (int i = 0; i < MP_NR; i++) {
        const double r = (i + 0.5) * dr, a = MP_PI * ((i + 1.0) * (i + 1.0) - (double)i * i) * dr * dr;
        p->q[i] = mp_profile(p, r) * a;
        sum += p->q[i];
    }
    for (int i = 0; i < MP_NR; i++) p->q[i] /= sum;
}
static inline double mp_gap(const plate_pan_t *p, double r)
{
    const double g = p->gap_mm * 1e-3;
    if (!p->dished) return g;
    const double x = r / (0.85 * p->k.R);
    return x >= 1.0 ? 0.03e-3 : 0.03e-3 + (g - 0.03e-3) * (1.0 - x * x);
}
static inline double mp_rad(double eps, double t) { const double k = t + 273.15; return eps * 5.670e-8 * (k * k * k * k - 7.901e9); }
static inline double mp_hottest(const plate_pan_t *p) { double m = p->tp[0]; for (int i = 1; i < MP_NR; i++) m = fmax(m, p->tp[i]); return m; }

/* One step of dt seconds with this command, 0 to 100 % of 1800 W. */
static inline void plate_pan_step(plate_pan_t *p, double cmd_pct, double dt)
{
    const double amb = 25.0, want = cmd_pct * 18.0;
    p->p_w = want <= 0.0 ? 0.0 : fmin(fmax(want, p->floor_w), p->stage_w);
    const double q_in = p->eta * p->p_w, dr = p->k.R / MP_NR, kt = p->k.k * p->k.th, rct = p->k.rhoc * p->k.th;
    const double cav = amb + p->cav_rise * (1.0 - exp(-p->t_s / g_cavtau));
    const double bulk_kg = p->water_kg + p->oil_kg;
    const bool wet = bulk_kg > 0.0;
    const double cb = p->water_kg > 0.0 ? 4186.0 * p->water_kg : 2100.0 * p->oil_kg;
    const double depth = wet ? fmin(bulk_kg / (p->water_kg > 0 ? 1000.0 : 900.0) / (MP_PI * p->k.R * p->k.R), p->k.wall_h) : 0.0;
    double q_bulk = 0.0, q_food = 0.0;
    /* glass: fluxes from the pan first */
    const double drg = 0.005, dz = 0.00025 * g_glass_mm, kg = 1.6, cg = 2.08e6 * g_cg;
    double top_w[MP_GR]; /* W into each glass ring's top */
    for (int j = 0; j < MP_GR; j++) {
        const double r = (j + 0.5) * drg, a = MP_PI * ((j + 1.0) * (j + 1.0) - (double)j * j) * drg * drg, tgt = p->tg[0][j];
        top_w[j] = r < p->k.R ? 0.0 : a * (-10.0 * (tgt - amb) - mp_rad(0.85, tgt));
    }
    /* pan base */
    double told[MP_NR];
    memcpy(told, p->tp, sizeof told);
    for (int i = 0; i < MP_NR; i++) {
        const double r = (i + 0.5) * dr, a = MP_PI * ((i + 1.0) * (i + 1.0) - (double)i * i) * dr * dr, t = told[i];
        double q = q_in * p->q[i];
        if (i < MP_NR - 1) q += 2.0 * MP_PI * kt * (i + 1.0) * (told[i + 1] - t);
        if (i > 0) q -= 2.0 * MP_PI * kt * (double)i * (t - told[i - 1]);
        /* down into the glass ring under it: gap conduction, radiation, half a glass layer */
        const int j = (int)(r / drg);
        if (j < MP_GR) {
            const double tgt = p->tg[0][j], film = 0.5 * (t + tgt), ka = 0.0262 + 7.0e-5 * (film - 25.0), km = film + 273.15;
            const double h = ka / (mp_gap(p, r) + 20e-6) + 4.0 * 0.6 * 5.670e-8 * km * km * km;
            const double down = a * (t - tgt) / (1.0 / h + 0.5 * dz / kg);
            q -= down;
            top_w[j] += down;
        } else q -= 15.0 * a * (t - amb);
        if (wet) {
            const double d = fmax(t - p->t_bulk, 0.0), hb = p->water_kg > 0.0 ? g_wet * fmin(900.0 + 60.0 * d * d, 8000.0) : 500.0;
            const double b = hb * a * (t - p->t_bulk);
            q -= b; q_bulk += b;
        } else q -= a * (g_draft * 7.0 * (t - amb) + mp_rad(p->k.eps, t));
        if (p->food_c > 0.0 && r < 0.7 * p->k.R) {
            const double f = 600.0 * a * (t - p->t_food);
            q -= f; q_food += f;
        }
        p->tp[i] = t + dt * q / (rct * a);
    }
    /* wall fin */
    {
        const double dzw = p->k.wall_h / MP_NW, per = 2.0 * MP_PI * p->k.R, cw = p->k.rhoc * p->k.wall_th * per * dzw, gw = p->k.k * p->k.wall_th * per / dzw;
        double tw[MP_NW];
        memcpy(tw, p->tw, sizeof tw);
        const double g0 = p->k.k * fmin(p->k.wall_th, p->k.th) * per / (0.5 * dzw + 0.5 * dr);
        const double f0 = g0 * (told[MP_NR - 1] - tw[0]);
        const double a_last = MP_PI * ((double)MP_NR * MP_NR - (MP_NR - 1.0) * (MP_NR - 1.0)) * dr * dr;
        p->tp[MP_NR - 1] -= dt * f0 / (rct * a_last);
        for (int n = 0; n < MP_NW; n++) {
            const double t = tw[n], zmid = (n + 0.5) * dzw;
            double q = n == 0 ? f0 : gw * (tw[n - 1] - t);
            if (n < MP_NW - 1) q -= gw * (t - tw[n + 1]);
            q -= per * dzw * (g_draft * 8.0 * (t - amb) + mp_rad(p->k.eps, t)); /* outside */
            if (wet && zmid < depth) {
                const double b = (p->water_kg > 0.0 ? 900.0 : 400.0) * per * dzw * (t - p->t_bulk);
                q -= b; q_bulk += b;
            } else q -= per * dzw * (4.0 * (t - amb) + 0.3 * mp_rad(p->k.eps, t)); /* inside, mostly sees itself */
            p->tw[n] = t + dt * q / cw;
        }
    }
    if (p->food_c > 0.0) p->t_food += dt * q_food / p->food_c;
    /* load */
    if (wet) {
        const double area = MP_PI * p->k.R * p->k.R;
        if (p->water_kg > 0.0) {
            /* surface: convection, radiation and evaporation (Antoine; 2.5e-8 kg/s m2 Pa) */
            const double tb = p->t_bulk, psat = 133.322 * pow(10.0, 8.07131 - 1730.63 / (233.426 + tb));
            const double evap = g_evap * 2.5e-8 * fmax(psat - 1600.0, 0.0) * area;
            q_bulk -= area * (8.0 * (tb - amb) + mp_rad(0.95, tb));
            if (tb >= g_boil && q_bulk > 0.0) p->water_kg = fmax(0.0, p->water_kg - fmax(q_bulk, 0.0) / 2.257e6 * dt);
            else {
                q_bulk -= evap * 2.3e6;
                p->water_kg = fmax(0.0, p->water_kg - evap * dt);
                p->t_bulk += dt * q_bulk / cb;
            }
        } else {
            q_bulk -= area * (10.0 * (p->t_bulk - amb) + mp_rad(0.9, p->t_bulk));
            p->t_bulk += dt * q_bulk / cb;
        }
    }
    /* glass */
    {
        double g[MP_GZ][MP_GR];
        memcpy(g, p->tg, sizeof g);
        for (int z = 0; z < MP_GZ; z++) for (int j = 0; j < MP_GR; j++) {
            const double r = (j + 0.5) * drg, a = MP_PI * ((j + 1.0) * (j + 1.0) - (double)j * j) * drg * drg, t = g[z][j];
            double q = 0.0;
            if (j < MP_GR - 1) q += 2.0 * MP_PI * kg * dz * (j + 1.0) * (g[z][j + 1] - t);
            if (j > 0) q -= 2.0 * MP_PI * kg * dz * (double)j * (t - g[z][j - 1]);
            if (z > 0) q += kg * a / dz * (g[z - 1][j] - t); else q += top_w[j];
            if (z < MP_GZ - 1) q -= kg * a / dz * (t - g[z + 1][j]);
            else {
                /* half-cell resistance to the underside, then foam or air */
                const double h = r < 0.015 ? p->h_foam : p->h_b;
                q -= a * (t - cav) / (0.5 * dz / kg + 1.0 / h);
            }
            p->tg[z][j] = t + dt * q / (cg * a * dz);
        }
        /* sensor and bead */
        const double as = 20e-6, gc = p->h_c * as, cs = 0.06 * g_cs;
        const double under0 = p->tg[MP_GZ - 1][0], under2 = p->tg[MP_GZ - 1][2];
        if (p->detached) p->ts += dt * (2.0e-3 * (cav - p->ts) + 0.3e-3 * (under0 - p->ts)) / cs;
        else {
            const double ss = (gc * under0 + p->g_back * cav) / (gc + p->g_back);
            p->ts = ss + (p->ts - ss) * exp(-dt * (gc + p->g_back) / cs);
        }
        const double gcb = g_bead_hc > 0 ? g_bead_hc * as : gc, ssb = (gcb * under2 + p->g_back * cav) / (gcb + p->g_back);
        p->tbead = ssb + (p->tbead - ssb) * exp(-dt * (gcb + p->g_back) / cs);
    }
    p->t_s += dt;
    p->e_in += q_in * dt;
    p->peak_ring = fmax(p->peak_ring, mp_hottest(p));
    p->peak_mid = fmax(p->peak_mid, p->tp[0]);
}
static inline double plate_pan_read(plate_pan_t *p)
{
    double y = 25.0 + (p->ts - 25.0) * p->read_gain + p->read_offset;
    return y + 0.15 * mp_gauss(p);
}
#endif
