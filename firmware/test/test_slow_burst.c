/* slow_burst.h: less than the stage can give steadily, slowly on and off. */
#include <math.h>
#include <stdio.h>
#include "unity/unity.h"
#include "../components/control/slow_burst.h"

void setUp(void) {}
void tearDown(void) {}

typedef struct { int starts; float shortest_on, shortest_off, mean_w; } run_t;
/* the pan draws `least` at the least, and exactly what is asked above that */
static run_t run(float least, float ask, float most, int periods)
{
    slow_burst_t b;
    slow_burst_init(&b);
    run_t r = {.shortest_on = 1e9f, .shortest_off = 1e9f};
    float drew = 0.0f, on = 0.0f, off = 0.0f;
    double j = 0.0;
    for (int i = 0; i < periods; i++) {
        const float w = slow_burst_step(&b, 0.1f, ask, most, drew);
        TEST_ASSERT_TRUE(w <= most + 0.01f);
        if (w > 0.0f && drew <= 0.0f) {
            r.starts++;
            if (r.starts > 1) r.shortest_off = fminf(r.shortest_off, off);
            on = 0.0f;
        }
        if (w <= 0.0f && drew > 0.0f) {
            r.shortest_on = fminf(r.shortest_on, on);
            off = 0.0f;
        }
        drew = w > 0.0f ? fmaxf(w, least) : 0.0f;
        *(w > 0.0f ? &on : &off) += 0.1f;
        j += 0.1 * (double)drew;
    }
    r.mean_w = (float)(j / (0.1 * periods));
    return r;
}

static void test_the_mean_is_right_and_it_is_slow(void)
{
    static const float least[] = {113.0f, 180.0f, 252.0f};
    for (int l = 0; l < 3; l++) for (float ask = 10.0f; ask < 175.0f; ask += 10.0f) {
        if (ask >= least[l]) continue; /* such a pan takes it steadily */
        const run_t r = run(least[l], ask, 1800.0f, 72000);
        TEST_ASSERT_FLOAT_WITHIN(0.5f + 0.01f * ask, ask, r.mean_w);
        TEST_ASSERT_TRUE(r.shortest_on >= 2.3f); /* a lifted pan is noticed in 2 s */
        TEST_ASSERT_TRUE(r.shortest_off >= SLOW_BURST_OFF_S - 0.15f);
        TEST_ASSERT_TRUE(r.starts <= 2 * 600);
    }
}
/* A limit under the least power is never passed on as more, though the stage cannot give so little: what is asked of it stays true. */
static void test_a_low_limit_stays_the_limit(void)
{
    for (float most = 20.0f; most < 180.0f; most += 20.0f) for (float ask = 20.0f; ask <= 200.0f; ask += 60.0f) TEST_ASSERT_TRUE(run(113.0f, ask, most, 6000).mean_w > 0.0f);
}
static void test_from_the_least_on_it_does_nothing(void)
{
    slow_burst_t b;
    slow_burst_init(&b);
    for (int i = 0; i < 1000; i++) {
        const float ask = 180.0f + (float)(i * 37 % 1620);
        TEST_ASSERT_EQUAL_FLOAT(ask, slow_burst_step(&b, 0.1f, ask, 1800.0f, ask));
    }
}
/* A limit, a stop: 0 in the same call, whatever is owed; and 0 for as long as it holds, then for the rest of the 3 s. */
static void test_a_cut_is_not_delayed(void)
{
    static const float zero[] = {0.0f, -5.0f, NAN};
    for (int z = 0; z < 3; z++) for (int before = 1; before < 40; before++) {
        slow_burst_t b;
        slow_burst_init(&b);
        for (int i = 0; i < before; i++) TEST_ASSERT_TRUE(slow_burst_step(&b, 0.1f, 100.0f, 1800.0f, 113.0f) > 0.0f);
        TEST_ASSERT_EQUAL_FLOAT(0.0f, slow_burst_step(&b, 0.1f, 1800.0f, zero[z], 180.0f));
        for (int i = 0; i < 28; i++) TEST_ASSERT_EQUAL_FLOAT(0.0f, slow_burst_step(&b, 0.1f, 1800.0f, 1800.0f, 0.0f));
        float w = 0.0f;
        for (int i = 0; i < 3; i++) w = slow_burst_step(&b, 0.1f, 1800.0f, 1800.0f, 0.0f);
        TEST_ASSERT_EQUAL_FLOAT(1800.0f, w);
    }
}
static void test_taken_away_after_the_step(void)
{
    slow_burst_t b;
    slow_burst_init(&b);
    TEST_ASSERT_TRUE(slow_burst_step(&b, 0.1f, 1800.0f, 1800.0f, 0.0f) > 0.0f);
    slow_burst_cut(&b);
    int n = 0;
    while (slow_burst_step(&b, 0.1f, 1800.0f, 1800.0f, 0.0f) <= 0.0f) {
        slow_burst_cut(&b); /* again and again: the time still runs */
        TEST_ASSERT_TRUE(++n < 31);
    }
    TEST_ASSERT_TRUE(n >= 28);
}
/* The loop's own 0 for a period is noise; one that lasts ends the heat within 7 s, also if the reading of the power is dead. */
static void test_the_loops_own_zero(void)
{
    static const float drew[] = {252.0f, 180.0f, 113.0f, 0.0f, NAN};
    for (int d = 0; d < 5; d++) {
        slow_burst_t b;
        slow_burst_init(&b);
        for (int i = 0; i < 100; i++) TEST_ASSERT_TRUE(slow_burst_step(&b, 0.1f, i % 3 ? 400.0f : 0.0f, 1800.0f, 270.0f) >= SLOW_BURST_LEAST_W);
        int n = 0;
        for (float w; (w = slow_burst_step(&b, 0.1f, 0.0f, 1800.0f, drew[d])) > 0.0f; n++) {
            TEST_ASSERT_EQUAL_FLOAT(SLOW_BURST_LEAST_W, w); /* and at the least power, no more */
            TEST_ASSERT_TRUE(n < 70);
        }
    }
}
/* What the dry-pan guard does at its limit: 180 W allowed, none, 180 W, ... every tenth of a second. */
static void test_a_limit_that_flickers(void)
{
    slow_burst_t b;
    slow_burst_init(&b);
    int starts = 0;
    float was = 0.0f;
    for (int i = 0; i < 36000; i++) {
        const float w = slow_burst_step(&b, 0.1f, 1000.0f, i & 1 ? 0.0f : 180.0f, was);
        if (i & 1) TEST_ASSERT_EQUAL_FLOAT(0.0f, w);
        starts += w > 0.0f && was <= 0.0f;
        was = w;
    }
    TEST_ASSERT_TRUE(starts <= 1200 && starts > 1000);
}
/* A pan lifted off draws 20 W: the stage has to stay on for the 2 s in which it finds that out. */
static void test_a_lifted_pan_is_looked_at_long_enough(void)
{
    for (float ask = 5.0f; ask < 175.0f; ask += 5.0f) {
        slow_burst_t b;
        slow_burst_init(&b);
        int on = 0, longest = 0;
        float w = 0.0f;
        for (int i = 0; i < 1500; i++) {
            w = slow_burst_step(&b, 0.1f, ask, 1800.0f, w > 0.0f ? 20.0f : 0.0f);
            on = w > 0.0f ? on + 1 : 0;
            longest = on > longest ? on : longest;
        }
        TEST_ASSERT_TRUE(longest >= 30);
    }
}

