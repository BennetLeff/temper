/**
 * @file test_pan_boil_budget.c
 * @brief pan_boil_budget.h, one behaviour a test, on made-up readings (whole cooks: test_sprung_cooker.c, group boildry).
 */
#include "pan_boil_budget.h"
#include "unity.h"
#include <math.h>

#define FULL 1800.0f
static pan_boil_budget_t B;
static float w, least, set_c;
static int dry;

void setUp(void) { pan_boil_budget_init(&B); set_c = 100.0f; }
void tearDown(void) {}

/* s seconds at this power, in which the reading goes in a straight line from a to b */
static void go(float s, float a, float b, float power)
{
    const int n = (int)lroundf(s * 10.0f);
    least = FULL;
    dry = 0;
    for (int i = 1; i <= n; i++) {
        w = pan_boil_budget_step(&B, 0.1f, set_c, a + (b - a) * (float)i / (float)n, power, FULL);
        if (w < least) least = w;
        dry += B.dry;
    }
}
/* 1.4 kJ/K, that is at most 0.29 kg of water beside the lightest pan, 656 kJ to boil away: 20 to 99 C at 1400 W in 80 s */
static void up(void) { go(80.0f, 20.0f, 99.0f, 1400.0f); }

static void test_the_way_up_is_free(void) { up(); TEST_ASSERT_EQUAL_FLOAT(FULL, least); }

