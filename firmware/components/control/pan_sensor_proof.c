/**
 * @file pan_sensor_proof.c
 * @brief Tells the fast pan sensor from a slow one by comparing it with the rim bead (see header).
 */
#include "pan_sensor_proof.h"

#include <math.h>
#include <string.h>

#define DT_S 0.1f

void pan_sensor_proof_init(pan_sensor_proof_t *p)
{
    memset(p, 0, sizeof *p);
    p->high = true;
    p->acc_ok = true;
}

/* Inverse of the symmetric matrix by Gauss-Jordan, scaled by its diagonal. False: the pan did not move enough to tell. */
static bool invert(const double in[PROOF_N][PROOF_N], double out[PROOF_N][PROOF_N])
{
    double m[PROOF_N][2 * PROOF_N], s[PROOF_N];
    for (int i = 0; i < PROOF_N; i++) {
        if (!(in[i][i] > 0.0)) return false;
        s[i] = 1.0 / sqrt(in[i][i]);
    }
    for (int i = 0; i < PROOF_N; i++) {
        for (int j = 0; j < PROOF_N; j++) {
            m[i][j] = in[i][j] * s[i] * s[j];
            m[i][j + PROOF_N] = i == j ? 1.0 : 0.0;
        }
    }
    for (int c = 0; c < PROOF_N; c++) {
        int best = c;
        for (int r = c + 1; r < PROOF_N; r++) if (fabs(m[r][c]) > fabs(m[best][c])) best = r;
        if (fabs(m[best][c]) < 1e-11) return false;
        for (int j = 0; j < 2 * PROOF_N; j++) {
            const double t = m[c][j];
            m[c][j] = m[best][j];
            m[best][j] = t;
        }
        const double d = 1.0 / m[c][c];
        for (int j = 0; j < 2 * PROOF_N; j++) m[c][j] *= d;
        for (int r = 0; r < PROOF_N; r++) {
            const double f = m[r][c];
            if (r == c) continue;
            for (int j = 0; j < 2 * PROOF_N; j++) m[r][j] -= f * m[c][j];
        }
    }
    for (int i = 0; i < PROOF_N; i++)
        for (int j = 0; j < PROOF_N; j++) out[i][j] = m[i][j + PROOF_N] * s[i] * s[j];
    return true;
}

static bool fit(pan_sensor_proof_t *p)
{
    double inv[PROOF_N][PROOF_N], x[PROOF_N] = {0}, sse = p->zz;
    if (p->windows < PROOF_WINDOWS_MIN || !invert(p->a, inv)) return false;
    for (int i = 0; i < PROOF_N; i++) {
        for (int j = 0; j < PROOF_N; j++) x[i] += inv[i][j] * p->b[j];
        sse -= x[i] * p->b[i];
    }
    if (!(x[0] > 0.0)) return false;
    /* windows 30 s long, 2 s apart, share most of their samples: a fifth of them count */
    const double var = 5.0 * fmax(sse, 0.0) / (double)(p->windows - PROOF_N), t1 = x[1] / x[0];
    const double mean = p->a[1][4] / p->a[4][4];
    p->w = (float)x[0];
    p->tau1_s = (float)t1;
    p->tau1_sd = (float)(sqrt(var * fabs(t1 * t1 * inv[0][0] - 2.0 * t1 * inv[0][1] + inv[1][1])) / x[0]);
    p->tau2_s = (float)x[2];
    p->tau2_sd = (float)sqrt(var * fabs(inv[2][2]));
    p->moved = (float)sqrt(fmax(p->a[1][1] / p->a[4][4] - mean * mean, 0.0));
    return p->w > 0.4f && p->w < PROOF_W_MAX && p->moved >= PROOF_MOVED_K_S &&
           p->tau1_s + PROOF_SIGMAS * p->tau1_sd <= PROOF_TAU1_MAX_S && p->tau2_s - PROOF_SIGMAS * p->tau2_sd >= PROOF_TAU2_MIN_S;
}

