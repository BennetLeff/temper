/* Runs the shipped tank_freq.c loop against tanks read from stdin and prints where each one settles.
 * Line: L0_uH kl beta rac gamma l0r40 alpha C_uF kp ki ceiling lag pan_q line_V  (model as fha6.py lr() and pi_at()) */
#include "tank_freq.h"
#include <math.h>
#include <stdio.h>
#define PI 3.14159265358979
int main(void)
{
    double L0, kl, be, rac, ga, lr, al, C, kp, ki, I, lag, q, V;
    while (scanf("%lf %lf %lf %lf %lf %lf %lf %lf %lf %lf %lf %lf %lf %lf", &L0, &kl, &be, &rac, &ga, &lr, &al, &C, &kp, &ki, &I, &lag, &q, &V) == 14) {
        tank_freq_cfg_t c = tank_freq_default();
        c.zvs_lag_deg = (float)lag; c.pan_q_max = (float)q;
        tank_freq_limits_t lim = {.ceiling_a = (float)I, .inlet_max_a = 13.5f, .peak_trip_a = tank_peak_trip_for((float)I), .request_w = 1e6f};
        tank_freq_t t; tank_freq_reset(&t, &c);
        double i = 0, p = 0, x = 0, R = 1, imax = 0; int trip = 0, n; uint32_t f = 0; tank_freq_reason_t r = TF_DOWN;
        double sp = 0, si = 0, minlag = 90; int ns = 0;
        for (n = 0; n < 2400; n++) {
            f = t.f_hz; double fr = f / 40e3, w = 2 * PI * f;
            R = rac * pow(fr, ga) + lr * pow(fr, al); x = w * L0 * 1e-6 * kl * pow(fr, be) - 1 / (w * C * 1e-6);
            double z = hypot(R, x); i = 0.9003163 * V / z * ki; p = 0.9003163 * V / z * 0.9003163 * V / z * R * kp;
            if (i > imax) imax = i;
            if (i > tank_rms_trip_for((float)I) || 2.17 * i > lim.peak_trip_a) { trip = 1; break; }
            if (n >= 1200) { sp += p; si += i; ns++; double a = atan2(x, R) * 180 / PI; if (a < minlag) minlag = a; }
            tank_freq_obs_t o = {.valid = true, .phase_valid = true, .fit_ok = true, .f_hz = f, .f_fit_hz = (float)f, .phi_rad = (float)atan2(x, R),
                .tank_rms_a = (float)i, .inlet_a = (float)(p / 0.93 / V * 1.10 + 0.17), .peak_a = (float)(2.17 * i), .p_inv_w = (float)p,
                .p_in_w = (float)(p / 0.93), .r_lag_ohm = (float)(0.9 * V / i * cos(atan2(x, R)))};
            r = tank_freq_step(&t, &c, &lim, &o);
            if (r == TF_FAULT_OVERRUN) { trip = 2; break; }
            if (r == TF_STOP_NO_PAN) { trip = 3; break; }
        }
        /* outcome: 0 runs, 1 trips at once, 2 overrun, 3 no-pan stop */
        printf("%d %d %.1f %.2f %.2f %.2f %d %d\n", trip, n, ns ? sp / ns : 0, ns ? si / ns : i, minlag, imax, t.pan_present, (int)f);
    }
}
