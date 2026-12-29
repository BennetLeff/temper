/* The wall limit at the panel and in the loop, on the real state machine and the modelled pan of test_bench_cooker.c. */
#define main bench_main
#include "test_bench_cooker.c"
#undef main
extern float mock_sm_wall_a;
extern unsigned mock_sm_flash_writes;
extern unsigned mock_sm_armed_writes(void);
extern void mock_sm_set_armed(bool a);
extern void mock_sm_set_wall_fitted(bool on);
extern const cook_memory_t *cook_memory_store(void);
#define SAYS(w) TEST_ASSERT_EQUAL_STRING(w, words())
static void ready_with(uint32_t w) /* the fake flash is empty after a mock_sm_reset(); a new start reads it as the board does */
{
    ready();
    cook_memory_store()->prefs_save(w);
    state_machine_init();
    mock_sm_set_arm(POWER_ARM_NEEDS_RESET, true);
    ticks(50);
    press(BUTTON_BACK);
    mock_sm_set_arm(POWER_ARM_READY, false);
    ticks(200);
    TEST_ASSERT_EQUAL_INT(STATE_IDLE, state_machine_get_state());
    TEST_ASSERT_EQUAL_UINT32(w, sm_get_context()->menu.prefs);
}
/* The most asked for in n ticks of 10 ms, percent. The empty-pan guard first gives little, for some minutes. */
static unsigned most(int n)
{
    unsigned m = 0;
    while (n-- > 0) { cook(1); if (mock_sm_get_power_level() > m) m = mock_sm_get_power_level(); }
    return m;
}
static void test_words(void)
{
    cook_menu_t m;
    cook_settings_t s = {.target_c = 90, .speed = 10};
    char t[24];
    static const unsigned a[4] = {15, 12, 10, 8};
    cook_menu_init(&m);
    m.field = COOK_FIELD_WALL;
    for (uint32_t k = 0; k < 4; k++) {
        m.prefs = k << 2 | 3u;
        TEST_ASSERT_EQUAL_UINT32(a[k], cook_wall_a(m.prefs));
        cook_menu_text(&m, &s, t, sizeof t);
        char w[24];
        snprintf(w, sizeof w, "WALL LIMIT %u A", a[k]);
        TEST_ASSERT_EQUAL_STRING(w, t);
        TEST_ASSERT_TRUE(k == 0 ? isinf(cook_wall_w(m.prefs)) : cook_wall_w(m.prefs) < 120.0f * (float)a[k]);
    }
    TEST_ASSERT_EQUAL_UINT32(15, cook_wall_a(3u)); /* a word from before */
}
static void test_only_where_the_board_can_hold_it(void)
{
    mock_sm_set_wall_fitted(false);
    ready();
    back(7);
    SAYS("SHOW DEGREES C");
    back(1);
    SAYS("SET 100 C");
    mock_sm_set_wall_fitted(true);
    ready();
    back(8);
    SAYS("WALL LIMIT 15 A");
    knob(1);
    SAYS("WALL LIMIT 15 A"); /* the most there is */
    back(1);
    SAYS("SET 100 C");
    mock_sm_set_wall_fitted(false); /* set once, it can be seen and undone */
    ready_with(1u << 2);
    back(8);
    SAYS("WALL LIMIT 12 A");
}
static void test_set_and_held(void)
{
    static const unsigned a[4] = {15, 12, 10, 8}, pct[4] = {100, 67, 55, 43};
    mock_sm_set_wall_fitted(true);
    for (unsigned k = 0; k < 4; k++) {
        ready_with(COOK_PREF_F);
        back(8);
        for (unsigned i = 0; i < k; i++) knob(-1);
        if (k == 3) knob(-1);
        char w[24];
        snprintf(w, sizeof w, "WALL LIMIT %u A", a[k]);
        SAYS(w);
        TEST_ASSERT_EQUAL_UINT32(k << 2 | COOK_PREF_F, cook_memory_store()->prefs_load()); /* the unit stays */
        ready_with(k << 2 | COOK_PREF_F); /* as after a power cut */
        mock_sm_set_armed(true);
        s_pan.water_kg = 3.0f;
        press(BUTTON_START);
        const unsigned writes = mock_sm_flash_writes;
        bool said = false;
        for (int i = 0; i < 600; i++) { cook(1); said = said || !strcmp(words(), w); }
        TEST_ASSERT_TRUE(said == (k > 0));
        const unsigned p = most(48000);
        TEST_ASSERT_EQUAL_FLOAT((float)a[k], mock_sm_wall_a);
        TEST_ASSERT_TRUE(p <= pct[k] && p + 2u >= pct[k]);
        back(8); /* not while it cooks */
        TEST_ASSERT_TRUE(strncmp(words(), "WALL", 4) != 0 && strncmp(words(), "SHOW", 4) != 0);
        TEST_ASSERT_EQUAL_UINT32(writes, mock_sm_flash_writes);
        TEST_ASSERT_EQUAL_UINT32(0u, mock_sm_armed_writes());
        mock_sm_set_armed(false);
    }
}
/* The slower speed and the lower limit: whichever is less. And taken away, the next cook has all of it. */
static void test_it_only_lowers(void)
{
    mock_sm_set_wall_fitted(true);
    ready_with(1u << 2);
    sm_get_context()->intensity_level = 4;
    s_pan.water_kg = 3.0f;
    press(BUTTON_START);
    const unsigned slow = most(48000);
    TEST_ASSERT_TRUE(slow <= 40u && slow >= 38u);
    ready();
    s_pan.water_kg = 3.0f;
    press(BUTTON_START);
    TEST_ASSERT_EQUAL_UINT32(100u, most(48000));
    TEST_ASSERT_EQUAL_FLOAT(15.0f, mock_sm_wall_a);
}
/* At the least limit 2 kg of cold water still reaches 90 C, in the time PREHEAT has. */
static void test_a_pot_still_gets_hot(void)
{
    mock_sm_set_wall_fitted(true);
    ready_with(3u << 2);
    s_pan.water_kg = 2.0f;
    state_machine_set_target_temp(90);
    start_and_reach();
    TEST_ASSERT_TRUE(most(30000) <= 43u);
    TEST_ASSERT_TRUE(fabsf(s_pan.t_read - 90.0f) < 3.0f);
}
int main(void)
{
    UnityBegin("test_wall_menu.c");
    RUN_TEST(test_words);
    RUN_TEST(test_only_where_the_board_can_hold_it);
    RUN_TEST(test_set_and_held);
    RUN_TEST(test_it_only_lowers);
    RUN_TEST(test_a_pot_still_gets_hot);
    return UnityEnd();
}