/* The window that just filled: the line, multiplied by sin^2 and summed. The rates come from the slope of the weight. */
static void add_window(pan_sensor_proof_t *p)
{
    double r[PROOF_N] = {0}, z = 0.0;
    const double pi = 3.14159265, norm = 2.0 / PROOF_WIN;
    for (int i = 0; i < PROOF_WIN; i++) {
        if (!isfinite(p->z[i])) return;
        const double ph = pi * (i + 0.5) / PROOF_WIN, s = sin(ph) * sin(ph) * norm, ds = sin(2.0 * ph) * norm * pi / (0.5 * PROOF_WIN);
        r[0] += s * ((double)p->y[i] - 110.0);
        r[1] -= ds * p->y[i];
        r[2] += ds * p->z[i];
        r[3] += s * p->pw[i] * 1e-3;
        z += s * ((double)p->z[i] - 100.0);
    }
    r[4] = 1.0;
    for (int i = 0; i < PROOF_N; i++) {
        for (int j = 0; j < PROOF_N; j++) p->a[i][j] += r[i] * r[j];
        p->b[i] += r[i] * z;
    }
    p->zz += z * z;
    p->windows++;
    if (p->windows % 5u != 0u) return;
    p->good = fit(p) ? (uint8_t)(p->good + 1u) : 0u;
    if (p->good >= 3u) p->state = PROOF_FAST; /* three fits in a row, over 20 s */
}

static void push(float *v, float x)
{
    memmove(v, v + 1, (PROOF_WIN - 1) * sizeof *v);
    v[PROOF_WIN - 1] = x;
}

float pan_sensor_proof_step(pan_sensor_proof_t *p, float pan_c, bool rim_valid, float rim_c, float power_w)
{
    if (p->state != PROOF_CHECKING) return PROOF_LO_C;
    if (!isfinite(pan_c)) return p->high ? PROOF_HI_C : PROOF_LO_C;
    p->warm |= pan_c >= 95.0f;
    if (!p->warm) {
        p->behind_s = rim_valid && rim_c > pan_c + PROOF_BEHIND_K ? p->behind_s + DT_S : 0.0f;
        if (p->behind_s >= 2.0f) p->state = PROOF_NOT_FAST;
        return PROOF_START_C;
    }

    p->acc[0] += pan_c;
    p->acc[1] += rim_valid ? rim_c : 0.0f;
    p->acc[2] += power_w;
    p->acc_ok &= rim_valid && isfinite(rim_c);
    if (++p->n_acc >= 5u) {
        push(p->y, p->acc[0] / 5.0f);
        push(p->z, p->acc_ok ? p->acc[1] / 5.0f : NAN);
        push(p->pw, p->acc[2] / 5.0f);
        p->acc[0] = p->acc[1] = p->acc[2] = 0.0f;
        p->n_acc = 0u;
        p->acc_ok = true;
        if (p->have < PROOF_WIN) p->have++;
        if (++p->since_window >= 4u) {
            p->since_window = 0u;
            if (p->have >= PROOF_WIN) add_window(p);
        }
    }

    /* up, then down, but never so far down that the bead stops reading */
    p->phase_s += DT_S;
    if (!rim_valid) {
        if (!p->high) p->phase_s = 0.0f;
        p->high = true;
    } else if (p->high && rim_c >= 95.0f && (pan_c >= PROOF_HI_C - 3.0f || p->phase_s >= 45.0f)) {
        p->high = false;
        p->phase_s = 0.0f;
    } else if (!p->high && (rim_c < 93.5f || pan_c <= PROOF_LO_C + 1.5f || p->phase_s >= 45.0f)) {
        p->high = true;
        p->phase_s = 0.0f;
    }
    /* water keeps the pan near 100 C and often the bead unreadable: it may take twice as long, or dry in the meantime */
    p->clock_s += rim_valid || pan_c >= PROOF_LO_C ? DT_S : 0.5f * DT_S;
    if (p->state == PROOF_CHECKING && p->clock_s >= PROOF_TIME_S) p->state = PROOF_NOT_FAST;
    return p->high ? PROOF_HI_C : PROOF_LO_C;
}
