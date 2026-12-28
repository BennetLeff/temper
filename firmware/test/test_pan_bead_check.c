/**
 * @file test_pan_bead_check.c
 * @brief pan_bead_check.h, one behaviour a test, on made-up readings (the pan model is in test_sprung_cooker.c, group fading).
 */
#include "contact_check.h"
#include "pan_bead_check.h"
#include "pan_heat_watch.h"
#include "unity.h"
#include <math.h>

static pan_bead_check_t B;
static float part, least, set_c = 230.0f, power = 0.25f;
static int asked;
static bool lost;

void setUp(void)
{
    pan_bead_check_init(&B);
    set_c = 230.0f;
    power = 0.25f;
}
void tearDown(void) {}

/* s seconds, in which the reading and the bead go in a straight line to y1 and rim1 */
static void go(float s, float y0, float y1, float rim0, float rim1)
{
    const int n = (int)(s * 10.0f);
    asked = 0;
    least = 1.0f;
    lost = false;
    for (int i = 1; i <= n; i++) {
        const float f = (float)i / (float)n;
        part = pan_bead_check_step(&B, set_c, y0 + (y1 - y0) * f, true, rim0 + (rim1 - rim0) * f, power);
        if (part < least) least = part;
        asked += B.doubt;
        lost |= B.reads_glass;
    }
}
static void hold(void)
{
    go(200.0f, 150.0f, 230.0f, 160.0f, 200.0f);
    go(400.0f, 230.0f, 230.0f, 200.0f, 200.0f);
}

static void test_a_steady_hold_is_left_alone(void)
{
    hold();
    TEST_ASSERT_EQUAL_FLOAT(1.0f, least);
    go(600.0f, 230.0f, 230.0f, 200.0f, 204.0f);
    TEST_ASSERT_EQUAL_FLOAT(1.0f, least);
    TEST_ASSERT_EQUAL_INT(0, asked);
    TEST_ASSERT_FALSE(lost);
}
static void test_the_bead_rises_alone_no_power(void)
{
    hold();
    go(300.0f, 230.0f, 230.0f, 200.0f, 207.5f);
    TEST_ASSERT_TRUE(part < 0.9f);
    go(100.0f, 230.0f, 230.0f, 207.5f, 214.0f);
    TEST_ASSERT_EQUAL_FLOAT(0.0f, part);
}
static void test_the_bead_rises_alone_the_reading_is_tested_every_three_minutes(void)
{
    hold();
    go(60.0f, 230.0f, 230.0f, 200.0f, 208.0f);
    TEST_ASSERT_EQUAL_INT(1, asked);
    go(540.0f, 230.0f, 230.0f, 208.0f, 208.0f);
    TEST_ASSERT_EQUAL_INT(3, asked);
}
static void test_after_a_doubt_no_full_power(void)
{
    hold();
    go(100.0f, 230.0f, 230.0f, 200.0f, 212.0f);
    go(100.0f, 230.0f, 215.0f, 212.0f, 195.0f); /* cooler again: under its setting, the loop wants all it can get */
    TEST_ASSERT_FLOAT_WITHIN(0.02f, PBC_GENTLE * 0.25f, part);
    go(200.0f, 230.0f, 230.0f, 199.0f, 199.0f); /* steady at the setting */
    TEST_ASSERT_EQUAL_FLOAT(1.0f, part);
}
/* What holds 230 C is more than what holds 150: with the old limit the pan would never get there. No more than in proportion, and
 * no more for a poor contact that has only been waiting. */
