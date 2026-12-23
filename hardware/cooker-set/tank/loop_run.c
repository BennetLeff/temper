/* Runs the shipped tank_freq.c loop against tables of what the firmware would measure on each pan: zero-crossing lag, total
 * rms current, its own power estimate. Written by the pre-mortem reviewer, 2026-12-23.
 * stdin, per pan: "ceiling lag pan_q aux_A line_V npts", then npts lines "f lag irms p_estimated p_true ipeak" at 120 V, f ascending */
#include "tank_freq.h"
#include <math.h>
#include <stdio.h>
#define NP 128
static double F[NP], PZ[NP], IT[NP], PE[NP], PT[NP], PK[NP];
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
    double I, lag, q, aux, V; int npts;
    while (scanf("%lf %lf %lf %lf %lf %d", &I, &lag, &q, &aux, &V, &npts) == 6) {
        for (int k = 0; k < npts; k++)
            if (scanf("%lf %lf %lf %lf %lf %lf", &F[k], &PZ[k], &IT[k], &PE[k], &PT[k], &PK[k]) != 6) return 1;
        double s = V / 120.0;
        tank_freq_cfg_t c = tank_freq_default();
        c.zvs_lag_deg = (float)lag; c.pan_q_max = (float)q;
        tank_freq_limits_t lim = {.ceiling_a = (float)I, .inlet_max_a = 13.5f, .peak_trip_a = tank_peak_trip_for((float)I), .request_w = 1e6f};
        tank_freq_t t; tank_freq_reset(&t, &c);
        double imax = 0, sp = 0, sf = 0; int trip = 0, n, ns = 0; uint32_t f = 0; tank_freq_reason_t r = TF_DOWN;
        for (n = 0; n < 2400; n++) {
            f = t.f_hz;
            double phi = itp(PZ, npts, f);
            double i = itp(IT, npts, f) * s;
            double pe = itp(PE, npts, f) * s * s;
            double pt = itp(PT, npts, f) * s * s;
            double ipk = itp(PK, npts, f) * s;
            double inlet = pe / 0.93 / V * 1.10 + aux;
            if (i > imax) imax = i;
            if (i > tank_rms_trip_for((float)I) || ipk > lim.peak_trip_a) { trip = 1; break; }
            if (inlet > 15.0) { trip = 4; break; }
            if (n >= 1200) { sp += pt; sf += f; ns++; }
            double pk = fmax(2.17 * i, fmax(1.41421356 * 1.05 * 1.41421356 * i, ipk));
            tank_freq_obs_t o = {.valid = true, .phase_valid = true, .fit_ok = true, .f_hz = f, .f_fit_hz = (float)f, .phi_rad = (float)phi,
                .tank_rms_a = (float)i, .inlet_a = (float)inlet, .peak_a = (float)pk, .p_inv_w = (float)pe,
                .p_in_w = (float)(pe / 0.93), .r_lag_ohm = (float)(0.9003163 * V / i * cos(phi))};
            r = tank_freq_step(&t, &c, &lim, &o);
            if (r == TF_FAULT_OVERRUN) { trip = 2; break; }
            if (r == TF_STOP_NO_PAN) { trip = 3; break; }
        }
        /* outcome: 0 runs, 1 trips on tank current, 2 overrun, 3 no-pan stop, 4 trips on inlet current */
        printf("%d %.1f %.2f %d %.0f\n", trip, ns ? sp / ns : 0, imax, t.pan_present, ns ? sf / ns : (double)f);
    }
    return 0;
}
