/* What a cook tells the person, on the real state machine and the modelled pan of test_bench_cooker.c: the timer's end, the target reached, the
 * food's temperature, a cook that the mains cut off, COOLING without a reading. */
#define main bench_main
#include "test_bench_cooker.c"
#undef main
extern uint64_t s_cut_word, mock_sm_live;
extern unsigned mock_sm_flash_writes;
extern float mock_sm_shown_c;
extern uint32_t mock_sm_last_beep_ms;
#define SAYS(w) TEST_ASSERT_EQUAL_STRING(w, words())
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

/* The mains dips in the middle: after off and on the panel says what was cut off and that nothing heats. The old target is not set again. */
static void restart(void) /* the program starts again; its settings memory is still there */
{
    mock_sm_set_stage_tripped(false);
    mock_sm_set_arm(POWER_ARM_NEEDS_RESET, true);
    state_machine_init();
    ticks(50);
}
static void dip(void) { mock_sm_set_fault_cause("MAINS DIPPED"); mock_sm_set_stage_tripped(true); ticks(10); STATE(STATE_FAULT); }
enum { PROMPT = 1, WAS = 2, LEFT = 4, NOT = 8, HOT = 16, OTHER = 32 };
static int said(const char *was, const char *left) /* everything on the first line in 12 s */
{
    int m = 0;
    for (int i = 0; i < 1200; i++) {
        tick();
        const char *w = mock_sm_get_last_display_message();
        m |= !strcmp(w, was) ? WAS : !strcmp(w, left) ? LEFT : !strcmp(w, "NOT HEATING") ? NOT : !strcmp(w, "PRESS START") ? PROMPT : !strcmp(w, "HOT GLASS") ? HOT : OTHER;
    }
    return m;
}
static void as_new(void) /* everything is set as on any first start */
{
    const sm_context_t *c = sm_get_context();
    TEST_ASSERT_EQUAL_FLOAT(100.0f, c->target_temperature);
    TEST_ASSERT_TRUE(!c->cooking_timer_enabled && c->timer_set_ms == 0u && c->timer_end == COOK_END_STOP && c->intensity_level == 10 && !c->use_probe);
}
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
    TEST_ASSERT_EQUAL_INT(PROMPT | WAS | LEFT | NOT | HOT, said("STOPPED: WAS 85 C", "TIMER: 0:29 LEFT"));
    TEST_ASSERT_EQUAL_FLOAT(100.0f, mock_sm_shown_c);
    press(BUTTON_START); /* arms, and no more: what is set now must have been seen in READY first */
    mock_sm_set_arm(POWER_ARM_READY, false);
    for (int i = 0; i < 6000; i++) { tick(); TEST_ASSERT_FALSE(heats()); }
    STATE(STATE_IDLE);
    TEST_ASSERT_EQUAL_INT(WAS | LEFT | NOT | HOT, said("STOPPED: WAS 85 C", "TIMER: 0:29 LEFT"));
    as_new();
    knob(-1); /* a touch, and it is READY */
    ticks(600);
    SAYS("READY - HOT GLASS");
    TEST_ASSERT_EQUAL_FLOAT(99.0f, sm_get_context()->target_temperature);
    /* a fault outside a cook keeps nothing to tell, and leaves no target either */
    dip();
    TEST_ASSERT_TRUE(s_cut_word == 0u);
    restart();
    TEST_ASSERT_EQUAL_FLOAT(100.0f, sm_get_context()->target_temperature);
    /* a word that is none */
    s_cut_word = 0x5123456789ABCDEFull;
    restart();
    TEST_ASSERT_EQUAL_FLOAT(100.0f, sm_get_context()->target_temperature);
}

/* The processor starts again in the middle of a cook, without a fault: told in the same way, and nothing was written while it cooked. Not after a
 * cook that had ended, nor twice, nor from a word that is none. */
static void test_after_a_processor_reset(void)
{
    set_timer(30, COOK_END_KEEP_WARM);
    knob(0);
    sm_get_context()->target_temperature = 85.0f;
    const unsigned w0 = mock_sm_flash_writes;
    start_and_reach();
    ticks(65 * 100);
    restart();
    TEST_ASSERT_TRUE(mock_sm_live == 0u && mock_sm_flash_writes == w0);
    TEST_ASSERT_EQUAL_INT(PROMPT | WAS | LEFT | NOT | HOT, said("STOPPED: WAS 85 C", "TIMER: 0:29 LEFT"));
    as_new();
    press(BUTTON_START); /* arms, and no more */
    mock_sm_set_arm(POWER_ARM_READY, false);
    for (int i = 0; i < 6000; i++) { tick(); TEST_ASSERT_FALSE(heats()); }
    STATE(STATE_IDLE);
    restart(); /* in READY */
    TEST_ASSERT_EQUAL_INT(PROMPT | HOT, said("STOPPED: WAS 85 C", "TIMER: 0:29 LEFT"));
    mock_sm_set_arm(POWER_ARM_READY, false);
    ticks(400);
    press(BUTTON_START);
    ticks(500);
    TEST_ASSERT_TRUE(heats() && mock_sm_live != 0u);
    press(BUTTON_STOP);
    ticks(50);
    TEST_ASSERT_TRUE(mock_sm_live == 0u);
    mock_sm_live = 0x5123456789ABCDEFull;
    restart();
    TEST_ASSERT_EQUAL_INT(PROMPT | HOT, said("STOPPED: WAS 85 C", "TIMER: 0:29 LEFT"));
}

