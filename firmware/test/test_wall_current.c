/* Wall-current sensor of power board s59 (wall_current.h): conversion, sensor faults, the bound and the cross-check. */
#include "wall_current.h"
#include <assert.h>
#include <math.h>
#include <stdio.h>
#define NEAR(a, b, tol) (fabs((double)(a) - (double)(b)) <= (tol))
#define IDLE_MV 1540.0f
static unsigned tests;

/* What the pin really sees: the line current through the sensor and the controller's input filter (11.0 k with 100 nF, tau as a
 * factor of nominal), as harmonics of 60 Hz. The gain is the one of power-s59/circuit.py: 48.9 mV/A before the filter. */
#define PI 3.141592653589793
#define TAU 1.0103e-3
#define T_S 124e-6 /* J14's real spacing: 80 kS/s asked for is 2.5 MHz / 31 in ten slots (IDF 5.3.6 adc_hal.c cuts 31.25 to 31) */
typedef struct { const char *name; double a[5], deg[5]; } shape_t;          /* 1st, 3rd, 5th, 7th, 9th: share of the first, phase */
static const shape_t SINE = {"sine", {1}, {0}};
static const shape_t SHAPES[] = {
    {"sine", {1}, {0}},
    {"sine cubed", {1, -1.0 / 3}, {0}},
    {"sine to the fifth", {1, -0.5, 0.1}, {0}},
    {"pan that takes power as V^3, peaked mains (tank/wall_wave.txt)", {1, -0.27, 0.05, -0.04, 0.01}, {0}},
    {"flat-topped mains, 8 %", {1, 0.12, -0.02, 0.03}, {0}},
    {"the same, phases turned", {1, 0.2, 0.1, 0.05, 0.03}, {0, 90, 45, 200, 300}},
};
#define SHAPE_N (sizeof SHAPES / sizeof SHAPES[0])
static double pin_mv(const shape_t *w, double rms, double tau, double t)
{
    double e = 0, v = 0;
    for (int k = 0; k < 5; k++) e += w->a[k] * w->a[k];
    for (int k = 0; k < 5; k++) {
        double om = 2 * PI * 60 * (2 * k + 1), x = om * tau * TAU;
        v += w->a[k] * sin(om * t + w->deg[k] * PI / 180 - atan(x)) / sqrt(1 + x * x);
    }
    return IDLE_MV + 48.89 * rms * sqrt(2 / e) * v;
}
/* Lowest and highest reading over 40 half cycles, the sampling grid sliding against the line, windows closed up to 0.8 ms late. */
static void read_shape(const shape_t *w, double rms, double tau, float trim, double noise_mv, double *lo, double *hi)
{
    static const unsigned late[] = {0, 5, 1, 6, 3, 0, 6, 2, 4};
    wall_t c = {0};
    wall_unfilter_t f = {0};
    unsigned at = 0, seed = 1;
    *lo = 1e9; *hi = 0;
    for (unsigned k = 0; k < 100; k++) {
        wall_sum_t s = {0};
        for (unsigned end = (unsigned)((k + 1) * 8333.3e-6 / T_S) + late[k % 9]; at < end; at++) {
            double g = 0;
            for (int j = 0; j < 12; j++) { seed = seed * 1103515245u + 12345u; g += (seed >> 16 & 0x7fff) / 32768.0 - 0.5; }
            wall_sum_add(&s, &f, (float)(pin_mv(w, rms, tau, at * T_S) + noise_mv * g));
        }
        float a;
        if (wall_close(&c, &s, trim, &a) == WALL_OK && k > 60) { *lo = fmin(*lo, a); *hi = fmax(*hi, a); }
    }
}
/* One half line cycle at 8 kS/s of a sine at the pin, on its own idle and scale, clamped to the supply. The two samples before
 * the half fill the correction, as the running stream does. */