static void test_a_higher_setting_after_a_doubt_gets_more_power(void)
{
    set_c = 150.0f;
    go(200.0f, 100.0f, 150.0f, 95.0f, 125.0f);
    go(400.0f, 150.0f, 150.0f, 125.0f, 125.0f);
    go(100.0f, 150.0f, 150.0f, 125.0f, 137.0f);
    go(100.0f, 150.0f, 140.0f, 137.0f, 120.0f);
    TEST_ASSERT_FLOAT_WITHIN(0.02f, PBC_GENTLE * 0.25f, part);
    go(1200.0f, 140.0f, 140.0f, 120.0f, 120.0f);
    TEST_ASSERT_FLOAT_WITHIN(0.02f, PBC_GENTLE * 0.25f, part);
    set_c = 230.0f;
    go(10.0f, 140.0f, 141.0f, 120.0f, 120.0f);
    TEST_ASSERT_FLOAT_WITHIN(0.02f, PBC_GENTLE * 0.25f * 205.0f / 125.0f, part);
}
static void test_after_a_doubt_a_limit_though_the_bead_cannot_be_read(void)
{
    hold();
    go(100.0f, 230.0f, 230.0f, 200.0f, 212.0f);
    TEST_ASSERT_FLOAT_WITHIN(0.02f, PBC_BLIND * 0.25f, pan_bead_check_step(&B, 230.0f, 100.0f, false, 92.0f, 0.0f));
    B.ref_part = 0.05f;
    TEST_ASSERT_FLOAT_WITHIN(0.001f, PBC_BLIND_LEAST, pan_bead_check_step(&B, 230.0f, 100.0f, false, 92.0f, 0.0f));
}
/* A probe cools a thin pan faster than the late bead: no doubt. (A false one cost 120 K in 2 of 1477 simulated holds.) */
static void test_a_pan_cooled_by_a_probe_is_no_doubt(void)
{
    go(200.0f, 150.0f, 221.0f, 160.0f, 198.0f);
    go(400.0f, 221.0f, 221.0f, 198.0f, 198.0f);
    go(100.0f, 221.0f, 230.0f, 198.0f, 206.0f);
    go(100.0f, 230.0f, 230.0f, 206.0f, 206.0f);
    go(30.0f, 230.0f, 217.0f, 206.0f, 205.0f);
    TEST_ASSERT_EQUAL_FLOAT(1.0f, least);
    TEST_ASSERT_EQUAL_INT(0, asked);
}
static void test_a_reading_no_hotter_than_the_glass_is_lost_contact(void)
{
    hold();
    go(60.0f, 215.0f, 215.0f, 208.0f, 208.0f);
    TEST_ASSERT_TRUE(lost);
}
static void test_cold_food_is_not_lost_contact(void)
{
    hold();
    go(120.0f, 195.0f, 195.0f, 192.0f, 192.0f);
    TEST_ASSERT_FALSE(lost);
}
static void test_five_minutes_no_hotter_than_the_glass_is_not_food(void)
{
    hold();
    go(120.0f, 230.0f, 195.0f, 200.0f, 195.0f);
    go(100.0f, 195.0f, 195.0f, 195.0f, 195.0f);
    TEST_ASSERT_FALSE(lost);
    go(300.0f, 195.0f, 195.0f, 195.0f, 195.0f);
    TEST_ASSERT_TRUE(lost);
}
/* On the way up the other checks judge the contact: here the retries kept a stuck reading from ever ending the cook. */
static void test_nothing_is_said_before_the_first_hold(void)
{
    go(300.0f, 64.0f, 64.0f, 95.0f, 130.0f);
    TEST_ASSERT_FALSE(lost);
    TEST_ASSERT_EQUAL_FLOAT(1.0f, least);
}
static void test_a_bead_that_cannot_be_read_takes_no_part(void)
{
    hold();
    TEST_ASSERT_EQUAL_FLOAT(1.0f, pan_bead_check_step(&B, 230.0f, 230.0f, false, 0.0f, 0.25f));
    TEST_ASSERT_FALSE(B.reads_glass);
    TEST_ASSERT_FALSE(B.doubt);
}

