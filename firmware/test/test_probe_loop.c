/* The probe's loop alone: limits, lost probe, probe on the counter. The closed loop is in test_bench_cooker.c. */
#include <math.h>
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
    run(300, 60.0f, true, 56.0f, 80.0f, 250.0f);
    TEST_ASSERT_TRUE(rising < 60.0f && sp > 75.0f);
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
/* Whatever the probe says, true or not: never a pan target over the pan's own limit, nor over the food's target + 50. */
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
    RUN_TEST(test_never_over_the_pans_limit);
    return UnityEnd();
}
