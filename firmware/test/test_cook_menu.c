/* The settings menu: BACK moves on, the knob changes the value. */
#include <string.h>
#include "unity/unity.h"
#include "../components/control/cook_menu.h"

static cook_menu_t m;
static cook_settings_t s;
static uint32_t now;
static char txt[32];

void setUp(void)
{
    cook_menu_init(&m);
    s = (cook_settings_t){.target_c = 100.0f, .speed = 10};
    now = 1000u;
    (void)cook_menu_step(&m, &s, 30.0f, 250.0f, now, false, false, false);
}
void tearDown(void) {}

static bool step(uint32_t dt, bool back, bool up, bool down)
{
    now += dt;
    return cook_menu_step(&m, &s, 30.0f, 250.0f, now, back, up, down);
}
static void back(void) { step(100, true, false, false); step(100, false, false, false); }
static const char *text(void) { cook_menu_text(&m, &s, txt, sizeof txt); return txt; }

static void test_slow_turn_is_one_degree(void)
{
    TEST_ASSERT_TRUE(step(500, false, true, false));
    TEST_ASSERT_EQUAL_FLOAT(101.0f, s.target_c);
    TEST_ASSERT_EQUAL_STRING("SET 101 C", text());
    step(500, false, false, true);
    step(500, false, false, true);
    TEST_ASSERT_EQUAL_FLOAT(99.0f, s.target_c);
}
static void test_fast_turn_is_five(void)
{
    step(500, false, true, false);
    step(20, false, true, false);
    TEST_ASSERT_EQUAL_FLOAT(106.0f, s.target_c);
}
static void test_target_stays_in_limits(void)
{
    for (int i = 0; i < 100; i++) step(20, false, true, false);
    TEST_ASSERT_EQUAL_FLOAT(250.0f, s.target_c);
    for (int i = 0; i < 100; i++) step(20, false, false, true);
    TEST_ASSERT_EQUAL_FLOAT(30.0f, s.target_c);
}
static void test_first_press_shows_then_moves_on(void)
{
    TEST_ASSERT_FALSE(cook_menu_showing(&m));
    back();
    TEST_ASSERT_TRUE(cook_menu_showing(&m));
    TEST_ASSERT_EQUAL_STRING("SET 100 C", text());
    back();
    TEST_ASSERT_EQUAL_STRING("TIMER OFF", text());
    back();
    TEST_ASSERT_EQUAL_STRING("THEN STOP", text());
    back();
    TEST_ASSERT_EQUAL_STRING("SPEED 10 OF 10", text());
    back();
    TEST_ASSERT_EQUAL_STRING("CONTROL: PAN", text());
    back();
    TEST_ASSERT_EQUAL_STRING("SET 100 C", text());
}
static void test_held_back_moves_once(void)
{
    back();
    for (int i = 0; i < 50; i++) step(10, true, false, false);
    TEST_ASSERT_EQUAL_INT(COOK_FIELD_TIMER, m.field);
}
static void test_back_held_from_before_is_ignored(void)
{
    cook_menu_init(&m);
    step(10, true, false, false);
    TEST_ASSERT_FALSE(cook_menu_showing(&m));
}
static void test_goes_back_to_temperature(void)
{
    back();
    back();
    step(4000, false, false, false);
    TEST_ASSERT_TRUE(cook_menu_showing(&m));
    step(1500, false, false, false);
    TEST_ASSERT_FALSE(cook_menu_showing(&m));
    step(500, false, true, false); /* the knob alone is always the temperature */
    TEST_ASSERT_EQUAL_FLOAT(101.0f, s.target_c);
    TEST_ASSERT_EQUAL_UINT32(0, s.timer_min);
}
static void test_timer_steps(void)
{
    back();
    back();
    step(500, false, true, false);
    TEST_ASSERT_EQUAL_STRING("TIMER 1 MIN", text());
    s.timer_min = 60u;
    step(500, false, true, false);
    TEST_ASSERT_EQUAL_STRING("TIMER 1 H 5 MIN", text());
    step(500, false, false, true);
    step(500, false, false, true);
    TEST_ASSERT_EQUAL_UINT32(59, s.timer_min);
    s.timer_min = 360u;
    step(500, false, true, false);
    TEST_ASSERT_EQUAL_UINT32(390, s.timer_min);
    for (int i = 0; i < 200; i++) step(20, false, true, false);
    TEST_ASSERT_EQUAL_UINT32(72u * 60u, s.timer_min);
    TEST_ASSERT_EQUAL_STRING("TIMER 72 H 0 MIN", text());
    for (int i = 0; i < 400; i++) step(20, false, false, true);
    TEST_ASSERT_EQUAL_UINT32(0, s.timer_min);
}
static void test_endings_speed_and_probe(void)
{
    back(); back(); back();
    step(500, false, true, false);
    TEST_ASSERT_EQUAL_STRING("THEN KEEP WARM", text());
    step(500, false, true, false);
    TEST_ASSERT_EQUAL_STRING("THEN CONTINUE", text());
    step(500, false, true, false);
    TEST_ASSERT_EQUAL_STRING("THEN REPEAT", text());
    step(20, false, true, false);
    TEST_ASSERT_EQUAL_INT(COOK_END_REPEAT, s.end); /* stops at the last */
    back();
    for (int i = 0; i < 20; i++) step(500, false, false, true);
    TEST_ASSERT_EQUAL_UINT32(3, s.speed);
    step(20, false, true, false);
    TEST_ASSERT_EQUAL_UINT32(4, s.speed); /* one at a time, however fast */
    back();
    step(500, false, true, false);
    TEST_ASSERT_TRUE(s.by_probe);
    TEST_ASSERT_EQUAL_STRING("CONTROL: PROBE", text());
    step(500, false, false, true);
    TEST_ASSERT_FALSE(s.by_probe);
}
static void test_time_text(void)
{
    cook_time_text(3723000u, txt, sizeof txt);
    TEST_ASSERT_EQUAL_STRING("1:02:03 LEFT", txt);
    cook_time_text(59001u, txt, sizeof txt); /* rounds up: never 0:00 while it still runs */
    TEST_ASSERT_EQUAL_STRING("0:01:00 LEFT", txt);
}
int main(void)
{
    UnityBegin("test_cook_menu.c");
    RUN_TEST(test_slow_turn_is_one_degree);
    RUN_TEST(test_fast_turn_is_five);
    RUN_TEST(test_target_stays_in_limits);
    RUN_TEST(test_first_press_shows_then_moves_on);
    RUN_TEST(test_held_back_moves_once);
    RUN_TEST(test_back_held_from_before_is_ignored);
    RUN_TEST(test_goes_back_to_temperature);
    RUN_TEST(test_timer_steps);
    RUN_TEST(test_endings_speed_and_probe);
    RUN_TEST(test_time_text);
    return UnityEnd();
}
