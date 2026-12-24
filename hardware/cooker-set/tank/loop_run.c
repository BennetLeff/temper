/* Runs the shipped tank_freq.c loop against tables of what the firmware would measure on each pan: zero-crossing lag, total
 * rms current, its own power estimate. Written by the pre-mortem reviewer, 2026-12-23; noise added by the reviewer of the fixes.
 * stdin, per pan: "ceiling lag pan_q aux_A line_V npts step_Hz start_Hz noise" (noise: rms error per half cycle, as a fraction),
 * then npts lines "f lag irms p_estimated p_true ipeak" at 120 V, f ascending.
 * Out: 0 runs, 1 trips on tank current, 2 overrun, 3 no-pan stop, 4 trips on inlet current; power; most current; pan seen; frequency */
#include "tank_freq.h"
#include <math.h>
#include <stdio.h>
#include <stdint.h>
#ifndef WALL_A
#define WALL_A 13.5f
#endif
#ifndef HALVES
#define HALVES 2400                         /* half line cycles: 20 s. The first half of them, 120 s at most, is not averaged */
#endif
#ifndef OUTSIDE_A
#define OUTSIDE_A 0.0                       /* what the firmware adds for the 15 V adapter, which its sensor cannot see: 0.52 on s59 */
#endif
#define SKIP (HALVES / 2 < 14400 ? HALVES / 2 : 14400)
#define NP 128
static double F[NP], PZ[NP], IT[NP], PE[NP], PT[NP], PK[NP];
static uint64_t S = 88172645463325252ULL;
static double u01(void) { S ^= S << 13; S ^= S >> 7; S ^= S << 17; return (double)(S >> 11) / 9007199254740992.0; }
static double gauss(void) { double a = u01(), b = u01(); if (a < 1e-300) a = 1e-300; return sqrt(-2 * log(a)) * cos(6.283185307179586 * b); }
static double itp(const double *y, int n, double f)
{
    if (f <= F[0]) return y[0];
    if (f >= F[n - 1]) return y[n - 1];
    int k = (int)((f - F[0]) / (F[1] - F[0]));
    if (k > n - 2) k = n - 2;
    double a = (f - F[k]) / (F[k + 1] - F[k]);
    return y[k] * (1 - a) + y[k + 1] * a;
}
int main(void)
{
    double I, lag, q, aux, V, sig; int npts, step, fstart;
    while (scanf("%lf %lf %lf %lf %lf %d %d %d %lf", &I, &lag, &q, &aux, &V, &npts, &step, &fstart, &sig) == 9) {
        for (int k = 0; k < npts; k++)
            if (scanf("%lf %lf %lf %lf %lf %lf", &F[k], &PZ[k], &IT[k], &PE[k], &PT[k], &PK[k]) != 6) return 1;
        double s = V / 120.0;
        tank_freq_cfg_t c = tank_freq_default();
        c.zvs_lag_deg = (float)lag; c.pan_q_max = (float)q; c.step_down_hz = (uint32_t)step; c.f_max_hz = (uint32_t)fstart;
#ifdef WALL_SENSOR                          /* n21_config_power_s59 */
        c.step_fine_hz = 100u; c.hyst = 0.01f;
#endif
        tank_freq_limits_t lim = {.ceiling_a = (float)I, .inlet_max_a = WALL_A, .peak_trip_a = tank_peak_trip_for((float)I), .request_w = 1e6f};
        tank_freq_t t; tank_freq_reset(&t, &c);
        double imax = 0, sp = 0, sf = 0; int trip = 0, n, ns = 0; uint32_t f = 0; tank_freq_reason_t r = TF_DOWN;
        for (n = 0; n < HALVES; n++) {
            f = t.f_hz;
            double g = 1 + sig * gauss();
            double phi = itp(PZ, npts, f);
            double i = itp(IT, npts, f) * s * g;
            double pe = itp(PE, npts, f) * s * s * g;
            double pt = itp(PT, npts, f) * s * s;
            double ipk = itp(PK, npts, f) * s;
#ifdef WALL_SENSOR                          /* reads the true wall current, plus this fraction */
            double inlet = (pt / 0.93 / V + 0.17 + OUTSIDE_A) * (1 + WALL_SENSOR);
#else
            double inlet = pe / 0.93 / V * 1.10 + aux;
#endif
            if (i > imax) imax = i;
            if (i > tank_rms_trip_for((float)I) || ipk > lim.peak_trip_a) { trip = 1; break; }
            if (inlet > WALL_A / 0.9) { trip = 4; break; }
            if (n >= SKIP) { sp += pt; sf += f; ns++; }
            double pk = fmax(2.17 * i, fmax(1.41421356 * 1.05 * 1.41421356 * i, ipk));
            tank_freq_obs_t o = {.valid = true, .phase_valid = true, .fit_ok = true, .f_hz = f, .f_fit_hz = (float)f, .phi_rad = (float)phi,
                .tank_rms_a = (float)i, .inlet_a = (float)inlet, .peak_a = (float)pk, .p_inv_w = (float)pe,
                .p_in_w = (float)(pe / 0.93), .r_lag_ohm = (float)(0.9003163 * V / i * cos(phi))};
            r = tank_freq_step(&t, &c, &lim, &o);
            if (r == TF_FAULT_OVERRUN) { trip = 2; break; }
            if (r == TF_STOP_NO_PAN) { trip = 3; break; }
        }
        printf("%d %.1f %.2f %d %.0f\n", trip, ns ? sp / ns : 0, imax, t.pan_present, ns ? sf / ns : (double)f);
    }
    return 0;
}