/* A hot cook with every setting changed, ended by a fault; then the program starts again, or the fault is cleared by hand. Whatever single
 * control is pressed then, nothing is set over the first target. */
static void test_no_press_brings_the_old_heat_back(void)
{
    for (int k = 0; k < 8; k++) {
        if ((k & 4) && !(k & 1)) continue; /* no fault to clear outside a cook here */
        ready();
        const float old_c = COOK_MAX_TARGET_C > 100.0f ? COOK_MAX_TARGET_C : 85.0f;
        sm_get_context()->target_temperature = old_c;
        sm_get_context()->intensity_level = 5;
        sm_get_context()->use_probe = true;
        mock_sm_set_food_probe(true, 22.0f);
        state_machine_set_timer(true, 1800000u);
        sm_get_context()->timer_end = COOK_END_REPEAT;
        if (!(k & 4)) { press(BUTTON_START); ticks(500); TEST_ASSERT_TRUE(heats()); } /* else not even started */
        TEST_ASSERT_EQUAL_FLOAT(old_c, sm_get_context()->target_temperature);
        if (k & 1) { dip(); restart(); }
        else {
            mock_sm_set_fan_running(false);
            for (int i = 0; i < 3000 && state_machine_get_state() != STATE_FAULT; i++) tick();
            STATE(STATE_FAULT);
            mock_sm_set_fan_running(true);
            mock_sm_set_arm(POWER_ARM_NEEDS_RESET, true);
            ticks(100);
            press(BUTTON_BACK);
            STATE(STATE_INIT);
        }
        as_new();
        press(k & 2 ? BUTTON_START : BUTTON_BACK);
        mock_sm_set_arm(POWER_ARM_READY, false);
        ticks(400);
        as_new();
        press(BUTTON_START);
        for (int i = 0; i < 3000; i++) { tick(); TEST_ASSERT_TRUE(sm_get_context()->target_temperature <= 100.0f); }
    }
}

/* COOLING ends when the heatsink reads under 50 C. A bead that reads nothing: say so after 5 s; nothing heats. */
static void test_cooling_without_a_reading(void)
{
    ready();
    start_and_reach();
    mock_sm_set_heatsink_temperature(60.0f);
    press(BUTTON_STOP);
    ticks(200);
    SAYS("COOLING - HOT GLASS");
    mock_sm_set_heatsink_temperature(NAN);
    ticks(400);
    SAYS("COOLING - HOT GLASS");
    ticks(200);
    SAYS("HEATSINK SENSOR J2");
    ticks(3000);
    STATE(STATE_COOLDOWN);
    TEST_ASSERT_EQUAL_UINT32(0u, mock_sm_get_power_level());
    mock_sm_set_heatsink_temperature(55.0f);
    ticks(5);
    SAYS("COOLING - HOT GLASS");
    mock_sm_set_heatsink_temperature(45.0f);
    ticks(5);
    STATE(STATE_IDLE);
}

