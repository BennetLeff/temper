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
static uint32_t kept[COOK_MEMORY_SLOTS + 1];
static int saves;
static bool save_ok;
static bool mem_load(unsigned slot, uint32_t *w) { *w = kept[slot]; return kept[slot] != 0u; }
static bool mem_save(unsigned slot, uint32_t w) { saves++; if (save_ok) kept[slot] = w; return save_ok; }
static const cook_memory_t mem = {mem_load, mem_save};
static void to_memory(void)
{
    memset(kept, 0, sizeof kept);
    saves = 0;
    save_ok = true;
    cook_menu_memory(&m, &mem);
    for (int i = 0; i < 6; i++) back();
}
static void hold(uint32_t ms) { for (uint32_t t = 0; t < ms; t += 10u) step(10, true, false, false); step(10, false, false, false); }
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
static void test_memory_only_when_offered(void)
{
    for (int i = 0; i < 6; i++) back(); /* cooking: past CONTROL comes the temperature again */
    TEST_ASSERT_EQUAL_STRING("SET 100 C", text());
}
static void test_memory_save_and_load(void)
{
    s = (cook_settings_t){.target_c = 62.0f, .timer_min = 90u, .end = COOK_END_KEEP_WARM, .speed = 7, .by_probe = true};
    to_memory();
    TEST_ASSERT_EQUAL_STRING("MEMORY: TURN KNOB", text());
    step(500, false, true, false);
    step(500, false, true, false);
    TEST_ASSERT_EQUAL_STRING("M2 EMPTY: HOLD BACK", text());
    hold(1000); /* too short: nothing saved, nothing changed; on to the temperature */
    TEST_ASSERT_EQUAL_INT(0, saves);
    TEST_ASSERT_EQUAL_STRING("SET 62 C", text());
    for (int i = 0; i < 5; i++) back();
    step(500, false, true, false);
    step(500, false, true, false);
    hold(3000);
    TEST_ASSERT_EQUAL_INT(1, saves); /* once, however long it is held */
    TEST_ASSERT_EQUAL_STRING("M2 SAVED, TIMER ON", text()); /* what was saved stays set: said, or the next cook takes its hours over */
    TEST_ASSERT_EQUAL_UINT32(90, s.timer_min);
    TEST_ASSERT_EQUAL_FLOAT(62.0f, s.target_c);

    s = (cook_settings_t){.target_c = 100.0f, .speed = 10};
    step(6000, false, false, false);
    for (int i = 0; i < 6; i++) back();
    step(500, false, true, false);
    TEST_ASSERT_EQUAL_STRING("M1 EMPTY: HOLD BACK", text());
    step(500, false, true, false);
    TEST_ASSERT_EQUAL_STRING("M2 62C 1H30 PROBE", text());
    TEST_ASSERT_EQUAL_FLOAT(100.0f, s.target_c); /* looking changes nothing */
    step(100, true, false, false);
    TEST_ASSERT_TRUE(step(100, false, false, false));
    TEST_ASSERT_EQUAL_STRING("SET 62 C", text());
    TEST_ASSERT_EQUAL_UINT32(90, s.timer_min);
    TEST_ASSERT_EQUAL_INT(COOK_END_KEEP_WARM, s.end);
    TEST_ASSERT_EQUAL_UINT32(7, s.speed);
    TEST_ASSERT_TRUE(s.by_probe);
}
static void test_memory_slots_end_at_five(void)
{
    to_memory();
    for (int i = 0; i < 9; i++) step(20, false, true, false);
    TEST_ASSERT_EQUAL_STRING("M5 EMPTY: HOLD BACK", text());
    for (int i = 0; i < 9; i++) step(20, false, false, true);
    TEST_ASSERT_EQUAL_STRING("MEMORY: TURN KNOB", text());
    hold(3000); /* no slot chosen: nothing to save */
    TEST_ASSERT_EQUAL_INT(0, saves);
}
static void test_memory_save_that_fails_says_so(void)
{
    to_memory();
    save_ok = false;
    step(500, false, true, false);
    hold(2000);
    TEST_ASSERT_EQUAL_STRING("M1 NOT SAVED", text());
    save_ok = true;
    step(500, false, false, false);
    hold(2000);
    TEST_ASSERT_EQUAL_UINT32(0, s.timer_min);
    TEST_ASSERT_EQUAL_STRING("M1 SAVED", text()); /* no timer to speak of */
}
/* Kept by another build with higher limits, or damaged. */
static void test_memory_never_loads_past_the_limits(void)
{
    const cook_settings_t hot = {.target_c = 240.0f, .timer_min = 10u, .speed = 10};
    to_memory();
    kept[1] = cook_memory_pack(&hot);
    step(500, false, true, false);
    now += 100u;
    (void)cook_menu_step(&m, &s, 30.0f, 100.0f, now, true, false, false);
    now += 100u;
    (void)cook_menu_step(&m, &s, 30.0f, 100.0f, now, false, false, false);
    TEST_ASSERT_EQUAL_FLOAT(100.0f, s.target_c);
    cook_settings_t t;
    TEST_ASSERT_FALSE(cook_memory_unpack(0u, &t));
    TEST_ASSERT_FALSE(cook_memory_unpack(0xFFFFFFFFu, &t));
    TEST_ASSERT_TRUE(cook_memory_unpack(cook_memory_pack(&hot), &t));
    int good = 0;
    for (uint32_t w = 1u; w < 0xFFFF0000u; w += 65521u) {
        if (!cook_memory_unpack(w, &t)) continue;
        good++;
        TEST_ASSERT_TRUE(t.target_c >= 1.0f && t.target_c <= 300.0f && t.timer_min <= COOK_TIMER_MAX_MIN &&
                         t.speed >= COOK_SPEED_MIN && t.speed <= COOK_SPEED_MAX && t.end < COOK_END_COUNT);
    }
    TEST_ASSERT_TRUE(good > 0);
}
/* START while the memory is open, or the menu timing out, must not leave a half-made choice behind. */
static void test_memory_withdrawn_or_timed_out(void)
{
    to_memory();
    step(500, false, true, false);
    step(100, true, false, false);
    cook_menu_memory(&m, NULL);
    step(3000, false, false, false);
    TEST_ASSERT_EQUAL_INT(0, saves);
    TEST_ASSERT_EQUAL_STRING("SET 100 C", text());
    cook_menu_memory(&m, &mem);
    step(6000, false, false, false);
    step(500, false, true, false);
    TEST_ASSERT_EQUAL_STRING("SET 101 C", text());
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
    RUN_TEST(test_memory_only_when_offered);
    RUN_TEST(test_memory_save_and_load);
    RUN_TEST(test_memory_slots_end_at_five);
    RUN_TEST(test_memory_save_that_fails_says_so);
    RUN_TEST(test_memory_never_loads_past_the_limits);
    RUN_TEST(test_memory_withdrawn_or_timed_out);
    return UnityEnd();
}
