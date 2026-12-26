/**
 * @file pan_dry_guard.c
 * @brief Holds the power to what an empty pan can take until the sensor shows a load (see header).
 */
#include "pan_dry_guard.h"

#include <math.h>
#include <string.h>

/* Base radius m, sheet conductance W/K, heat capacity of base and wall J/m2K, wall height m, emissivity. The thin ones: worst
 * thickness, size and wall for the hot ring, in both test models. The rest: the sensor study's (firmware/test/ring_pan_sim.h). */
typedef struct { float r, kt, rct, wall_rct, wall_h, eps; } pan_t;
static const pan_t PAN[PDG_PANS] = {
    {0.070f, 0.020f, 2880.0f, 2880.0f, 0.05f, 0.2f},   /* 0.8 mm stainless, 140 mm */
    {0.100f, 0.020f, 2880.0f, 2160.0f, 0.04f, 0.2f},   /* the same, 200 mm */
    {0.140f, 0.020f, 2880.0f, 2880.0f, 0.05f, 0.2f},   /* the same, 280 mm */
    {0.100f, 0.036f, 2950.0f, 2950.0f, 0.04f, 0.7f},   /* 0.8 mm steel */
    {0.070f, 0.100f, 7380.0f, 7380.0f, 0.06f, 0.7f},   /* 2 mm steel, 140 mm */
    {0.100f, 0.100f, 7380.0f, 7380.0f, 0.05f, 0.7f},   /* 2 mm steel */
    {0.140f, 0.100f, 7380.0f, 7380.0f, 0.05f, 0.7f},   /* the same, 280 mm */
    {0.090f, 0.336f, 7888.0f, 7888.0f, 0.06f, 0.15f},  /* clad */
    {0.100f, 0.075f, 10800.0f, 10800.0f, 0.15f, 0.2f}, /* 3 mm stainless, 200 mm: slow across, and heavy */
    {0.140f, 0.075f, 10800.0f, 10800.0f, 0.15f, 0.2f}, /* the same, 280 mm */
    {0.140f, 0.150f, 11070.0f, 11070.0f, 0.15f, 0.7f}, /* 3 mm steel */
    {0.105f, 0.250f, 16560.0f, 14900.0f, 0.05f, 0.8f}, /* 5 mm iron */
    {0.105f, 0.400f, 26500.0f, 26500.0f, 0.05f, 0.8f}, /* 8 mm iron */
};
#define PI_F 3.14159265f
#define LAG_S 180.0f       /* 1 mm of air at the sensor, and none: study 08, drawn on from its 0.5 mm */
#define LAG_FAST_S 18.4f
#define HEAVY_J_K 1800.0f  /* the heaviest pan */
#define HOT_PART 1.02f     /* of the power into the pan, at most and at least: 0.82 to 0.92; the power itself may read 10 % low, 5 % high */
#define COLD_PART 0.78f
#define AMB_C 25.0f
#define BOIL_TOP_C 115.0f  /* the most the middle reads over boiling water at full power */
#define LOSS_TOL 0.30f

/* What a pan loses, W/m2, from its base into the glass (at 75 C once warm) and from an open face: the study's figures, and
 * LOSS_TOL less for the hottest pan, more for the coolest. */
static float loss(const pan_t *p, float t, bool hot, float base, float open)
{
    const float k = t + 273.15f, k2 = k * k, tol = hot ? 1.0f - LOSS_TOL : 1.0f + LOSS_TOL;
    return tol * (15.0f * base * fmaxf(t - (hot ? 75.0f : AMB_C), 0.0f) +
                  open * (10.0f * (t - AMB_C) + p->eps * 5.67e-8f * (k2 * k2 - 7.901e9f)));
}

/* What the sensor reads over this middle at rest, at the least: 26 C low at 100, 60 at 200 (1 mm of air, or half that and a contact
 * of 300 W/m2K). And the other way: the highest middle at a steady reading. */
#define LOW_PART 0.34f
static float least(float t) { return t - LOW_PART * fmaxf(t - AMB_C, 0.0f); }
static float could_be(float y) { return y + 3.0f + LOW_PART / (1.0f - LOW_PART) * fmaxf(y - AMB_C, 0.0f); }

