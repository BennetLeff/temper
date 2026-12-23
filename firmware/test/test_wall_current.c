/* Wall-current sensor of power board s59 (wall_current.h): conversion, sensor faults, the bound and the cross-check. */
#include "wall_current.h"
#include <assert.h>
#include <math.h>
#include <stdio.h>
#define NEAR(a, b, tol) (fabs((double)(a) - (double)(b)) <= (tol))
#define IDLE_MV 1540.0f
#define MV_PER_A 45.0f
static unsigned tests;

/* One half line cycle at 8 kS/s of the pin: idle + slope x (offset-free sine), clamped to the supply. */
static wall_sum_t half(double rms_a, unsigned which, double idle_mv, double scale, double phase_us)
{
    wall_sum_t s = {0};
    for (unsigned k = 0; k < 67; k++) {
        double t = (which & 1u ? 8333.0 : 0.0) + k * 125.0 + phase_us;
        double mv = idle_mv + scale * MV_PER_A * rms_a * sqrt(2) * sin(6.283185307179586 * 60e-6 * t);
        wall_sum_add(&s, (float)fmin(fmax(mv, 0), 3100));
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
    wall_sum_add(&s, NAN);
    assert(wall_close(&w, &s, 0, &a) == WALL_NO_DATA);
    tests++;
}
/* The controller closes a half up to 0.8 ms late, by a different amount each time. The current is near zero there, so the
 * reading must not move: 1 % of jitter costs the loop several percent of power. */
static void test_steady_with_uneven_windows(void)
{
    static const unsigned late[] = {0, 5, 1, 6, 3, 0, 6, 2, 4};
    wall_t w = {0};
    float a, lo = 99, hi = 0;
    unsigned at = 0;                                      /* sample number since the start, 8 kS/s */
    for (unsigned k = 0; k < 300; k++) {
        unsigned end = (unsigned)((k + 1) * 8333.3 / 125) + late[k % 9];
        wall_sum_t s = {0};
        for (; at < end; at++)
            wall_sum_add(&s, (float)(IDLE_MV + MV_PER_A * 14 * sqrt(2) * sin(6.283185307179586 * 60 * at * 125e-6)));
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
    assert(NEAR(wall_bound(10, 10, 0.3f, 0.10f), 10.2, 1e-4));
    assert(NEAR(wall_bound(2, 10, 0.3f, 0.10f), 9.3, 1e-4));
    assert(NEAR(wall_bound(0, 0, 0.3f, 0.10f), 0.3, 1e-4));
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
int main(void)
{
    test_reads_rms();
    test_needs_two_halves();
    test_steady_with_uneven_windows();
    test_sensor_faults();
    test_bound();
    test_disagreement();
    printf("wall current: %u tests passed\n", tests);
    return 0;
}
