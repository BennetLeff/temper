/* The probe's loop alone: limits, lost probe, probe on the counter. The closed loop is in test_bench_cooker.c. */
#include <math.h>
#include <stdio.h>
#include "unity/unity.h"
#include "../components/control/probe_loop.h"

static probe_loop_t p;
static uint32_t now;
static float sp;
void setUp(void) { probe_loop_init(&p); now = 5000u; sp = -1.0f; }
void tearDown(void) {}
static probe_loop_status_t run(float s, float target, bool ok, float probe, float pan, float max)
{
    probe_loop_status_t r = PROBE_LOOP_OK;
    for (int n = (int)(s * 10 + 0.5f); n > 0 && r == PROBE_LOOP_OK; n--) {
        now += 100u;
        r = probe_loop_step(&p, target, ok, probe, pan, 30.0f, max, now, &sp);
    }
    return r;
}
static void test_cold_liquid_asks_for_the_hottest_allowed_pan(void)
{
    TEST_ASSERT_EQUAL_INT(PROBE_LOOP_OK, run(1, 60.0f, true, 20.0f, 30.0f, 250.0f));
    TEST_ASSERT_EQUAL_FLOAT(110.0f, sp);
    run(1, 60.0f, true, 20.0f, 30.0f, 100.0f);
    TEST_ASSERT_EQUAL_FLOAT(100.0f, sp);
}
static void test_liquid_too_hot_asks_for_less_than_target(void)
{
    run(1, 60.0f, true, 63.0f, 60.0f, 250.0f);
    TEST_ASSERT_TRUE(sp < 60.0f && sp >= 30.0f);
}
static void test_holds_against_losses(void)
{
    run(1, 60.0f, true, 59.5f, 60.0f, 250.0f);
    float first = sp;
    run(120, 60.0f, true, 59.5f, 60.0f, 250.0f);
    TEST_ASSERT_TRUE(sp > first + 1.0f);
}
static void test_no_wind_up_while_far_away(void)
{
    run(250, 60.0f, true, 20.0f, 50.0f, 250.0f);
    TEST_ASSERT_EQUAL_FLOAT(0.0f, p.integ_k);
}
static void test_eases_off_while_the_liquid_still_rises(void)
{
    float w = 50.0f;
    for (int i = 0; i < 600; i++, w += 0.01f) run(0.1f, 60.0f, true, w, 80.0f, 250.0f); /* 0.1 C/s, now at 56 */
    const float rising = sp;
    run(20, 60.0f, true, 56.0f, 80.0f, 250.0f);
    TEST_ASSERT_TRUE(rising < 60.0f && sp > 75.0f);
    run(20, 60.0f, true, 56.0f, 80.0f, 250.0f); /* 30 s without a new degree: it stopped rising */
    TEST_ASSERT_EQUAL_FLOAT(60.0f + PROBE_OVER_C, sp);
}
static void test_lost_probe(void)
{
    run(1, 60.0f, true, 40.0f, 60.0f, 250.0f);
    TEST_ASSERT_EQUAL_INT(PROBE_LOOP_OK, run(1, 60.0f, false, NAN, 60.0f, 250.0f)); /* a missed reading */
    TEST_ASSERT_TRUE(isfinite(sp));
    TEST_ASSERT_EQUAL_INT(PROBE_LOOP_LOST, run(3, 60.0f, false, NAN, 60.0f, 250.0f));
    TEST_ASSERT_TRUE(isnan(sp));
}
static void test_no_probe_at_the_start_never_heats(void)
{
    now += 100u;
    (void)probe_loop_step(&p, 60.0f, false, NAN, 25.0f, 30.0f, 250.0f, now, &sp);
    TEST_ASSERT_EQUAL_FLOAT(30.0f, sp); /* the lowest target until a reading arrives */
    TEST_ASSERT_EQUAL_INT(PROBE_LOOP_LOST, run(3, 60.0f, false, NAN, 25.0f, 250.0f));
}
static void test_nan_reading_is_no_reading(void)
{
    TEST_ASSERT_EQUAL_INT(PROBE_LOOP_LOST, run(3, 60.0f, true, NAN, 25.0f, 250.0f));
}
static void test_probe_on_the_counter(void)
{
    TEST_ASSERT_EQUAL_INT(PROBE_LOOP_OK, run(290, 60.0f, true, 24.0f, 108.0f, 250.0f));
    TEST_ASSERT_EQUAL_INT(PROBE_LOOP_NOT_IN_FOOD, run(20, 60.0f, true, 24.0f, 108.0f, 250.0f));
}
static void test_slow_pot_is_not_stopped(void)
{
    float w = 20.0f; /* 0.3 C a minute: 20 kg at 540 W is twice that */
    for (int i = 0; i < 120; i++, w += 0.15f) TEST_ASSERT_EQUAL_INT(PROBE_LOOP_OK, run(30, 60.0f, true, w, 108.0f, 250.0f));
}
static void test_boil_below_target_is_not_stopped(void)
{   /* water boils at 95 C on a mountain: target 100 is never reached */
    TEST_ASSERT_EQUAL_INT(PROBE_LOOP_OK, run(290, 100.0f, true, 95.0f, 110.0f, 250.0f));
    TEST_ASSERT_FALSE(p.reached);
    TEST_ASSERT_EQUAL_INT(PROBE_LOOP_OK, run(610, 100.0f, true, 95.0f, 110.0f, 250.0f));
    TEST_ASSERT_TRUE(p.reached); /* as warm as it gets: the timer runs */
}
static void test_reached_latches(void)
{
    run(1, 60.0f, true, 58.5f, 70.0f, 250.0f);
    TEST_ASSERT_FALSE(p.reached);
    run(1, 60.0f, true, 59.1f, 70.0f, 250.0f);
    run(1, 60.0f, true, 50.0f, 70.0f, 250.0f);
    TEST_ASSERT_TRUE(p.reached);
}
static void test_too_hot_for_the_probe(void)
{
    TEST_ASSERT_EQUAL_INT(PROBE_LOOP_OK, run(1, 200.0f, true, 249.0f, 200.0f, 250.0f));
    TEST_ASSERT_EQUAL_INT(PROBE_LOOP_TOO_HOT, run(0.1f, 200.0f, true, 251.0f, 200.0f, 250.0f)); /* at once */
    TEST_ASSERT_TRUE(isnan(sp));
}
static void test_time_limit(void)
{   /* a wet plug that reads 90 C for ever, target 95 */
    TEST_ASSERT_EQUAL_INT(PROBE_LOOP_OK, run(PROBE_COOK_MAX_MS / 1000u - 1, 95.0f, true, 90.0f, 100.0f, 250.0f));
    TEST_ASSERT_EQUAL_INT(PROBE_LOOP_TIME_OUT, run(3, 95.0f, true, 90.0f, 100.0f, 250.0f));
    TEST_ASSERT_TRUE(isnan(sp));
    setUp();
    p.timer_ms = 60u * 60u * 1000u; /* an hour's timer comes on top */
    TEST_ASSERT_EQUAL_INT(PROBE_LOOP_OK, run(PROBE_COOK_MAX_MS / 1000u + 3590, 95.0f, true, 90.0f, 100.0f, 250.0f));
    TEST_ASSERT_EQUAL_INT(PROBE_LOOP_TIME_OUT, run(20, 95.0f, true, 90.0f, 100.0f, 250.0f));
}
/* Held at 60 for ten minutes with the pan at 62, then the reading falls to `to`, a kelvin in s seconds. Highest pan target from then on. */
static float after_a_fall(float to, float s)
{
    setUp();
    run(60, 60.0f, true, 60.0f, 62.0f, 250.0f);
    for (int k = 0; k < 600; k++) run(1, 60.0f, true, 59.9f, 62.0f, 250.0f);
    float w = 59.9f, most = 0.0f;
    for (int k = 0; k < 6000 && run(0.1f, 60.0f, true, w, 62.0f, 250.0f) == PROBE_LOOP_OK; k++) {
        w = fmaxf(to, w - 0.1f / s);
        if (w <= 58.9f) most = fmaxf(most, sp); /* from one kelvin down */
    }
    return most;
}
static void test_a_fall_asks_for_no_more_heat(void)
{
    static const float TO[] = {58.5f, 55.0f, 50.0f, 40.0f, 25.0f, 5.0f}, S[] = {0.05f, 1.0f, 10.0f, 60.0f};
    for (int a = 0; a < 6; a++)
        for (int b = 0; b < 4; b++) {
            const float most = after_a_fall(TO[a], S[b]);
            if (most > 66.0f) printf("to %.1f, %.2f s a K: pan target %.1f\n", (double)TO[a], (double)S[b], (double)most);
            TEST_ASSERT_TRUE(most <= 66.0f); /* 60.8 to 62 before it; the first kelvin still counts as cooling */
        }
}
static void test_a_reading_just_under_the_target_cannot_wind_up(void)
{
    run(60, 60.0f, true, 60.0f, 62.0f, 250.0f);
    run(7200, 60.0f, true, 59.4f, 62.0f, 250.0f);
    TEST_ASSERT_TRUE(sp <= 60.0f + PROBE_OVER_C);
}
static void test_a_fall_starts_no_clock_over(void)
{   /* a slowly cooling probe: a kelvin every 20 s, for ever. Stopped two minutes after it got to 10 K off */
    run(600, 60.0f, true, 60.0f, 85.0f, 250.0f);
    float w = 60.0f;
    int k = 0;
    while (k < 2000 && run(1, 60.0f, true, w, 85.0f, 250.0f) == PROBE_LOOP_OK) { w -= 0.05f; k++; }
    TEST_ASSERT_TRUE(k > 100 && k <= 260);
}
/* Down, then the target turned down and up again: still down. The air over the pot is at 50. */
static void test_a_new_target_does_not_make_a_fallen_probe_well(void)
{
    run(600, 60.0f, true, 60.0f, 62.0f, 250.0f);
    run(60, 60.0f, true, 50.0f, 62.0f, 250.0f);
    TEST_ASSERT_TRUE(p.fell);
    run(30, 50.0f, true, 50.0f, 62.0f, 250.0f);
    TEST_ASSERT_TRUE(p.fell);
    for (int k = 0; k < 600; k++) {
        run(1, 60.0f, true, 50.0f + 0.005f * (float)k, 62.0f, 250.0f);
        TEST_ASSERT_TRUE(sp <= 60.0f + PROBE_OVER_C);
    }
    run(5, 60.0f, true, 59.5f, 62.0f, 250.0f); /* back in the food */
    TEST_ASSERT_FALSE(p.fell);
    /* food that cools by itself to a lowered target has not fallen */
    setUp();
    run(600, 60.0f, true, 60.0f, 62.0f, 250.0f);
    for (float c = 60.0f; c > 50.0f; c -= 0.02f) { run(1, 50.0f, true, c, 55.0f, 250.0f); TEST_ASSERT_FALSE(p.fell); }
    run(5, 60.0f, true, 50.0f, 55.0f, 250.0f);
    TEST_ASSERT_TRUE(!p.fell && sp > 60.0f + PROBE_OVER_C);
}
static void test_doubt(void)
{
    run(600, 60.0f, true, 60.0f, 62.0f, 250.0f);
    run(119, 60.0f, true, 55.0f, 62.0f, 250.0f);
    TEST_ASSERT_FALSE(probe_loop_doubt(&p, now));
    run(3, 60.0f, true, 55.0f, 62.0f, 250.0f);
    TEST_ASSERT_TRUE(probe_loop_doubt(&p, now));
    run(1, 60.0f, true, 59.5f, 62.0f, 250.0f);
    TEST_ASSERT_FALSE(probe_loop_doubt(&p, now));
}
static void test_full_heat_again_after_cold_food_and_for_a_new_target(void)
{
    run(600, 60.0f, true, 60.0f, 62.0f, 250.0f);
    run(30, 60.0f, true, 45.0f, 62.0f, 250.0f);
    for (float w = 45.0f; w < 59.6f; w += 0.05f) run(1, 60.0f, true, w, 66.0f, 250.0f);
    TEST_ASSERT_FALSE(p.fell);
    run(60, 60.0f, true, 60.0f, 62.0f, 250.0f);
    run(1, 80.0f, true, 60.0f, 62.0f, 250.0f); /* the knob asks for more */
    TEST_ASSERT_EQUAL_FLOAT(130.0f, sp);
    for (float w = 60.0f; w < 65.0f; w += 0.1f) run(1, 80.0f, true, w, 90.0f, 250.0f);
    TEST_ASSERT_EQUAL_FLOAT(130.0f, sp);
    run(600, 50.0f, true, 62.0f, 50.0f, 250.0f); /* less: the food cools down to it. That is no fall */
    for (float w = 62.0f; w > 50.0f; w -= 0.05f) { run(1, 50.0f, true, w, 50.0f, 250.0f); TEST_ASSERT_FALSE(p.fell); }
}
static void test_on_the_way_up(void)
{   /* 20 to 45 C at 0.3 K a second, then the reading stops there, creeps on, or falls by 2 K */
    static const float RATE[] = {0.0f, 0.005f, -0.05f};
    for (int k = 0; k < 3; k++) {
        setUp();
        float w = 20.0f;
        for (; w < 45.0f; w += 0.03f) run(0.1f, 60.0f, true, w, 90.0f, 250.0f);
        TEST_ASSERT_EQUAL_FLOAT(110.0f, fmaxf(sp, 110.0f)); /* never held down on the way */
        TEST_ASSERT_FALSE(p.stalled);
        const float from = w;
        run(16, 60.0f, true, w, 90.0f, 250.0f);
        for (int s = 0; s < 250; s++) {
            w = fmaxf(from - 2.0f, w + RATE[k]);
            run(1, 60.0f, true, w, 90.0f, 250.0f);
            TEST_ASSERT_TRUE(sp <= 60.0f + PROBE_OVER_C);
        }
    }
}
/* Whatever the probe says, true or not: never a pan target over the pan's own limit, nor over the food's target + 50. */
/* What earlier steps of the same cook used up counts, their timers do not, and a new loop has used nothing. */
static void test_the_whole_cook_has_one_time_limit(void)
{
    setUp();
    TEST_ASSERT_EQUAL_UINT32(0u, probe_loop_used_ms(&p));
    p.used_ms = 3u * 3600000u;
    TEST_ASSERT_EQUAL_INT(PROBE_LOOP_OK, run(3590, 95.0f, true, 90.0f, 100.0f, 250.0f));
    TEST_ASSERT_TRUE(probe_loop_used_ms(&p) > 14385000u && probe_loop_used_ms(&p) <= 14390000u);
    TEST_ASSERT_EQUAL_INT(PROBE_LOOP_TIME_OUT, run(30, 95.0f, true, 90.0f, 100.0f, 250.0f));
    setUp();
    p.used_ms = 3u * 3600000u;
    p.timer_ms = 3600000u;
    TEST_ASSERT_EQUAL_INT(PROBE_LOOP_OK, run(3500, 95.0f, true, 90.0f, 100.0f, 250.0f));
    TEST_ASSERT_EQUAL_UINT32(3u * 3600000u, probe_loop_used_ms(&p)); /* all of it under the timer */
    TEST_ASSERT_EQUAL_INT(PROBE_LOOP_OK, run(3600, 95.0f, true, 90.0f, 100.0f, 250.0f));
    TEST_ASSERT_EQUAL_INT(PROBE_LOOP_TIME_OUT, run(200, 95.0f, true, 90.0f, 100.0f, 250.0f));
}
static void test_never_over_the_pans_limit(void)
{
    unsigned seed = 1u;
    for (int k = 0; k < 200000; k++) {
        seed = seed * 1103515245u + 12345u;
        const float probe = (float)(seed >> 16 & 0x3FFu) * 0.4f - 60.0f, max = k & 1 ? 100.0f : 130.0f;
        const float target = 40.0f + (float)(seed >> 8 & 63u);
        if (k % 50 == 0) probe_loop_init(&p);
        now += 100u;
        const probe_loop_status_t r = probe_loop_step(&p, target, (seed & 0x700000u) != 0u, probe, 60.0f, 30.0f, max, now, &sp);
        TEST_ASSERT_TRUE(r == PROBE_LOOP_OK ? sp <= max && sp <= target + PROBE_PAN_OVER_C : isnan(sp));
    }
}
int main(void)
{
    UnityBegin("test_probe_loop.c");
    RUN_TEST(test_cold_liquid_asks_for_the_hottest_allowed_pan);
    RUN_TEST(test_liquid_too_hot_asks_for_less_than_target);
    RUN_TEST(test_holds_against_losses);
    RUN_TEST(test_no_wind_up_while_far_away);
    RUN_TEST(test_eases_off_while_the_liquid_still_rises);
    RUN_TEST(test_lost_probe);
    RUN_TEST(test_no_probe_at_the_start_never_heats);
    RUN_TEST(test_nan_reading_is_no_reading);
    RUN_TEST(test_probe_on_the_counter);
    RUN_TEST(test_slow_pot_is_not_stopped);
    RUN_TEST(test_boil_below_target_is_not_stopped);
    RUN_TEST(test_reached_latches);
    RUN_TEST(test_too_hot_for_the_probe);
    RUN_TEST(test_time_limit);
    RUN_TEST(test_the_whole_cook_has_one_time_limit);
    RUN_TEST(test_a_fall_asks_for_no_more_heat);
    RUN_TEST(test_a_reading_just_under_the_target_cannot_wind_up);
    RUN_TEST(test_a_fall_starts_no_clock_over);
    RUN_TEST(test_a_new_target_does_not_make_a_fallen_probe_well);
    RUN_TEST(test_doubt);
    RUN_TEST(test_full_heat_again_after_cold_food_and_for_a_new_target);
    RUN_TEST(test_on_the_way_up);
    RUN_TEST(test_never_over_the_pans_limit);
    return UnityEnd();
}