static void share(const pan_t *p, float *part)
{
    const float dr = p->r / (float)PDG_RINGS;
    float sum = 0.0f;
    for (unsigned i = 0; i < PDG_RINGS; i++) {
        /* the coil heats 20 to 114 mm, most at 67 */
        const float mid = ((float)i + 0.5f) * dr;
        part[i] = mid > 0.020f && mid < 0.114f ? sinf(PI_F * (mid - 0.020f) / 0.094f) * mid : 0.0f;
        sum += part[i];
    }
    for (unsigned i = 0; i < PDG_RINGS; i++) part[i] /= sum;
}

static void heat(const pan_t *p, const float *part, float *t, float q_w, bool hot, float dt)
{
    const float dr = p->r / (float)PDG_RINGS;
    float flow = 0.0f;
    for (unsigned i = 0; i < PDG_RINGS; i++) {
        const float mid = ((float)i + 0.5f) * dr, area = 2.0f * PI_F * mid * dr;
        const bool edge = i == PDG_RINGS - 1u;
        const float wall = edge ? 2.0f * PI_F * p->r * p->wall_h : 0.0f;
        const float next = edge ? 0.0f : 2.0f * PI_F * p->kt * (mid + 0.5f * dr) / dr * (t[i + 1u] - t[i]);
        const float q = q_w * part[i] + next - flow - loss(p, t[i], hot, area, area + 2.0f * wall);
        t[i] += dt * q / (p->rct * area + p->wall_rct * wall);
        flow = next;
    }
}
static float hottest(const float *t)
{
    float m = t[0];
    for (unsigned i = 1; i < PDG_RINGS; i++) m = fmaxf(m, t[i]);
    return m;
}

/* How far the reading may fall with the same pan on, once the power is off. */
static float may_fall(float y) { return 0.4f + 0.2f * fmaxf(y - 30.0f, 0.0f); }

/* No modelled pan cooler than this. */
static void at_least(pan_dry_guard_t *g, float c)
{
    for (unsigned k = 0; k < PDG_PANS; k++) for (unsigned i = 0; i < PDG_RINGS; i++) g->hot[k][i] = fmaxf(g->hot[k][i], c);
}
/* Nor hotter: after two minutes without heat the ring is at most 40 K over the middle. */
static void rested(pan_dry_guard_t *g)
{
    if (g->rest_s < 120.0f) return;
    const float c = could_be(g->now_c) + 40.0f;
    for (unsigned k = 0; k < PDG_PANS; k++) for (unsigned i = 0; i < PDG_RINGS; i++) g->hot[k][i] = fminf(g->hot[k][i], c);
}

/* As if another pan could be on: none ruled out, nothing counted. */
static void start_over(pan_dry_guard_t *g, float y)
{
    const float hot = could_be(g->now_c), cold = y - 5.0f - may_fall(y);
    for (unsigned k = 0; k < PDG_PANS; k++) {
        for (unsigned i = 0; i < PDG_RINGS; i++) {
            g->hot[k][i] = g->out[k] ? hot : fmaxf(g->hot[k][i], hot);
            g->cold[k][i] = cold;
        }
        g->shows[k] = least(cold);
        g->out[k] = false;
        g->under_s[k] = 0u;
    }
    g->loaded = g->spent = g->waited = g->last_wait = false;
    g->wait_s = 0u;
    g->back_j = g->water_j = g->steam_j = g->boil_j = g->unseen_j = g->level_j = g->kg = 0.0f;
    g->level_y = g->base_y = g->top_y = g->mark_y = y;
    g->mark_j = 0.0f;
    g->flat = false;
    memset(g->was_j, 0, sizeof g->was_j);
    for (unsigned i = 0; i < PDG_WAS_Y; i++) g->was_y[i] = y;
    g->even_w = 0.0f;
    g->even_n = 0u;
    g->was_n = 0u;
    g->from_y = g->low_y = g->seen_y = y;
    g->cold_pan = false;
    g->off_s = g->look_s = 0u;
}