extern float mock_glass_rim_c;
extern bool mock_sm_fahrenheit;
/* HOT GLASS after a cook, through COOLING and READY, a restart and a fault, until it is cool. It changes nothing about START. */
static void test_hot_glass_is_said(void)
{
    ready();
    SAYS("READY - HOT GLASS"); /* any start of the program: what came before is unknown */
    ticks(GLASS_HOLD_MS / 10u);
    SAYS("READY");
    start_and_reach();
    mock_sm_set_heatsink_temperature(60.0f);
    press(BUTTON_STOP);
    ticks(100);
    SAYS("COOLING - HOT GLASS");
    TEST_ASSERT_FLOAT_WITHIN(1.0f, s_pan.t_read, mock_sm_shown_c); /* not the heatsink's 60 */
    mock_sm_set_heatsink_temperature(45.0f);
    ticks(500);
    SAYS("READY - HOT GLASS");
    state_machine_init();
    mock_sm_set_arm(POWER_ARM_NEEDS_RESET, true);
    bool hot = false, prompt = false;
    for (int i = 0; i < 1000; i++) {
        tick();
        hot |= !strcmp(mock_sm_get_last_display_message(), "HOT GLASS");
        prompt |= !strcmp(mock_sm_get_last_display_message(), "PRESS START");
    }
    TEST_ASSERT_TRUE(hot && prompt);
    press(BUTTON_BACK);
    mock_sm_set_arm(POWER_ARM_READY, false);
    ticks(200);
    SAYS("READY - HOT GLASS");
    s_pan.t_read = s_pan.t_under = s_pan.t_water = 30.0f; /* the pan taken off, the glass cooled */
    for (int i = 0; i < 25000; i++) { s_pan.t_read = 30.0f; tick(); }
    SAYS("READY");
    mock_glass_rim_c = 80.0f; /* the bead alone */
    ticks(10);
    SAYS("READY - HOT GLASS");
    press(BUTTON_START);
    ticks(100);
    TEST_ASSERT_TRUE(heats());
    mock_sm_set_fan_running(false);
    ticks(10);
    STATE(STATE_FAULT);
    hot = false;
    for (int i = 0; i < 500; i++) { tick(); hot |= !strcmp(mock_sm_get_last_display_message(), "HOT GLASS"); }
    TEST_ASSERT_TRUE(hot);
}

/* Fahrenheit: the last setting in READY, kept over a restart; the target stays in whole degrees C. */
static void test_fahrenheit_is_kept(void)
{
    ready();
    back(7);
    SAYS("SHOW DEGREES C");
    knob(1);
    SAYS("SHOW DEGREES F");
    TEST_ASSERT_TRUE(mock_sm_fahrenheit);
    back(1);
    SAYS("SET 212 F");
    knob(-15);
    SAYS("SET 185 F");
    TEST_ASSERT_EQUAL_FLOAT(85.0f, sm_get_context()->target_temperature);
    mock_sm_fahrenheit = false;
    state_machine_init();
    mock_sm_set_arm(POWER_ARM_READY, false);
    ticks(200);
    TEST_ASSERT_TRUE(mock_sm_fahrenheit);
    back(1);
    SAYS("SET 212 F");
    start_and_reach(); /* not offered while it cooks: a flash write */
    back(5);
    SAYS("CONTROL: PAN");
    back(1);
    SAYS("SET 212 F");
}

/* The lock: START and the knob do nothing, over a restart too. A jammed BACK neither locks nor unlocks. */
static void hold_back(int n) { mock_sm_press_button(BUTTON_BACK); ticks(n); mock_sm_release_button(BUTTON_BACK); ticks(20); }
static void test_lock_against_children(void)
{
    ready();
    ticks(GLASS_HOLD_MS / 10u);
    hold_back(2000);
    hold_back(6000);
    ticks(600);
    SAYS("READY");
    mock_sm_press_button(BUTTON_BACK);
    ticks(350);
    SAYS("LET GO TO LOCK");
    mock_sm_release_button(BUTTON_BACK);
    ticks(10);
    SAYS("LOCKED");
    ticks(600);
    SAYS("LOCKED: HOLD BACK 3 S");
    for (int k = 0; k < 2; k++) {
        knob(-5);
        TEST_ASSERT_EQUAL_FLOAT(100.0f, sm_get_context()->target_temperature);
        for (int n = 0; n < 5; n++) press(BUTTON_START);
        hold_back(200);
        hold_back(7000);
        for (int i = 0; i < 1000; i++) { tick(); TEST_ASSERT_FALSE(heats()); }
        STATE(STATE_IDLE);
        state_machine_init();
        mock_sm_set_arm(POWER_ARM_NEEDS_RESET, true);
        ticks(50);
        press(BUTTON_START); /* arms; the START it asked for is not kept for later */
        mock_sm_set_arm(POWER_ARM_READY, false);
        ticks(200);
    }
    state_machine_init();
    mock_sm_set_arm(POWER_ARM_NEEDS_RESET, true);
    ticks(50);
    press(BUTTON_START);
    mock_sm_set_arm(POWER_ARM_READY, false);
    hold_back(330); /* unlocked within the time that a START at the prompt counts */
    SAYS("UNLOCKED");
    for (int i = 0; i < 1000; i++) { tick(); TEST_ASSERT_FALSE(heats()); }
    SAYS("READY - HOT GLASS");
    press(BUTTON_START);
    ticks(100);
    TEST_ASSERT_TRUE(heats());
}