/* More power is more of the coil's own heat on the bead, not a hotter pan. */
static void test_the_coils_heat_is_no_doubt(void)
{
    hold();
    power = 0.75f;
    go(200.0f, 230.0f, 230.0f, 200.0f, 210.0f);
    TEST_ASSERT_EQUAL_FLOAT(1.0f, least);
    TEST_ASSERT_EQUAL_INT(0, asked);
}
static void test_another_setting_is_learned_again(void)
{
    hold();
    set_c = 200.0f;
    go(300.0f, 200.0f, 200.0f, 176.0f, 176.0f);
    TEST_ASSERT_EQUAL_FLOAT(1.0f, part);
    go(100.0f, 200.0f, 200.0f, 176.0f, 184.0f);
    TEST_ASSERT_TRUE(part < 0.6f);
}
/* Contact that is fading while the setting changes: the new hold is not taken for a good one. */
static void test_learning_again_does_not_hide_a_worse_contact(void)
{
    hold();
    set_c = 222.0f;
    go(200.0f, 222.0f, 222.0f, 209.0f, 209.0f); /* good contact: 192 to 197 */
    TEST_ASSERT_TRUE(part < 0.5f);
}
/* A bead this near the pan is no good hold: the pan was already losing contact when it was learned. */
static void test_a_hold_that_is_fading_already_is_not_learned_as_good(void)
{
    set_c = 230.0f;
    pan_bead_check_init(&B);
    go(600.0f, 230.0f, 230.0f, 217.5f, 217.5f);
    TEST_ASSERT_TRUE(part < 0.9f);
}
/* 4 K at each change of the setting. */
static void test_no_creeping_up_with_the_setting(void)
{
    hold();
    for (int i = 1; i <= 4; i++) {
        set_c = i & 1 ? 222.0f : 230.0f;
        go(200.0f, set_c, set_c, set_c - 30.0f + 4.0f * (float)i, set_c - 30.0f + 4.0f * (float)i);
    }
    TEST_ASSERT_TRUE(part < 0.1f);
}
/* Cooking by the food probe, the target moves a little at every step. */
static void test_a_target_that_moves_a_little_is_a_hold(void)
{
    go(200.0f, 150.0f, 230.0f, 160.0f, 200.0f);
    for (int i = 0; i < 400; i++) {
        set_c = 230.0f + 0.002f * (float)i;
        go(1.0f, 230.0f, 230.0f, 200.0f, 200.0f);
    }
    TEST_ASSERT_TRUE(B.learned);
    for (int i = 0; i < 200; i++) {
        set_c = 230.8f - 0.002f * (float)i;
        go(1.0f, 230.0f, 230.0f, 212.0f, 212.0f);
    }
    TEST_ASSERT_EQUAL_FLOAT(0.0f, part);
}
/* After food the pan may lie a little nearer to the glass. */
static void test_after_food_it_is_learned_again(void)
{
    hold();
    go(60.0f, 230.0f, 190.0f, 200.0f, 165.0f);
    go(200.0f, 190.0f, 230.0f, 165.0f, 204.0f);
    go(200.0f, 230.0f, 230.0f, 204.0f, 204.0f);
    go(100.0f, 230.0f, 230.0f, 204.0f, 207.0f);
    TEST_ASSERT_EQUAL_FLOAT(1.0f, least);
    TEST_ASSERT_EQUAL_INT(0, asked);
}
/* A retry can take a poor contact, which reads late, for a good one. */
static void test_after_lost_contact_no_full_power(void)
{
    hold();
    go(60.0f, 215.0f, 215.0f, 208.0f, 208.0f);
    go(60.0f, 180.0f, 180.0f, 140.0f, 140.0f);
    TEST_ASSERT_FALSE(B.learned);
    TEST_ASSERT_FLOAT_WITHIN(0.02f, PBC_GENTLE * 0.25f, part);
}
static void test_a_missing_reading_leaves_no_trace(void)
{
    hold();
    TEST_ASSERT_EQUAL_FLOAT(1.0f, pan_bead_check_step(&B, 230.0f, NAN, true, 200.0f, 0.25f));
    go(60.0f, 230.0f, 230.0f, 200.0f, 200.0f);
    TEST_ASSERT_EQUAL_FLOAT(1.0f, least);
    go(200.0f, 230.0f, 230.0f, 200.0f, 214.0f);
    TEST_ASSERT_EQUAL_FLOAT(0.0f, part);
}

/* contact_check.h: what the bead reports. */
static cc_t C;
static cc_event_t cc(int steps)
{
    cc_event_t e = CC_EVT_NONE;
    for (int i = 0; i < steps; i++) {
        cc_output_t o;
        cc_step(&C, 230.0f, 230.0f, 400.0f, 1e-3f, 225.0f, &o);
        if (o.event != CC_EVT_NONE) e = o.event;
    }
    return e;
}
static void contact(void)
{
    cc_params_t p;
    cc_default_params(&p);
    TEST_ASSERT_TRUE(cc_init(&C, &p));
    TEST_ASSERT_EQUAL_INT(CC_EVT_NONE, cc(100));
}
static void test_a_report_is_lost_contact(void)
{
    contact();
    cc_report_lost(&C);
    TEST_ASSERT_EQUAL_INT(CC_EVT_LOST, cc(1));
    TEST_ASSERT_EQUAL_INT(CC_LOST, C.state);
}
static void test_a_report_just_after_cold_food_is_ignored_for_good(void)
{
    contact();
    C.food_until = C.tick + 50u;
    cc_report_lost(&C);
    TEST_ASSERT_EQUAL_INT(CC_EVT_NONE, cc(100)); /* nor once the food is warm */
    TEST_ASSERT_EQUAL_INT(CC_NORMAL, C.state);
}