void pan_dry_guard_init(pan_dry_guard_t *g, bool known_cold)
{
    memset(g, 0, sizeof *g);
    g->now_c = AMB_C;
    for (unsigned i = 0; i < 11u; i++) g->y[i] = NAN;
    for (unsigned k = 0; k < PDG_PANS; k++) share(&PAN[k], g->share[k]);
    at_least(g, known_cold ? AMB_C : PDG_RING_C);
    g->rest_s = known_cold ? 900.0f : 0.0f;
}

static float middle(const float *y) { return fmaxf(fminf(y[0], y[1]), fminf(fmaxf(y[0], y[1]), y[2])); }
static void push(pan_dry_guard_t *g, float y)
{
    memmove(g->y, g->y + 1, 10u * sizeof *g->y);
    g->y[10] = y;
    if (!isfinite(g->y[0])) for (unsigned i = 0; i < 10u; i++) if (!isfinite(g->y[i])) g->y[i] = y; /* the first */
    /* the middle one of three, at both ends: one odd reading is no slope */
    g->now_c = y + LAG_S * fmaxf(0.0f, (middle(&g->y[8]) - middle(&g->y[0])) / 8.0f);
}

void pan_dry_guard_begin(pan_dry_guard_t *g, float pan_c)
{
    if (isfinite(pan_c)) push(g, pan_c);
    start_over(g, isfinite(g->y[10]) ? g->y[10] : AMB_C); /* a moment is enough to empty a pan, or to put on another */
    g->bead_s = 0u;
    g->acc = g->p_acc = g->hi_acc = g->t_acc = 0.0f;
    g->n = 0u;
    g->dead = false;
    if (g->y[10] < PDG_COOL_C) g->feels = false; /* else it felt this pan, or this heat, a moment ago */
    g->most_w = 0.0f;
    g->restarts = 0u;
}

void pan_dry_guard_idle(pan_dry_guard_t *g, float s, float pan_c)
{
    if (isfinite(pan_c)) push(g, pan_c);
    g->rest_s += s;
    for (; s > 0.0f; s -= 1.0f)
        for (unsigned k = 0; k < PDG_PANS; k++) heat(&PAN[k], g->share[k], g->hot[k], 0.0f, true, fminf(s, 1.0f));
    rested(g);
}

/* Once a second: which empty pans the reading rules out. */
static void compare(pan_dry_guard_t *g, float y)
{
    /* a reading that has not risen may be of a sensor that feels no pan: it rules nothing out */
    g->feels = g->feels || y > g->low_y + PDG_RISE_K || y > PDG_WARM_C;
    bool all = true;
    if (!g->cold_pan && y < g->from_y - may_fall(g->from_y)) { /* a colder pan than the glass: as cold as they come */
        const float d = fmaxf(0.0f, g->from_y - 5.0f - may_fall(g->from_y) - PDG_FRIDGE_C);
        for (unsigned k = 0; k < PDG_PANS; k++) for (unsigned i = 0; i < PDG_RINGS; i++) g->cold[k][i] -= d;
        g->cold_pan = true;
    }
    for (unsigned k = 0; k < PDG_PANS; k++) {
        const bool under = g->feels && y < g->shows[k] - PDG_UNDER_K;
        g->under_s[k] = under ? (uint8_t)(g->under_s[k] + 1u) : 0u;
        if (g->under_s[k] >= PDG_UNDER_S) {
            g->out[k] = true;
            g->under_s[k] = 0u;
        }
        all = all && g->out[k];
    }
    if (all) g->loaded = true;
}

/* Does the sensor feel the pan? Under full power it has to go on rising; the 400 W are what a pan can lose. */
static void felt(pan_dry_guard_t *g, float y, float j, float s)
{
    g->low_y = fminf(g->low_y, y);
    if (y < g->seen_y - 0.5f || y > g->seen_y + PDG_RISE_K || y > PDG_WARM_C) {
        g->seen_y = y;
        g->unseen_j = 0.0f;
    } else g->unseen_j += g->seen_y > g->low_y + 0.5f ? fmaxf(0.0f, COLD_PART * j - 400.0f * s) : COLD_PART * j;
    if (g->unseen_j > PDG_DEAD_J) g->dead = true;
}