static void test_most_of_the_water_boils_at_full_power(void)
{
    up();
    go(250.0f, 99.0f, 99.0f, 1500.0f);
    TEST_ASSERT_EQUAL_FLOAT(FULL, least);
}
static void test_then_less_and_less(void)
{
    up();
    go(280.0f, 99.0f, 99.0f, 1500.0f);
    TEST_ASSERT_FLOAT_WITHIN(35.0f, BOIL_CAP_W, w);
    go(112.0f, 99.0f, 99.0f, 1500.0f);
    TEST_ASSERT_FLOAT_WITHIN(30.0f, 0.5f * (BOIL_CAP_W + BOIL_END_W), w);
    go(400.0f, 99.0f, 99.0f, 1500.0f);
    TEST_ASSERT_EQUAL_FLOAT(BOIL_END_W, w);
}
static void test_a_light_load_may_be_the_pan_alone(void) /* 180 J/K, and 1 kJ/K: the limit holds from the boil on */
{
    go(16.0f, 20.0f, 87.0f, 760.0f);
    TEST_ASSERT_EQUAL_FLOAT(FULL, least);
    go(1.0f, 89.0f, 89.0f, 1000.0f);
    TEST_ASSERT_FLOAT_WITHIN(5.0f, BOIL_CAP_W, w);
    setUp();
    go(80.0f, 20.0f, 99.0f, 1000.0f);
    TEST_ASSERT_TRUE(w < BOIL_CAP_W);
}
static void test_a_big_pot_has_ten_times_as_long(void)
{
    go(800.0f, 20.0f, 99.0f, 1000.0f);
    go(3300.0f, 99.0f, 99.0f, 1000.0f);
    TEST_ASSERT_EQUAL_FLOAT(FULL, least);
    go(500.0f, 99.0f, 99.0f, 1000.0f);
    TEST_ASSERT_TRUE(w < BOIL_CAP_W + 1.0f);
}
static void test_steam_on_the_last_degrees_does_not_hide_a_small_pan(void)
{
    go(60.0f, 20.0f, 65.0f, 750.0f);
    go(200.0f, 65.0f, 99.0f, 750.0f);
    go(400.0f, 99.0f, 99.0f, 1000.0f);
    TEST_ASSERT_TRUE(w < BOIL_CAP_W + 1.0f);
}
static void test_a_coasting_pan_is_no_small_pan(void)
{
    go(400.0f, 20.0f, 60.0f, 1000.0f);
    go(60.0f, 60.0f, 85.0f, 100.0f);
    go(20.0f, 85.0f, 99.0f, 1000.0f);
    go(600.0f, 99.0f, 99.0f, 1000.0f);
    TEST_ASSERT_EQUAL_FLOAT(FULL, least);
}
static void test_a_slowly_falling_reading_gives_nothing_back(void)
{
    up();
    go(700.0f, 99.0f, 99.0f, 1500.0f);
    go(200.0f, 99.0f, 60.0f, 400.0f);
    TEST_ASSERT_TRUE(w < BOIL_CAP_W + 1.0f);
    TEST_ASSERT_EQUAL_FLOAT(BOIL_CAP_W, w); /* off the boil: enough to come back */
}
static void test_cold_water_pays_back_its_share(void)
{
    up();
    go(420.0f, 99.0f, 99.0f, 1500.0f);
    TEST_ASSERT_TRUE(w < BOIL_CAP_W);
    go(5.0f, 99.0f, 74.0f, 600.0f);
    TEST_ASSERT_EQUAL_FLOAT(FULL, w);
    go(250.0f, 96.0f, 96.0f, 1500.0f);
    TEST_ASSERT_TRUE(w < BOIL_CAP_W);
}
static void test_the_new_way_up_tells_how_much_there_is_now(void) /* twice as much */
{
    up();
    go(420.0f, 99.0f, 99.0f, 1500.0f);
    go(6.0f, 99.0f, 60.0f, 600.0f);
    go(72.0f, 60.0f, 96.0f, 1500.0f);
    go(350.0f, 96.0f, 96.0f, 1500.0f);
    TEST_ASSERT_EQUAL_FLOAT(FULL, w);
    go(250.0f, 96.0f, 96.0f, 1500.0f);
    TEST_ASSERT_TRUE(w < BOIL_CAP_W + 1.0f);
}
static void test_never_more_than_all_of_it_back(void)
{
    up();
    go(100.0f, 99.0f, 99.0f, 1500.0f);
    go(5.0f, 99.0f, 71.0f, 0.0f);
    TEST_ASSERT_EQUAL_FLOAT(0.0f, roundf(B.boil_j / 1.0e4f));
}
static void test_heat_off_ends_it(void)
{
    up();
    go(700.0f, 99.0f, 99.0f, 1500.0f);
    go(900.0f, 99.0f, 60.0f, 0.0f);
    TEST_ASSERT_EQUAL_FLOAT(FULL, w);
}
static void test_little_heat_is_not_heat_off(void)
{
    up();
    go(700.0f, 99.0f, 99.0f, 1500.0f);
    go(900.0f, 84.0f, 80.0f, BOIL_END_W);
    TEST_ASSERT_EQUAL_FLOAT(BOIL_CAP_W, w);
}
static void test_leaving_the_boil_ends_it_and_is_said_once(void)
{
    up();
    go(400.0f, 99.0f, 99.0f, 1500.0f);
    go(20.0f, 99.0f, 125.0f, 500.0f);
    TEST_ASSERT_EQUAL_INT(1, dry);
    TEST_ASSERT_EQUAL_FLOAT(FULL, w);
}
static void test_the_test_of_a_stopped_reading_still_runs(void)
{
    TEST_ASSERT_TRUE(BOIL_END_W >= 215.0f); /* pan_heat_watch.c tests at 200 W or more; the stage is set in steps of 18 W */
}
static void test_a_pan_that_only_passes_the_boil_was_not_wet(void)
{
    up();
    go(400.0f, 99.0f, 125.0f, 1500.0f); /* warm oil on iron: 106 C after about 0.28 of the heat */
    TEST_ASSERT_EQUAL_INT(0, dry);
    TEST_ASSERT_EQUAL_FLOAT(FULL, least);
}
static void test_water_into_a_hot_pan_is_not_counted(void)
{
    set_c = 180.0f;
    up();
    go(80.0f, 99.0f, 180.0f, 1500.0f);
    go(3.0f, 180.0f, 50.0f, 1500.0f);
    go(50.0f, 50.0f, 99.0f, 1500.0f);
    go(2000.0f, 99.0f, 99.0f, 1500.0f);
    TEST_ASSERT_EQUAL_FLOAT(FULL, least);
}
static void test_but_after_it_the_boil_is_when_it_is_what_was_set(void)
{
    set_c = 180.0f;
    up();
    go(80.0f, 99.0f, 180.0f, 1500.0f);
    set_c = 98.0f;
    go(3.0f, 180.0f, 30.0f, 1500.0f);
    go(70.0f, 30.0f, 99.0f, 1500.0f);
    go(500.0f, 99.0f, 99.0f, 1500.0f);
    TEST_ASSERT_TRUE(w < BOIL_CAP_W + 1.0f);
}
/* A START on a warm pan: 0.1 kg of water would take 226 kJ to boil away */
static void test_no_way_up_seen_little_water(void)
{
    go(0.1f, 85.0f, 85.0f, 1500.0f);
    TEST_ASSERT_EQUAL_FLOAT(FULL, w); /* not at the boil yet */
    go(0.2f, 88.5f, 88.5f, 1500.0f);
    TEST_ASSERT_FLOAT_WITHIN(1.0f, BOIL_CAP_W, w);
    go(250.0f, 96.0f, 96.0f, 500.0f);
    TEST_ASSERT_EQUAL_FLOAT(BOIL_END_W, w);
    TEST_ASSERT_TRUE(B.low);
    go(3000.0f, 96.0f, 96.0f, 230.0f);
    TEST_ASSERT_EQUAL_FLOAT(BOIL_END_W, w);
}
static void test_a_short_way_up_is_none(void) /* 70 to 88: whatever it shows, it is less than 20 K */
{
    go(18.0f, 70.0f, 88.5f, 1000.0f);
    TEST_ASSERT_TRUE(w <= BOIL_CAP_W);
}
static void test_a_way_up_ends_the_little_water(void) /* cold water into it, 24 K up at 6 kJ/K */
{
    go(250.0f, 96.0f, 96.0f, 500.0f);
    go(6.0f, 96.0f, 62.0f, 230.0f);
    go(140.0f, 62.0f, 86.0f, 1030.0f);
    go(60.0f, 86.0f, 96.0f, 1030.0f);
    TEST_ASSERT_EQUAL_FLOAT(FULL, w);
}
static void test_something_cold_gives_little_water_a_little(void)
{
    go(250.0f, 96.0f, 96.0f, 500.0f);
    go(3.0f, 96.0f, 87.0f, 230.0f);
    go(1.0f, 89.0f, 89.0f, 230.0f);
    TEST_ASSERT_TRUE(w > BOIL_END_W + 20.0f);
    TEST_ASSERT_TRUE(w < BOIL_CAP_W);
}
static void test_warm_oil_is_not_taken_for_water_that_is_gone(void) /* START at 85, on to 180: 20 kJ on the way */
{
    set_c = 180.0f;
    go(40.0f, 85.0f, 125.0f, 500.0f);
    TEST_ASSERT_EQUAL_INT(0, dry);
    TEST_ASSERT_EQUAL_FLOAT(FULL, w);
}
static void test_boiling_high_up(void) /* 2250 m, and a sensor that reads 3 % low */
{
    go(80.0f, 20.0f, 90.0f, 1000.0f);
    go(500.0f, 90.0f, 90.0f, 1000.0f);
    TEST_ASSERT_TRUE(w < BOIL_CAP_W);
}
static void test_without_a_reading_the_count_goes_on(void)
{
    up();
    go(200.0f, 99.0f, 99.0f, 1500.0f);
    TEST_ASSERT_EQUAL_FLOAT(FULL, w);
    go(100.0f, NAN, NAN, 1500.0f);
    TEST_ASSERT_TRUE(w < BOIL_CAP_W);
    const float was = w;
    go(1.0f, 99.0f, 99.0f, NAN);
    TEST_ASSERT_EQUAL_FLOAT(was, w);
}
static void test_never_more_than_is_allowed(void)
{
    up();
    go(500.0f, 99.0f, 99.0f, 1500.0f);
    TEST_ASSERT_EQUAL_FLOAT(100.0f, pan_boil_budget_step(&B, 0.1f, 100.0f, 99.0f, 100.0f, 100.0f));
}