/* No timer that ends it, and nobody there: over after 4 h. Any touch starts the 4 h again; a timer to STOP is left alone. */
static void test_a_cook_left_alone_ends(void)
{
    for (int k = 0; k < 4; k++) {
        if (k < 2) { ready(); knob(-15); }
        else { set_timer(k == 2 ? 60 : 300, k == 2 ? COOK_END_REPEAT : COOK_END_STOP); sm_get_context()->target_temperature = 85.0f; }
        start_and_reach();
        ticks(360000 * 4 - 150000); /* the 4 h run from the START */
        STATE(STATE_HEATING);
        if (k == 1) { knob(-1); ticks(360000 * 3); STATE(STATE_HEATING); ticks(360000 - 153000); STATE(STATE_HEATING); }
        const uint32_t b = mock_sm_get_buzzer_beeps();
        ticks(156000);
        if (k == 3) { STATE(STATE_HEATING); continue; }
        TEST_ASSERT_FALSE(state_machine_get_state() == STATE_HEATING);
        TEST_ASSERT_EQUAL_UINT32(0u, mock_sm_get_power_level());
        TEST_ASSERT_EQUAL_INT(FAULT_NONE, state_machine_get_fault());
        TEST_ASSERT_TRUE(mock_sm_get_buzzer_beeps() > b);
    }
}

/* A write to flash can hold both cores for 45 ms, and an armed stage takes that for a fault (OPEN.md R19): it goes down first. */
extern void mock_sm_set_armed(bool a);
extern unsigned mock_sm_armed_writes(void);
extern bool mock_sm_rest_with_power(void);
extern bool power_stage_armed(void);
extern void mock_soak_nvs_put(uint32_t v);
extern bool mock_soak_nvs_get(uint32_t *v);
extern uint32_t mock_soak_nvs_saves(void);
static void test_nothing_is_written_with_the_stage_armed(void)
{
    const uint32_t s0 = mock_soak_nvs_saves();
    mock_soak_nvs_put(900u); /* off for 15 minutes before this start */
    set_timer(3, COOK_END_KEEP_WARM);
    mock_sm_set_armed(true);
    unsigned w = mock_sm_flash_writes;
    start_and_reach();
    TEST_ASSERT_FALSE(mock_soak_nvs_get(NULL)); /* spent at START, before any power */
    ticks(60 * 100);
    press(BUTTON_STOP);
    ticks(20 * 60 * 100); /* 20 minutes in the empty kitchen */
    STATE(STATE_IDLE);
    TEST_ASSERT_EQUAL_UINT32(s0, mock_soak_nvs_saves());
    TEST_ASSERT_EQUAL_UINT32(w, mock_sm_flash_writes);
    /* by hand: the lock, the unit, a memory */
    hold_back(320);
    SAYS("LOCKED");
    hold_back(320);
    SAYS("UNLOCKED");
    TEST_ASSERT_TRUE(mock_sm_flash_writes == w + 2u && power_stage_armed());
    ticks(700);
    knob(-1);
    back(5);
    knob(1);
    hold_back(200);
    TEST_ASSERT_TRUE(strstr(mock_sm_get_last_display_message(), "SAVED") != NULL);
    TEST_ASSERT_TRUE(power_stage_armed());
    ticks(700);
    /* a fault in a cook that is no trip of the stage's own: its log and the cut-off cook. It stays down until the next self test. */
    press(BUTTON_START);
    ticks(1000);
    TEST_ASSERT_TRUE(heats());
    w = mock_sm_flash_writes;
    mock_sm_set_heatsink_temperature(120.0f);
    ticks(20);
    STATE(STATE_FAULT);
    TEST_ASSERT_TRUE(mock_sm_flash_writes == w + 1u && s_cut_word != 0u && !power_stage_armed());
    ticks(1000);
    TEST_ASSERT_FALSE(power_stage_armed());
    restart();
    TEST_ASSERT_TRUE(s_cut_word == 0u && power_stage_armed());
    state_machine_force_state(STATE_RUNAWAY_FAULT); /* and one that only a power cycle ends */
    ticks(20);
    TEST_ASSERT_FALSE(power_stage_armed());
    TEST_ASSERT_EQUAL_UINT32(0u, mock_sm_armed_writes());
    TEST_ASSERT_FALSE(mock_sm_rest_with_power());
}

int main(void)
{
    UnityBegin("test_comforts.c");
    RUN_TEST(test_timer_end_is_heard);
    RUN_TEST(test_target_reached_is_heard);
    RUN_TEST(test_probe_cook_shows_the_food);
    RUN_TEST(test_after_a_mains_dip);
    RUN_TEST(test_after_a_processor_reset);
    RUN_TEST(test_no_press_brings_the_old_heat_back);
    RUN_TEST(test_cooling_without_a_reading);
    RUN_TEST(test_hot_glass_is_said);
    RUN_TEST(test_fahrenheit_is_kept);
    RUN_TEST(test_lock_against_children);
    RUN_TEST(test_a_cook_left_alone_ends);
    RUN_TEST(test_nothing_is_written_with_the_stage_armed);
    return UnityEnd();
}
