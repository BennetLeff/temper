/* What a cook tells the person, on the real state machine and the modelled pan of test_bench_cooker.c: the timer's end, the target reached, the
 * food's temperature, a cook that the mains cut off, COOLING without a reading. */
#define main bench_main
#include "test_bench_cooker.c"
#undef main
extern uint64_t s_cut_word;
extern unsigned mock_sm_flash_writes;
extern float mock_sm_shown_c;
extern uint32_t mock_sm_last_beep_ms;
#define SAYS(w) TEST_ASSERT_EQUAL_STRING(w, mock_sm_get_last_display_message())
#define STATE(s) TEST_ASSERT_EQUAL_INT(s, state_machine_get_state())
static uint32_t beeps(int n) { const uint32_t b = mock_sm_get_buzzer_beeps(); ticks(n); return mock_sm_get_buzzer_beeps() - b; }

/* The end of the timer: a beep every 3 s until something is touched, else for 5 min. It goes on through COOLING and READY. */
static void test_timer_end_is_heard(void)
{
    for (int touch = 0; touch <= 1; touch++) {
        set_timer(1, COOK_END_STOP);
        start_and_reach();
        const uint32_t b = mock_sm_get_buzzer_beeps();
        for (int i = 0; i < 12000 && state_machine_get_state() == STATE_HEATING; i++) tick();
        TEST_ASSERT_FALSE(state_machine_get_state() == STATE_HEATING);
        ticks(1500);
        TEST_ASSERT_TRUE(mock_sm_get_buzzer_beeps() - b >= 5u);
        if (touch) press(BUTTON_STOP);
        const uint32_t more = beeps(40000);
        if (touch) TEST_ASSERT_EQUAL_UINT32(0u, more);
        else TEST_ASSERT_TRUE(more >= 93u && more <= 96u);
        TEST_ASSERT_EQUAL_UINT32(0u, beeps(2000));
        STATE(STATE_IDLE);
    }
    set_timer(1, COOK_END_KEEP_WARM); /* and while it keeps warm */
    start_and_reach();
    ticks(6600);
    SAYS("KEEP WARM");
    TEST_ASSERT_TRUE(beeps(3000) >= 9u);
    knob(-1);
    TEST_ASSERT_EQUAL_UINT32(0u, beeps(3000));
}

/* One beep at the target; one more after it was turned up. */
static void test_target_reached_is_heard(void)
{
    ready();
    knob(-20);
    const uint32_t b = mock_sm_get_buzzer_beeps();
    start_and_reach();
    ticks(60000);
    TEST_ASSERT_EQUAL_UINT32(1u, mock_sm_get_buzzer_beeps() - b);
    TEST_ASSERT_EQUAL_UINT32(BEEP_ARRIVED_MS, mock_sm_last_beep_ms);
    TEST_ASSERT_TRUE(mock_sm_shown_c > 75.0f && mock_sm_shown_c < 85.0f);
    knob(12);
    ticks(60000);
    TEST_ASSERT_EQUAL_UINT32(2u, mock_sm_get_buzzer_beeps() - b);
}

static void test_probe_cook_shows_the_food(void)
{
    ready();
    probe_on(60);
    press(BUTTON_START);
    cook(6000);
    SAYS("FOOD, PREHEATING");
    TEST_ASSERT_FLOAT_WITHIN(1.0f, s_probe_c, mock_sm_shown_c);
    TEST_ASSERT_TRUE(s_pan.t_read > mock_sm_shown_c + 3.0f);
    for (int i = 0; i < 400000 && !sm_get_context()->probe.reached; i++) cook(1);
    cook(500);
    TEST_ASSERT_EQUAL_UINT32(BEEP_ARRIVED_MS, mock_sm_last_beep_ms);
    SAYS("FOOD, HEATING");
    TEST_ASSERT_FLOAT_WITHIN(1.0f, s_probe_c, mock_sm_shown_c);
}