static void test_says_so_when_all_of_it_may_be_gone(void)
{
    up();
    go(360.0f, 99.0f, 99.0f, 1500.0f); /* 0.83 */
    TEST_ASSERT_TRUE(w < BOIL_CAP_W);
    TEST_ASSERT_FALSE(B.low);
    go(100.0f, 99.0f, 99.0f, 100.0f);
    go(55.0f, 99.0f, 99.0f, 1500.0f); /* 1.01 */
    TEST_ASSERT_FALSE(B.low);
    go(20.0f, 99.0f, 99.0f, 1500.0f);
    TEST_ASSERT_TRUE(B.low);
}
static void test_says_nothing_to_a_pan_that_wants_no_more(void) /* a long simmer, at less than it may have */
{
    up();
    go(6000.0f, 99.0f, 99.0f, 150.0f);
    TEST_ASSERT_TRUE(w < BOIL_CAP_W);
    TEST_ASSERT_FALSE(B.low);
}
static void test_turned_up_there_may_be_a_little_water_again(void) /* never full power: it may be the last puddle */
{
    go(800.0f, 20.0f, 99.0f, 1000.0f); /* a big pot */
    go(6500.0f, 99.0f, 99.0f, 1000.0f);
    for (int i = 0; i < 5; i++) {
        TEST_ASSERT_TRUE(B.low);
        pan_boil_budget_again(&B);
        TEST_ASSERT_FALSE(B.low);
        pan_boil_budget_again(&B); /* turned on and on: once for each message */
        go(0.1f, 99.0f, 99.0f, 600.0f);
        TEST_ASSERT_FLOAT_WITHIN(1.0f, BOIL_CAP_W, w);
        go(250.0f, 99.0f, 99.0f, 500.0f);
        TEST_ASSERT_EQUAL_FLOAT(BOIL_END_W, w);
    }
}
static void test_turned_up_and_dry_is_still_dry(void) /* the new count is short: that much had boiled away before counts */
{
    up();
    go(700.0f, 99.0f, 99.0f, 1500.0f);
    pan_boil_budget_again(&B);
    go(20.0f, 99.0f, 125.0f, 500.0f);
    TEST_ASSERT_EQUAL_INT(1, dry);
}
static void test_back_from_dry_it_is_not_full_of_water(void)
{
    up();
    go(400.0f, 99.0f, 99.0f, 1500.0f);
    go(20.0f, 99.0f, 125.0f, 500.0f);
    go(120.0f, 125.0f, 100.0f, 0.0f);
    TEST_ASSERT_EQUAL_FLOAT(BOIL_END_W, w);
}
static void test_turned_up_before_the_limit_changes_nothing(void) /* else every touch of the knob would put the limit off */
{
    up();
    go(250.0f, 99.0f, 99.0f, 1500.0f);
    pan_boil_budget_again(&B);
    go(60.0f, 99.0f, 99.0f, 1500.0f);
    TEST_ASSERT_TRUE(w < BOIL_CAP_W);
}
static void test_half_a_kelvin_a_second_is_no_cold_water(void)
{
    up();
    go(420.0f, 99.0f, 99.0f, 1500.0f);
    const float j = B.boil_j;
    go(60.0f, 99.0f, 69.0f, 300.0f);
    TEST_ASSERT_TRUE(B.boil_j >= j);
}
static void test_heat_off_at_the_boil_ends_nothing(void) /* a lid, a hot glass: the water is still as little */
{
    up();
    go(420.0f, 99.0f, 99.0f, 1500.0f);
    go(900.0f, 95.0f, 90.0f, 0.0f);
    TEST_ASSERT_TRUE(w < BOIL_CAP_W + 1.0f);
}
static void test_negative_power_takes_nothing_off(void)
{
    up();
    go(420.0f, 99.0f, 99.0f, 1500.0f);
    const float j = B.boil_j;
    go(60.0f, 99.0f, 99.0f, -500.0f);
    TEST_ASSERT_TRUE(B.boil_j >= j);
}
static void test_start_at_the_boil_gives_nothing_back(void)
{
    up();
    go(400.0f, 99.0f, 99.0f, 1500.0f);
    const float was = w;
    TEST_ASSERT_TRUE(was < BOIL_CAP_W);
    for (int i = 0; i < 20; i++) {
        pan_boil_budget_start(&B, i % 2 ? 98.0f : NAN);
        go(0.1f, 98.0f, 98.0f, 0.0f);
        TEST_ASSERT_FLOAT_WITHIN(0.5f, was, w);
    }
}
static void test_start_at_the_boil_may_be_another_pan(void) /* plenty was left of a big pot; what stands there now is not known */
{
    go(800.0f, 20.0f, 99.0f, 1000.0f);
    go(300.0f, 99.0f, 99.0f, 1000.0f);
    TEST_ASSERT_EQUAL_FLOAT(FULL, w);
    pan_boil_budget_start(&B, 98.0f);
    go(0.1f, 98.0f, 98.0f, 1000.0f);
    TEST_ASSERT_FLOAT_WITHIN(1.0f, BOIL_CAP_W, w);
}
static void test_start_on_a_cooler_pan_is_little_water(void)
{
    up();
    pan_boil_budget_start(&B, 70.0f);
    TEST_ASSERT_EQUAL_FLOAT(0.0f, B.a_k_per_j);
    go(2000.0f, 99.0f, 99.0f, 1500.0f);
    TEST_ASSERT_EQUAL_FLOAT(BOIL_END_W, w);
}
static void test_kept_warm_and_boiled_again_is_little_water(void) /* the gain is of the pot before most of it had gone */
{
    go(800.0f, 20.0f, 99.0f, 1000.0f);
    go(1000.0f, 99.0f, 99.0f, 1000.0f);
    go(900.0f, 84.0f, 80.0f, 50.0f);
    go(20.0f, 80.0f, 96.0f, 1000.0f);
    TEST_ASSERT_TRUE(w <= BOIL_CAP_W);
}
static void test_water_into_a_hot_pan_set_to_boil_is_little_water(void)
{
    set_c = 180.0f;
    up();
    go(80.0f, 99.0f, 180.0f, 1500.0f);
    set_c = 100.0f;
    go(3.0f, 180.0f, 75.0f, 0.0f);
    go(20.0f, 75.0f, 96.0f, 1500.0f);
    TEST_ASSERT_TRUE(w <= BOIL_CAP_W);
}