/* Every 10 s: does the level, the reading and its lag, still rise with the heat? Heat that raised nothing is no sign of water: it boils,
 * or melts ice. If it levels off under PDG_LEVEL_C, the sensor is worse than this guard can work with. */
static void level(pan_dry_guard_t *g)
{
    const float now = g->was_y[PDG_WAS_Y - 1u], at = now + LAG_S * (now - g->was_y[0]) / (10.0f * (float)(PDG_WAS_Y - 1u));
    /* the glass goes on warming for minutes at the boil: a rise too small for the heat is none */
    if (at < g->level_y + fmaxf(PDG_LEVEL_K, g->level_j / (1.5f * PDG_LEVEL_J_K)) && at > g->level_y - PDG_LEVEL_K) {
        if (g->level_j > PDG_LEVEL_J && at > PDG_COOL_C && at < PDG_LEVEL_C && g->even_n >= PDG_WAS_Y && g->even_w > PDG_LEVEL_W) g->dead = true;
        return;
    }
    if (at < g->level_y) g->water_j = fmaxf(0.0f, g->water_j - PDG_LEVEL_J_K * (g->level_y - at)); /* cooled: to heat it again is no more water */
    if (at > g->level_y && at > PDG_ICE_C) g->water_j += fminf(g->level_j, PDG_LEVEL_J_K * (at - g->level_y));
    g->level_y = at;
    g->level_j = 0.0f;
}

/* Heat counted as steam that was none, down to most_j. It must have warmed the load: no more than PDG_LEVEL_J_K for each K the reading rose
 * to new heights since the count began, and nothing once the pan has come to the boil. A reading that only swings gives nothing back. */
static void take_back(pan_dry_guard_t *g, float most_j)
{
    const float j = fminf(g->steam_j - most_j, PDG_LEVEL_J_K * (g->top_y - g->base_y) - g->back_j);
    if (j <= 0.0f || g->flat) return;
    g->back_j += j;
    g->steam_j -= j;
    g->boil_j = fmaxf(0.0f, g->boil_j - j);
}

/* At the boil the reading levels off, within the sensor's lag. At an even power, a reading that still climbs this fast tells how long
 * ago the boil can have begun at most; heat from before that made no steam. */
static void still_rising(pan_dry_guard_t *g, float y, float w)
{
    if (w < 0.7f * g->even_w || w > 1.3f * g->even_w) {
        g->even_w = g->even_top_w = w;
        g->even_y = y;
        g->even_j = g->steam_j;
        g->even_n = 0u;
    }
    g->even_top_w = fmaxf(g->even_top_w, w);
    if (w < PDG_LOOK_W || g->even_n < PDG_WAS_Y) return;
    /* a sensor that reads this high over a wet pan is pressed on well, and quicker: 180 s where it shows 0.66 of the pan's rise,
     * 100 s where it shows 0.78 (study 08) */
    const float part = (y - AMB_C) / (BOIL_TOP_C - AMB_C);
    const float lag_s = g->spent ? LAG_S : fminf(LAG_S, fmaxf(100.0f, LAG_S - 690.0f * (part - 0.66f)));
    const float to_go = lag_s * (g->was_y[PDG_WAS_Y - 1u] - g->was_y[0]) / (10.0f * (float)(PDG_WAS_Y - 1u));
    if (to_go < 1.0f) return;
    const float ago_s = lag_s * logf(fmaxf(1.0f, (BOIL_TOP_C - g->even_y) / to_go)) + 10.0f * (float)PDG_WAS_Y;
    const float most_j = g->even_j + ago_s * HOT_PART * g->even_top_w;
    take_back(g, most_j);
}