/* The mains dips in the middle: after off and on the old target and the time left are shown, and nothing heats without a START of its own. */
static void restart(void) /* the program starts again; its settings memory is still there */
{
    mock_sm_set_stage_tripped(false);
    mock_sm_set_arm(POWER_ARM_NEEDS_RESET, true);
    state_machine_init();
    ticks(50);
}
static void dip(void) { mock_sm_set_fault_cause("MAINS DIPPED"); mock_sm_set_stage_tripped(true); ticks(10); STATE(STATE_FAULT); }
static bool heats(void) { return mock_sm_get_power_level() > 0u || state_machine_get_state() == STATE_PAN_DET || state_machine_get_state() == STATE_PREHEAT; }
static void test_after_a_mains_dip(void)
{
    set_timer(30, COOK_END_KEEP_WARM);
    knob(0);
    sm_get_context()->target_temperature = 85.0f;
    const unsigned w0 = mock_sm_flash_writes;
    start_and_reach();
    ticks(60 * 100);
    TEST_ASSERT_EQUAL_UINT32(w0, mock_sm_flash_writes); /* never while the bridge is armed */
    TEST_ASSERT_TRUE(s_cut_word == 0u);
    dip();
    TEST_ASSERT_TRUE(s_cut_word != 0u && mock_sm_flash_writes == w0 + 1u);
    restart();
    TEST_ASSERT_TRUE(s_cut_word == 0u); /* used once */
    bool prompt = false, cut = false;
    for (int i = 0; i < 500; i++) {
        tick();
        prompt |= !strcmp(mock_sm_get_last_display_message(), "PRESS START");
        cut |= !strcmp(mock_sm_get_last_display_message(), "CUT OFF 85C 0:29");
    }
    TEST_ASSERT_TRUE(prompt && cut);
    TEST_ASSERT_EQUAL_FLOAT(85.0f, mock_sm_shown_c);
    press(BUTTON_START); /* arms, and no more: the old target must have been seen in READY first */
    mock_sm_set_arm(POWER_ARM_READY, false);
    for (int i = 0; i < 6000; i++) { tick(); TEST_ASSERT_FALSE(heats()); }
    STATE(STATE_IDLE);
    SAYS("CUT OFF 85C 0:29");
    TEST_ASSERT_EQUAL_UINT32(29u * 60000u, sm_get_context()->timer_set_ms);
    TEST_ASSERT_EQUAL_INT(COOK_END_KEEP_WARM, sm_get_context()->timer_end);
    press(BUTTON_START);
    ticks(100);
    TEST_ASSERT_TRUE(heats());
    TEST_ASSERT_EQUAL_FLOAT(85.0f, sm_get_context()->target_temperature);
    /* a touch, and it is READY with that target; a fault outside a cook keeps nothing */
    dip();
    restart();
    press(BUTTON_BACK);
    mock_sm_set_arm(POWER_ARM_READY, false);
    ticks(200);
    knob(1);
    ticks(600);
    SAYS("READY");
    TEST_ASSERT_EQUAL_FLOAT(86.0f, sm_get_context()->target_temperature);
    dip();
    TEST_ASSERT_TRUE(s_cut_word == 0u);
    restart();
    TEST_ASSERT_EQUAL_FLOAT(100.0f, sm_get_context()->target_temperature);
    /* a word that is none */
    s_cut_word = 0x5123456789ABCDEFull;
    restart();
    TEST_ASSERT_EQUAL_FLOAT(100.0f, sm_get_context()->target_temperature);
}

/* COOLING ends when the heatsink reads under 50 C. A bead that reads nothing: say so after 5 s; nothing heats. */
static void test_cooling_without_a_reading(void)
{
    ready();
    start_and_reach();
    mock_sm_set_heatsink_temperature(60.0f);
    press(BUTTON_STOP);
    ticks(200);
    SAYS("COOLING");
    mock_sm_set_heatsink_temperature(NAN);
    ticks(400);
    SAYS("COOLING");
    ticks(200);
    SAYS("HEATSINK SENSOR J2");
    ticks(3000);
    STATE(STATE_COOLDOWN);
    TEST_ASSERT_EQUAL_UINT32(0u, mock_sm_get_power_level());
    mock_sm_set_heatsink_temperature(55.0f);
    ticks(5);
    SAYS("COOLING");
    mock_sm_set_heatsink_temperature(45.0f);
    ticks(5);
    STATE(STATE_IDLE);
}

int main(void)
{
    UnityBegin("test_comforts.c");
    RUN_TEST(test_timer_end_is_heard);
    RUN_TEST(test_target_reached_is_heard);
    RUN_TEST(test_probe_cook_shows_the_food);
    RUN_TEST(test_after_a_mains_dip);
    RUN_TEST(test_cooling_without_a_reading);
    return UnityEnd();
}