static void test_turned_up_before_the_message_changes_nothing(void)
{
    up();
    go(330.0f, 99.0f, 99.0f, 1500.0f);
    const float was = w;
    TEST_ASSERT_TRUE(was < BOIL_CAP_W);
    TEST_ASSERT_FALSE(B.low);
    pan_boil_budget_again(&B);
    go(0.1f, 99.0f, 99.0f, 0.0f);
    TEST_ASSERT_FLOAT_WITHIN(0.5f, was, w);
}
static void test_start_just_under_the_boil_is_limited_at_once(void)
{
    up();
    go(400.0f, 99.0f, 99.0f, 1500.0f);
    pan_boil_budget_start(&B, 86.0f);
    go(0.1f, 86.0f, 86.0f, 0.0f);
    TEST_ASSERT_TRUE(w < BOIL_CAP_W);
}
static void test_start_and_dry_is_still_dry(void)
{
    up();
    go(300.0f, 99.0f, 99.0f, 1500.0f);
    pan_boil_budget_start(&B, 98.0f);
    go(10.0f, 98.0f, 125.0f, 200.0f);
    TEST_ASSERT_EQUAL_INT(1, dry);
}

static void test_a_slow_way_up_of_a_big_pot_counts(void) /* 6 kg at 650 W, 110 W of it lost: 80 minutes to the boil */
{
    go(3240.0f, 20.0f, 87.0f, 650.0f);
    go(1200.0f, 90.0f, 99.0f, 650.0f);
    TEST_ASSERT_EQUAL_FLOAT(FULL, w);
}
static void test_a_slow_way_up_at_hardly_more_than_the_loss_does_not(void) /* 310 W: next to nothing may have warmed the pan */
{
    go(3240.0f, 40.0f, 87.0f, 310.0f);
    go(1.0f, 90.0f, 90.0f, 310.0f);
    TEST_ASSERT_TRUE(w < BOIL_CAP_W + 1.0f);
}