/* pan_heat_watch.h: the doubt makes it test, but not start over what it is testing. */
static void test_a_doubt_does_not_disturb_a_running_test(void)
{
    pan_heat_watch_t w;
    pan_heat_watch_init(&w);
    w.steady_w = 400.0f;
    w.gain = 0.001f;
    w.could_be_c = 240.0f;
    w.state = PHW_DIP;
    pan_heat_watch_doubt(&w);
    TEST_ASSERT_EQUAL_FLOAT(400.0f, w.steady_w);
    TEST_ASSERT_EQUAL_FLOAT(240.0f, w.could_be_c);
    w.state = PHW_RUN;
    pan_heat_watch_doubt(&w);
    TEST_ASSERT_EQUAL_FLOAT(0.0f, w.steady_w);
    TEST_ASSERT_TRUE(w.could_be_c > PHW_LIMIT_C);
}

/* Contact has come back: the reading is steady for want of heat, and that must not count against it. on_s of every period_s with power.
 * Returns the seconds until the test begins. */
static int back_until_test(int on_s, int period_s)
{
    pan_heat_watch_t w;
    pan_heat_watch_init(&w);
    for (int t = 0; t < 400; t++) {
        for (int i = 0; i < 10; i++) {
            if (t < 60) pan_heat_watch_no_contact(&w);
            pan_heat_watch_step(&w, true, 230.0f, true, 200.0f, t >= 60 && (t - 60) % period_s < on_s ? 600.0f : 0.0f, t >= 60);
        }
        pan_heat_watch_doubt(&w);
        if (t < 60) TEST_ASSERT_EQUAL_INT(PHW_RUN, w.state);
        if (w.state == PHW_DIP) return t - 60 + 1;
    }
    return 999;
}
static void test_after_lost_contact_heat_first_then_the_test(void)
{
    const int steady = back_until_test(1000, 1000), broken = back_until_test(5, 10);
    TEST_ASSERT_TRUE(steady >= PHW_BACK_S && steady <= PHW_BACK_S + 1);
    /* a loop that cuts the power again and again does not put the test off for ever */
    TEST_ASSERT_TRUE(broken > steady && broken <= 4 * PHW_BACK_S + 2);
}

int main(void)
{
    UnityBegin("test_pan_bead_check.c");
    RUN_TEST(test_a_steady_hold_is_left_alone);
    RUN_TEST(test_the_bead_rises_alone_no_power);
    RUN_TEST(test_the_bead_rises_alone_the_reading_is_tested_every_three_minutes);
    RUN_TEST(test_after_a_doubt_no_full_power);
    RUN_TEST(test_a_higher_setting_after_a_doubt_gets_more_power);
    RUN_TEST(test_after_a_doubt_a_limit_though_the_bead_cannot_be_read);
    RUN_TEST(test_a_pan_cooled_by_a_probe_is_no_doubt);
    RUN_TEST(test_a_reading_no_hotter_than_the_glass_is_lost_contact);
    RUN_TEST(test_cold_food_is_not_lost_contact);
    RUN_TEST(test_five_minutes_no_hotter_than_the_glass_is_not_food);
    RUN_TEST(test_nothing_is_said_before_the_first_hold);
    RUN_TEST(test_a_bead_that_cannot_be_read_takes_no_part);
    RUN_TEST(test_the_coils_heat_is_no_doubt);
    RUN_TEST(test_another_setting_is_learned_again);
    RUN_TEST(test_learning_again_does_not_hide_a_worse_contact);
    RUN_TEST(test_a_hold_that_is_fading_already_is_not_learned_as_good);
    RUN_TEST(test_no_creeping_up_with_the_setting);
    RUN_TEST(test_a_target_that_moves_a_little_is_a_hold);
    RUN_TEST(test_after_food_it_is_learned_again);
    RUN_TEST(test_after_lost_contact_no_full_power);
    RUN_TEST(test_a_missing_reading_leaves_no_trace);
    RUN_TEST(test_a_report_is_lost_contact);
    RUN_TEST(test_a_report_just_after_cold_food_is_ignored_for_good);
    RUN_TEST(test_a_doubt_does_not_disturb_a_running_test);
    RUN_TEST(test_after_lost_contact_heat_first_then_the_test);
    return UnityEnd();
}