/* Once a second: the least water there can be, by the heat it took for its rise, and whether that much could be gone. */
static void count(pan_dry_guard_t *g, float y, float low_j, float high_j, float s)
{
    const float lag_k = g->now_c - y, hot = could_be(g->now_c), over = fminf(fmaxf(0.0f, hot - AMB_C), 75.0f) / 75.0f;
    const float lost_j = (150.0f * over + 250.0f * over * over * over) * s; /* at most, below the boil: into the air, and steam */
    g->level_j = fmaxf(0.0f, g->level_j + COLD_PART * low_j - lost_j);
    g->mark_j = fmaxf(0.0f, g->mark_j + COLD_PART * low_j - lost_j);
    if (++g->was_n >= 10u) {
        g->was_n = 0u;
        memmove(g->was_j, g->was_j + 1, sizeof g->was_j - sizeof *g->was_j);
        g->was_j[PDG_WAS - 1u] = g->water_j;
        memmove(g->was_y, g->was_y + 1, sizeof g->was_y - sizeof *g->was_y);
        g->was_y[PDG_WAS_Y - 1u] = middle(&g->y[8]);
        g->top_y = fmaxf(g->top_y, g->was_y[PDG_WAS_Y - 1u]);
        if (g->top_y > g->mark_y + PDG_LEVEL_K) {
            g->mark_y = g->top_y;
            g->mark_j = 0.0f;
        } else if (g->mark_j > PDG_LEVEL_J) g->flat = true;
        g->even_n = g->even_n < 255u ? (uint8_t)(g->even_n + 1u) : 255u;
        level(g);
    }
    const float boil_j = hot < 98.0f ? 0.0f : fmaxf(0.0f, HOT_PART * high_j - lost_j);
    if (g->boil_j <= 0.0f && g->back_j <= 0.0f) {
        g->base_y = g->top_y = g->mark_y = y;
        g->mark_j = 0.0f;
        g->flat = false;
    }
    g->steam_j += boil_j > 0.0f ? lost_j + boil_j : fminf(lost_j, HOT_PART * high_j); /* no more steam than heat */
    g->boil_j += boil_j;
    still_rising(g, y, high_j / s);
    if (hot < 98.0f) { /* not yet at the boil, however badly it reads */
        const float rise = g->cold_pan ? hot - PDG_FRIDGE_C : 3.0f + (g->now_c - g->low_y) / (1.0f - LOW_PART);
        g->kg = fmaxf(g->kg, (g->was_j[0] / rise - HEAVY_J_K) / 4186.0f); /* the heat a minute ago: the sensor may not feel the rest yet */
    }
    const float dry_j = fmaxf(g->kg, g->loaded ? PDG_LOAD_KG : PDG_LEAST_KG) * 2.257e6f;
    /* heated fast, a slow sensor could be far behind: once a cook the pan waits for it, unless enough water is known by now */
    const bool near = g->loaded && g->kg < PDG_WAIT_KG && could_be(y) < 98.0f && could_be(y) > 84.0f;
    /* and each time all but the heat of one wait is gone */
    if (g->wait_s == 0u && !g->spent && ((!g->waited && near) || (!g->last_wait && g->steam_j > dry_j - PDG_WAIT_J))) {
        g->waited = true;
        g->last_wait = g->steam_j > dry_j - PDG_WAIT_J;
        g->wait_s = PDG_WAIT_S;
        g->wait_y = middle(&g->y[8]);
        g->wait_top_w = g->even_top_w;
        g->wait_rate = g->even_n >= PDG_WAS_Y ? (g->was_y[PDG_WAS_Y - 1u] - g->was_y[0]) / (10.0f * (float)(PDG_WAS_Y - 1u)) : 0.0f;
    } else if (g->wait_s > 0u) {
        g->wait_s--;
        if ((lag_k < 6.0f || hot < 98.0f) && g->wait_s < PDG_WAIT_S - 30u) g->wait_s = 0u;
        if (g->wait_s == 0u && hot < 98.0f && g->steam_j < dry_j) { /* any water left would still be at the boil: it never was */
            take_back(g, g->steam_j - g->boil_j);
            g->last_wait = false;
        } else if (g->wait_s == 0u && g->wait_rate > PDG_CLIMB_K_S && y < g->wait_y - PDG_FELL_K) {
            const float most_j = PDG_CLIMB_S * HOT_PART * g->wait_top_w;
            if (g->steam_j > most_j) {
                take_back(g, most_j);
                g->last_wait = false;
            }
        }
    }
    if (g->spent && hot < 98.0f && lag_k < 6.0f) { /* it has not boiled yet after all */
        start_over(g, y);
        return;
    }
    if (g->spent || g->wait_s > 0u || g->steam_j < dry_j) return;
    g->spent = true;
    for (unsigned k = 0; k < PDG_PANS; k++) {
        for (unsigned i = 0; i < PDG_RINGS; i++) g->hot[k][i] = g->out[k] ? 105.0f : fmaxf(g->hot[k][i], 105.0f);
        g->out[k] = false;
    }
}