static wall_sum_t half(double rms_a, unsigned which, double idle_mv, double scale, double phase_us)
{
    wall_sum_t s = {0};
    wall_unfilter_t f = {0};
    for (int k = -2; k < 67; k++) {
        double t = (which & 1u ? 8333.0 : 0.0) + k * T_S * 1e6 + phase_us;
        double mv = idle_mv + scale * (pin_mv(&SINE, rms_a, 1, t * 1e-6) - IDLE_MV);
        wall_sum_add(&s, &f, (float)fmin(fmax(mv, 0), 3100));
    }
    return s;
}
static wall_state_t feed(wall_t *w, double rms, double idle, double scale, unsigned halves, float *a)
{
    wall_state_t st = WALL_NO_DATA;
    for (unsigned k = 0; k < halves; k++) {
        wall_sum_t s = half(rms, k, idle, scale, 40);
        st = wall_close(w, &s, 0, a);
    }
    return st;
}
static void test_reads_rms(void)
{
    for (double i = 0; i <= 16.5; i += 1.5) {
        wall_t w = {0};
        float a = -1;
        assert(feed(&w, i, IDLE_MV, 1, 4, &a) == WALL_OK && NEAR(a, i, 0.02 * i + 0.02));
    }
    /* The idle level is measured, not assumed: 5 % resistor and supply spread do not move the reading. */
    wall_t w = {0};
    float a;
    assert(feed(&w, 10, IDLE_MV + 70, 1, 4, &a) == WALL_OK && NEAR(a, 10, 0.2));
    wall_sum_t s = half(10, 0, IDLE_MV + 70, 1, 0);
    assert(wall_close(&w, &s, 1.03f, &a) == WALL_OK && NEAR(a, 10.3, 0.25)); /* one-point gain trim */
    tests++;
}
/* The mean is only the idle level over a whole line cycle: one half alone is not a reading. */
static void test_needs_two_halves(void)
{
    wall_t w = {0};
    float a = 5;
    wall_sum_t s = half(10, 0, IDLE_MV, 1, 0);
    assert(wall_close(&w, &s, 0, &a) == WALL_NO_DATA && isnan(a));
    s = half(10, 1, IDLE_MV, 1, 0);
    assert(wall_close(&w, &s, 0, &a) == WALL_OK && NEAR(a, 10, 0.2));
    s = (wall_sum_t){0};                                  /* the ADC stopped */
    assert(wall_close(&w, &s, 0, &a) == WALL_NO_DATA && isnan(a));
    s = half(10, 1, IDLE_MV, 1, 0);                       /* and the half before a gap is not reused */
    assert(wall_close(&w, &s, 0, &a) == WALL_NO_DATA);
    wall_unfilter_t f = {0};
    wall_sum_add(&s, &f, NAN);
    assert(wall_close(&w, &s, 0, &a) == WALL_NO_DATA);
    tests++;
}
/* The controller closes a half up to 0.8 ms late, by a different amount each time. The current is near zero there, so the
 * reading must not move: 1 % of jitter costs the loop several percent of power. */
static void test_steady_with_uneven_windows(void)
{
    static const unsigned late[] = {0, 5, 1, 6, 3, 0, 6, 2, 4};
    wall_t w = {0};
    wall_unfilter_t f = {0};
    float a, lo = 99, hi = 0;
    unsigned at = 0;                                      /* sample number since the start, 8 kS/s */
    for (unsigned k = 0; k < 300; k++) {
        unsigned end = (unsigned)((k + 1) * 8333.3e-6 / T_S) + late[k % 9];
        wall_sum_t s = {0};
        for (; at < end; at++)
            wall_sum_add(&s, &f, (float)pin_mv(&SINE, 14, 1, at * T_S));
        if (wall_close(&w, &s, 0, &a) == WALL_OK && k > 60) { lo = fminf(lo, a); hi = fmaxf(hi, a); }
    }
    assert(lo > 14 * 0.99 && hi < 14 * 1.01 && hi - lo < 14 * 0.008);
    tests++;
}
static void test_sensor_faults(void)
{
    wall_t w = {0};
    float a;
    assert(feed(&w, 0, 3100, 1, 4, &a) == WALL_UNPLUGGED && isnan(a)); /* pulled up to the supply */
    assert(feed(&w, 0, 0, 1, 4, &a) == WALL_UNPLUGGED);                /* shorted */
    assert(feed(&w, 0, IDLE_MV + 201, 1, 4, &a) == WALL_UNPLUGGED);
    assert(feed(&w, 0, IDLE_MV - 201, 1, 4, &a) == WALL_UNPLUGGED);
    assert(feed(&w, 16.6, IDLE_MV, 1, 4, &a) == WALL_OK);
    assert(feed(&w, 24, IDLE_MV, 1, 4, &a) == WALL_CLIPPED && isnan(a)); /* off the ADC's scale: never a low reading */
    tests++;
}
static void test_bound(void)
{
    /* sensor x 1.02; the estimate less its 10 % error, plus the fixed load, is a floor under it */
    assert(NEAR(wall_bound(10, true, 10, 0.3f, 0.10f), 10.2, 1e-4));
    assert(NEAR(wall_bound(2, true, 10, 0.3f, 0.10f), 9.3, 1e-4));
    assert(NEAR(wall_bound(0, true, 0, 0.3f, 0.10f), 0.3, 1e-4));
    assert(NEAR(wall_bound(10, false, 10, 0.3f, 0.10f), 10.3, 1e-4)); /* never compared with a meter */
    tests++;
}
static void test_disagreement(void)
{
    /* broken winding: reads zero while the estimate says power flows */
    assert(wall_disagrees(0.02f, 6, 0.3f, 0.10f, 6.9f));
    assert(wall_disagrees(4, 8, 0.3f, 0.10f, 9.1f));
    assert(!wall_disagrees(6.6f, 7, 0.3f, 0.10f, 8.0f));
    /* one of the two 100 ohm loads open: reads double */
    assert(wall_disagrees(14, 6.7f, 0.3f, 0.10f, 7.7f));
    assert(!wall_disagrees(7.6f, 6.7f, 0.3f, 0.10f, 7.7f));
    /* too little current to judge: idle, and the filter capacitors' 1 A */
    assert(!wall_disagrees(0, 0, 0.3f, 0.10f, 0.3f));
    assert(!wall_disagrees(1.2f, 0, 0.3f, 0.10f, 0.3f));
    assert(!wall_disagrees(0.5f, 1.5f, 0.3f, 0.10f, 2.0f));
    /* Every true current from 3 to 15 A with the estimate up to 10 % off and the sensor 3 % off agrees. */
    for (double i = 3; i <= 15; i += 0.5)
        for (int e = -1; e <= 1; e++)
            for (int g = -1; g <= 1; g++) {
                float ps = (float)((i - 0.3) * (1 + 0.10 * e));
                assert(!wall_disagrees((float)(i * (1 + 0.03 * g)), ps, 0.3f, 0.10f, ps * 1.1f + 0.3f));
            }
    tests++;
}
/* H1: the outlet's 15 A is true rms, whatever the waveform. One trim, taken on a sine with the same capacitor, must hold for
 * every shape: within 0.6 % with the nominal capacitor, 1.6 % with one 10 % off. The filter alone hides up to 6 % of these. */