/* A check that times its own heat gets it as asked, at once, on and off; what follows it is slow again. */
static void test_a_check_is_not_held_up(void)
{
    slow_burst_t b;
    slow_burst_init(&b);
    for (int i = 0; i < 50; i++) (void)slow_burst_step(&b, 0.1f, 100.0f, 1800.0f, 180.0f);
    slow_burst_follow(&b, 0.0f);
    TEST_ASSERT_FALSE(b.on);
    slow_burst_follow(&b, 700.0f);
    TEST_ASSERT_TRUE(b.on && b.owed_j == 0.0f);
    TEST_ASSERT_EQUAL_FLOAT(700.0f, slow_burst_step(&b, 0.1f, 700.0f, 1800.0f, 700.0f)); /* no gap where the check ends */
    slow_burst_follow(&b, 0.0f);
    int n = 0;
    while (slow_burst_step(&b, 0.1f, 700.0f, 1800.0f, 0.0f) <= 0.0f) TEST_ASSERT_TRUE(++n < 31);
    TEST_ASSERT_TRUE(n >= 28);
}

int main(void)
{
    UnityBegin("test_slow_burst.c");
    RUN_TEST(test_the_mean_is_right_and_it_is_slow);
    RUN_TEST(test_a_low_limit_stays_the_limit);
    RUN_TEST(test_from_the_least_on_it_does_nothing);
    RUN_TEST(test_a_cut_is_not_delayed);
    RUN_TEST(test_a_check_is_not_held_up);
    RUN_TEST(test_taken_away_after_the_step);
    RUN_TEST(test_the_loops_own_zero);
    RUN_TEST(test_a_limit_that_flickers);
    RUN_TEST(test_a_lifted_pan_is_looked_at_long_enough);
    return UnityEnd();
}