float pan_dry_guard_step(pan_dry_guard_t *g, float s, float pan_c, bool rim_valid, float rim_c, float low_w, float high_w, bool asked)
{
    s = s > 0.0f ? fminf(s, 5.0f) : 0.1f;
    if (!(high_w >= 0.0f && high_w <= 3000.0f)) high_w = 1800.0f; /* no measurement: the most it can be, and the least */
    if (!(low_w >= 0.0f && low_w <= high_w)) low_w = 0.0f;
    if (isfinite(pan_c)) {
        g->acc += pan_c;
        g->n++;
    }
    g->p_acc += low_w * s;
    g->hi_acc += high_w * s;
    g->t_acc += s;
    g->rest_s = high_w > 0.0f ? 0.0f : g->rest_s + s;
    for (unsigned k = 0; k < PDG_PANS; k++) {
        if (g->out[k]) continue;
        for (float left = s; left > 0.0f; left -= 0.25f) {
            const float dt = fminf(left, 0.25f);
            heat(&PAN[k], g->share[k], g->hot[k], HOT_PART * high_w, true, dt);
            heat(&PAN[k], g->share[k], g->cold[k], COLD_PART * low_w, false, dt);
        }
        const float to = least(g->cold[k][0]) - g->shows[k];
        g->shows[k] += to * s / (to > 0.0f ? LAG_S : LAG_FAST_S); /* the least: it rises late and falls early */
    }
    if (g->t_acc >= 0.95f) {
        const float y = g->n > 0u ? g->acc / (float)g->n : g->y[10];
        push(g, y);
        if (g->look_s < PDG_LOOK_S) {
            g->look_s++;
            if (!g->spent) at_least(g, could_be(g->now_c));
        }
        rested(g);
        if (!g->spent) compare(g, y);
        felt(g, y, g->p_acc, g->t_acc);
        g->bead_s = rim_valid && rim_c > y + PDG_BEAD_K ? (uint8_t)(g->bead_s + 1u) : 0u;
        if (g->bead_s >= PDG_BEAD_S) g->dead = true;
        count(g, y, g->p_acc, g->hi_acc, g->t_acc);
        g->acc = g->p_acc = g->hi_acc = g->t_acc = 0.0f;
        g->n = 0u;
        /* no power for a while, or asked for and none drawn: the pan was off, and another may be on. Before a load is known the
         * guard itself holds the power off at times: that is no lifted pan */
        g->off_s = !g->spent && g->rest_s > 0.0f && (g->loaded || asked) ? (uint8_t)(g->off_s + 1u) : 0u;
        if (g->off_s >= PDG_OFF_S) {
            g->restarts++;
            start_over(g, y);
        }
    }

    float most = g->look_s < PDG_LOOK_S ? PDG_LOOK_W : 1800.0f;
    if (!g->loaded || g->spent) for (unsigned k = 0; k < PDG_PANS; k++) {
        if (g->out[k]) continue;
        most = fminf(most, 1800.0f * (PDG_RING_C - hottest(g->hot[k])) / PDG_BAND_K);
    }
    if (g->wait_s > 0u) most = fminf(most, PDG_WAIT_W);
    if (g->dead || most < 180.0f) most = 0.0f; /* the stage's least is about 175 W */
    if (most > g->most_w) most = fminf(most, fmaxf(g->most_w, PDG_LOOK_W) + PDG_UP_W_S * s);
    g->most_w = most;
    return g->most_w;
}