static void test_distorted_current(void)
{
    for (int c = -1; c <= 1; c++) {
        double lo, hi, tau = 1 + 0.1 * c, tol = c ? 0.016 : 0.006;
        read_shape(&SINE, 12, tau, 0, 0, &lo, &hi);
        float trim = (float)(12 * 2 / (lo + hi));
        for (unsigned k = 0; k < SHAPE_N; k++) {
            read_shape(&SHAPES[k], 15.05, tau, trim, 0, &lo, &hi);
            printf("  capacitor %+3d %%  true 15.05 A, read %.2f to %.2f A  %s\n", 10 * c, lo, hi, SHAPES[k].name);
            assert(lo > 15.05 * (1 - tol) && hi < 15.05 * (1 + tol));
        }
    }
    tests++;
}
/* The correction makes noise at the pin six times larger. It adds to the square, so it can only make the reading too high. */
static void test_noise_reads_high(void)
{
    double lo, hi;
    read_shape(&SINE, 15, 1, 0, 8, &lo, &hi);
    printf("  8 mV rms of noise on every sample: 15 A reads %.2f to %.2f A\n", lo, hi);
    assert(lo > 14.95 && hi < 15.3);
    read_shape(&SINE, 0, 1, 0, 8, &lo, &hi);
    assert(hi < 1.4);                                      /* and a dead sensor still reads far under any real load */
    tests++;
}
/* After a gap in the samples the first two only fill the correction; a bad sample spoils the half and nothing after it. */
static void test_gap(void)
{
    wall_unfilter_t f = {0};
    wall_sum_t s = {0};
    wall_sum_add(&s, &f, 1540);
    wall_sum_add(&s, &f, 1700);
    assert(s.n == 0 && s.hi == 1700);
    wall_sum_add(&s, &f, 1860);                            /* 160 mV a sample: 1700 + 8.1 x 160 */
    assert(s.n == 1 && NEAR(s.sum, 160 + 1.0103e-3 * 160 / T_S, 0.5) && !s.invalid);
    wall_sum_add(&s, &f, NAN);
    assert(s.invalid && f.have == 0);
    s = (wall_sum_t){0};
    for (int k = 0; k < 10; k++) wall_sum_add(&s, &f, 1600);
    assert(!s.invalid && s.n == 8 && NEAR(s.sum, 480, 0.1));
    f = (wall_unfilter_t){.fs_hz = 7300};                  /* any slower clock */
    s = (wall_sum_t){0};
    wall_sum_add(&s, &f, 1540); wall_sum_add(&s, &f, 1540); wall_sum_add(&s, &f, 1640);
    assert(NEAR(s.sum, 0.5 * 1.0103e-3 * 7300 * 100, 0.5));
    tests++;
}
/* The correction must know the rate that is there, not the one that was asked for: a sine reads 0.12 % low otherwise, and up to
 * 0.4 % (1.7 % of a third harmonic) at the bench shadow's clocks. */