int main(void)
{
    UnityBegin("test_pan_boil_budget.c");
    RUN_TEST(test_the_way_up_is_free);
    RUN_TEST(test_most_of_the_water_boils_at_full_power);
    RUN_TEST(test_then_less_and_less);
    RUN_TEST(test_a_light_load_may_be_the_pan_alone);
    RUN_TEST(test_a_big_pot_has_ten_times_as_long);
    RUN_TEST(test_steam_on_the_last_degrees_does_not_hide_a_small_pan);
    RUN_TEST(test_a_coasting_pan_is_no_small_pan);
    RUN_TEST(test_a_slowly_falling_reading_gives_nothing_back);
    RUN_TEST(test_cold_water_pays_back_its_share);
    RUN_TEST(test_the_new_way_up_tells_how_much_there_is_now);
    RUN_TEST(test_never_more_than_all_of_it_back);
    RUN_TEST(test_heat_off_ends_it);
    RUN_TEST(test_little_heat_is_not_heat_off);
    RUN_TEST(test_leaving_the_boil_ends_it_and_is_said_once);
    RUN_TEST(test_the_test_of_a_stopped_reading_still_runs);
    RUN_TEST(test_a_pan_that_only_passes_the_boil_was_not_wet);
    RUN_TEST(test_water_into_a_hot_pan_is_not_counted);
    RUN_TEST(test_but_after_it_the_boil_is_when_it_is_what_was_set);
    RUN_TEST(test_no_way_up_seen_little_water);
    RUN_TEST(test_a_short_way_up_is_none);
    RUN_TEST(test_a_way_up_ends_the_little_water);
    RUN_TEST(test_something_cold_gives_little_water_a_little);
    RUN_TEST(test_warm_oil_is_not_taken_for_water_that_is_gone);
    RUN_TEST(test_boiling_high_up);
    RUN_TEST(test_without_a_reading_the_count_goes_on);
    RUN_TEST(test_never_more_than_is_allowed);
    RUN_TEST(test_says_so_when_all_of_it_may_be_gone);
    RUN_TEST(test_says_nothing_to_a_pan_that_wants_no_more);
    RUN_TEST(test_turned_up_there_may_be_a_little_water_again);
    RUN_TEST(test_turned_up_and_dry_is_still_dry);
    RUN_TEST(test_back_from_dry_it_is_not_full_of_water);
    RUN_TEST(test_turned_up_before_the_limit_changes_nothing);
    RUN_TEST(test_half_a_kelvin_a_second_is_no_cold_water);
    RUN_TEST(test_heat_off_at_the_boil_ends_nothing);
    RUN_TEST(test_negative_power_takes_nothing_off);
    RUN_TEST(test_start_at_the_boil_gives_nothing_back);
    RUN_TEST(test_start_at_the_boil_may_be_another_pan);
    RUN_TEST(test_start_on_a_cooler_pan_is_little_water);
    RUN_TEST(test_kept_warm_and_boiled_again_is_little_water);
    RUN_TEST(test_water_into_a_hot_pan_set_to_boil_is_little_water);
    RUN_TEST(test_turned_up_before_the_message_changes_nothing);
    RUN_TEST(test_start_just_under_the_boil_is_limited_at_once);
    RUN_TEST(test_start_and_dry_is_still_dry);
    RUN_TEST(test_a_slow_way_up_of_a_big_pot_counts);
    RUN_TEST(test_a_slow_way_up_at_hardly_more_than_the_loss_does_not);
    return UnityEnd();
}
