/* Without a timer the panel counts up; and a timer set while it cooks starts at once: the food is in. */
#define main bench_main
#include "test_bench_cooker.c"
#undef main
#define SAYS(w) TEST_ASSERT_EQUAL_STRING(w, words())
static void hot(bool probe)
{
    ready();
    state_machine_set_target_temp(60);
    sm_get_context()->use_probe = probe;
    if (probe) mock_sm_set_food_probe(true, 25.0f);
    start_and_reach();
}
static void test_it_counts_up(void)
{
    hot(false);
    cook(5900);
    SAYS("HEATING");
    cook(200);
    TEST_ASSERT_TRUE(!strcmp(words(), "0:01:00 COOKING") || !strcmp(words(), "0:01:01 COOKING"));
    cook(60000);
    TEST_ASSERT_TRUE(!strcmp(words(), "0:11:00 COOKING") || !strcmp(words(), "0:11:01 COOKING"));
    /* the pan off for 3 s and back: it counts on */
    mock_sm_set_pan_status(0);
    ticks(300);
    mock_sm_set_pan_status(MOCK_PAN_PRESENT);
    for (int i = 0; i < 3000 && state_machine_get_state() != STATE_HEATING; i++) cook(1);
    TEST_ASSERT_EQUAL_INT(STATE_HEATING, state_machine_get_state());
    cook(100);
    TEST_ASSERT_TRUE(!strncmp(words(), "0:11:", 5));
    press(BUTTON_STOP); /* the next cook begins at nothing */
    for (int i = 0; i < 400000 && state_machine_get_state() != STATE_IDLE; i++) tick();
    s_pan.t_pan = s_pan.t_water = s_pan.t_read = 25.0f;
    start_and_reach();
    cook(100);
    SAYS("HEATING");
}
static void test_after_a_timer_that_goes_on(void)
{
    hot(false);
    state_machine_set_timer(true, 60000u);
    sm_get_context()->timer_end = COOK_END_CONTINUE;
    cook(30000);
    SAYS("HEATING"); /* as before: the time would count the timer's part too */
}
static void test_a_probe_cook_shows_none(void)
{
    char t[24];
    hot(true);
    cook(20000);
    SAYS("FOOD, HEATING");
    cook_up_text(3723999u, t, sizeof t);
    TEST_ASSERT_EQUAL_STRING("1:02:03 COOKING", t);
    cook_up_text(0xFFFFFFFFu, t, sizeof t); /* the longest */
    TEST_ASSERT_TRUE(strlen(t) <= 21u);
}
static void test_the_food_goes_in(void)
{
    hot(false);
    cook(20000);
    back(2);
    SAYS("TIMER OFF");
    knob(5);
    SAYS("TIMER 5 MIN");
    cook(800);
    TEST_ASSERT_TRUE(strstr(words(), " LEFT") != NULL);
    TEST_ASSERT_TRUE(sm_get_context()->cooking_time_ms < 295000u); /* it ran from the last turn of the knob */
    cook(30000);
    TEST_ASSERT_TRUE(state_machine_get_state() != STATE_HEATING);
}
static void test_keep_warm_does_not_count(void)
{
    hot(false);
    state_machine_set_timer(true, 60000u);
    sm_get_context()->timer_end = COOK_END_KEEP_WARM;
    cook(15000);
    SAYS("KEEP WARM");
    state_machine_set_timer(false, 0u); /* turned to OFF meanwhile */
    cook(10000);
    SAYS("KEEP WARM");
}
int main(void)
{
    UnityBegin("test_count_up.c");
    RUN_TEST(test_it_counts_up);
    RUN_TEST(test_after_a_timer_that_goes_on);
    RUN_TEST(test_a_probe_cook_shows_none);
    RUN_TEST(test_the_food_goes_in);
    RUN_TEST(test_keep_warm_does_not_count);
    return UnityEnd();
}