static double read_rate(double hz, float told_hz)
{
    wall_t c = {0};
    wall_unfilter_t f = {.fs_hz = told_hz};
    unsigned at = 0, n = 0;
    double sum = 0;
    for (unsigned k = 0; k < 400; k++) {
        wall_sum_t s = {0};
        for (; at < (k + 1) / 120.0 * hz; at++) wall_sum_add(&s, &f, (float)pin_mv(&SINE, 12, 1, at / hz));
        float a;
        if (wall_close(&c, &s, 0, &a) == WALL_OK && k > 100) { sum += a; n++; }
    }
    return sum / n;
}
static void test_real_sampling_rate(void)
{
    double r = read_rate(2.5e6 / 31 / 10, 0);
    printf("  12 A sine at the real 8064.5 S/s reads %.4f A\n", r);
    assert(NEAR(r, 12, 0.006));
    assert(NEAR(wall_fs_hz(80000), 8064.516, 0.01) && NEAR(WALL_FS_HZ, wall_fs_hz(80000), 0.1));
    static const struct { uint32_t ask; int interval; } clk[] = {{80000, 31}, {79000, 31}, {78125, 32}, {76000, 32}, {75000, 33}, {72125, 34}};
    for (unsigned k = 0; k < sizeof clk / sizeof clk[0]; k++) {
        assert(NEAR(wall_fs_hz(clk[k].ask), 2.5e5 / clk[k].interval, 0.01));
        assert(NEAR(read_rate(2.5e5 / clk[k].interval, wall_fs_hz(clk[k].ask)), 12, 0.006));
    }
    assert(wall_fs_hz(0) == WALL_FS_HZ);
    tests++;
}
/* The driver keeps four frames of 64 results and throws the next one away without an error. A line cycle with such a hole must
 * give no reading: at the crest it reads 4 to 5 % low. drop_us: when in the 70th cycle. */
static void lost_frame(double drop_us, double *lo, double *hi, unsigned *none)
{
    enum { FRAME = 64, POOL = 4 };
    wall_t c = {0};
    wall_unfilter_t f = {0};
    wall_sum_t half = {0};
    wall_gap_t gap = {0};
    const double ts = T_S / 10;
    const unsigned lost = (unsigned)((70 / 60.0 + drop_us * 1e-6) / (FRAME * ts));
    unsigned closed = 0;
    *lo = 1e9; *hi = 0; *none = 0;
    for (unsigned fr = 0; fr < 90 / 60.0 / (FRAME * ts); fr++) {
        if (fr == lost) continue;
        /* The driver counts the loss when it happens: the task still has the pool's four older frames to read. */
        uint32_t lost_n = fr + POOL >= lost;
        wall_sum_t s = {0};
        for (unsigned r = fr * FRAME; r < (fr + 1) * FRAME; r++)
            if (r % 10 == 8) wall_sum_add(&s, &f, (float)pin_mv(&SINE, 14.3, 1, r * ts));
        if (wall_gap(&gap, lost_n)) { s.invalid = true; f.have = 0; }
        wall_sum_merge(&half, &s);
        if ((fr + 1) * FRAME * ts < (closed + 1) / 120.0) continue;
        float a;
        wall_state_t st = wall_close(&c, &half, 0, &a);
        half = (wall_sum_t){0};
        closed++;
        if (closed < 100) continue;
        if (st == WALL_OK) { *lo = fmin(*lo, a); *hi = fmax(*hi, a); } else (*none)++;
    }
}
static void test_lost_frame(void)
{
    double worst_lo = 99, worst_hi = 0;
    unsigned most = 0;
    for (double us = 0; us < 16667; us += 400) {
        double lo, hi;
        unsigned none;
        lost_frame(us, &lo, &hi, &none);
        worst_lo = fmin(worst_lo, lo); worst_hi = fmax(worst_hi, hi);
        if (none > most) most = none;
    }
    printf("  a lost ADC frame, true 14.30 A: read %.2f to %.2f A, up to %u halves without a reading\n", worst_lo, worst_hi, most);
    /* The first reading after it starts the sample count anew, so it is a little less even. Low is the side that matters. */
    assert(worst_lo > 14.3 * 0.995 && worst_hi < 14.3 * 1.012 && most >= 2 && most < WALL_FAULT_HALVES / 2);
    tests++;
}
int main(void)
{
    test_reads_rms();
    test_needs_two_halves();
    test_steady_with_uneven_windows();
    test_sensor_faults();
    test_bound();
    test_disagreement();
    test_distorted_current();
    test_noise_reads_high();
    test_gap();
    test_real_sampling_rate();
    test_lost_frame();
    printf("wall current: %u tests passed\n", tests);
    return 0;
}
