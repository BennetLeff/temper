/* The sprung sensor's range as it would ship (its top setting is COOK_SPRUNG_TOP_C, not the 250 the other tests are built with): what can be set, the question after
 * 30 minutes over 230 C, and the words after a stop that may be a pan put back or a stage that stays on. */
#include "sprung_cooker_rig.h"
#include "../components/control/bench_cooker.h"
#include "../components/control/cook_ask.h"
void setUp(void) { s_lies = false; }
void tearDown(void) {}
extern const char *mock_sm_get_fault_line(void);
extern uint32_t mock_sm_get_buzzer_beeps(void);
#define SAYS(w) TEST_ASSERT_EQUAL_STRING(w, mock_sm_get_last_display_message())
#define STATE(s) TEST_ASSERT_EQUAL_INT(s, state_machine_get_state())
static void press(button_id_t b)
{
    mock_sm_press_button(b);
    run_s(0.05f);
    mock_sm_release_button(b);
    run_s(0.05f);
}
static void pan(int kind, uint32_t seed)
{
    rig_new(kind, 0.0f, 0.0f);
    P.rng = 77u + 104729u * seed;
    P.h_c = 3000.0f;
    P.gap_mm = 0.0f;
    P.bead_err_k = 0.0f;
    P.stage_w = 1750.0f;
}
/* In HEATING at this setting. */
static void hold(int kind, uint32_t seed, float set)
{
    pan(kind, seed);
    rig_power_up();
    rig_start(set);
    for (int s = 0; s < 2690 && state_machine_get_state() == STATE_PREHEAT; s++) run_s(1.0f);
    STATE(STATE_HEATING);
}

static void test_the_top_setting(void)
{
    TEST_ASSERT_EQUAL_FLOAT(240.0f, COOK_MAX_TARGET_C);
    TEST_ASSERT_EQUAL_FLOAT(250.0f, COOK_PAN_CAP_C); /* the cap is not touched */
    pan(RP_CLAD, 0u);
    rig_power_up();
    state_machine_set_target_temp(235.0f);
    state_machine_set_target_temp(241.0f); /* refused */
    TEST_ASSERT_EQUAL_FLOAT(235.0f, sm_get_context()->target_temperature);
    for (int i = 0; i < 40; i++) press(BUTTON_TEMP_UP);
    TEST_ASSERT_EQUAL_FLOAT(240.0f, sm_get_context()->target_temperature);
}

/* Asks within these seconds, the words in turn. */
static bool asks_within(float s)
{
    for (; s > 0.0f; s -= 0.1f) {
        run_s(0.1f);
        if (it_asks()) return true;
    }
    return false;
}
static void test_it_asks_after_30_minutes(void)
{
    enum { ANSWER, SILENCE, TIMER, KNOB, ONE_CLICK, OTHERS, AT_230, KINDS_OF };
    for (int k = 0; k < KINDS_OF; k++) {
        hold(RP_CLAD, 1u + (uint32_t)k, k == AT_230 ? 230.0f : 235.0f);
        if (k == TIMER) state_machine_set_timer(true, 7200000u);
        const uint32_t b0 = mock_sm_get_buzzer_beeps();
        for (int s = 0; s < 179; s++) { /* a knob brushed against, a wet button, somebody who sets things: none of it puts it off (to and fro over 230: test_cook_ask.c) */
            if (k == KNOB && s % 20 == 10) press(BUTTON_TEMP_UP);
            if (k == ONE_CLICK && s % 70 == 10) press(BUTTON_BACK);
            if (k == OTHERS && s % 40 == 10) press(BUTTON_START);
            if (k == OTHERS && s == 100) answer(); /* before it asks */
            run_s(10.0f);
        }
        STATE(STATE_HEATING);
        if (k != KNOB) TEST_ASSERT_TRUE(mock_sm_get_buzzer_beeps() - b0 <= 1u); /* the target reached; again after each raise */
        if (k == AT_230) {
            TEST_ASSERT_FALSE(asks_within(1800.0f));
            STATE(STATE_HEATING);
            continue;
        }
        TEST_ASSERT_TRUE(asks_within(15.0f));
        const uint32_t b1 = mock_sm_get_buzzer_beeps();
        run_s(2.0f);
        TEST_ASSERT_TRUE(it_asks()); /* both lines are up to 21 characters and take turns */
        if (k == KNOB) {
            click_knob(BUTTON_TEMP_UP);
            SAYS("NOW PRESS BACK");
        }
        if (k == OTHERS) press(BUTTON_START);
        if (k == ONE_CLICK) {
            press(BUTTON_BACK);
            run_s(0.1f);
            TEST_ASSERT_TRUE(it_asks());
        }
        run_s(80.0f);
        STATE(STATE_HEATING);
        TEST_ASSERT_TRUE(mock_sm_get_buzzer_beeps() - b1 >= 25u);
        if (k == ANSWER) {
            answer();
            const uint32_t b2 = mock_sm_get_buzzer_beeps();
            TEST_ASSERT_FALSE(it_asks());
            TEST_ASSERT_FALSE(cook_menu_showing(&sm_get_context()->menu)); /* that changed nothing */
            TEST_ASSERT_FALSE(asks_within(1790.0f));
            STATE(STATE_HEATING);
            TEST_ASSERT_EQUAL_FLOAT(235.0f, sm_get_context()->target_temperature);
            TEST_ASSERT_EQUAL_UINT32(b2, mock_sm_get_buzzer_beeps());
            TEST_ASSERT_TRUE(asks_within(15.0f)); /* and again, 30 minutes after the answer */
            continue;
        }
        for (int s = 0; s < 450 && strcmp(mock_sm_get_last_display_message(), "NOBODY ANSWERED") != 0; s++) run_s(0.1f);
        SAYS("NOBODY ANSWERED");
        TEST_ASSERT_EQUAL_UINT32(0u, mock_sm_get_power_level());
        run_s(5.0f);
        TEST_ASSERT_FALSE(heating_state());
        TEST_ASSERT_EQUAL_INT(FAULT_NONE, state_machine_get_fault());
        for (int s = 0; s < 1200; s++) {
            TEST_ASSERT_EQUAL_UINT32(0u, mock_sm_get_power_level());
            run_s(1.0f);
        }
    }
}
/* The probe's own time nearly over while the question over 230 C stands: that question goes first, and it beeps every 3 s, not more. */
extern void mock_sm_set_food_probe(bool in, float c);
static void test_both_at_once(void)
{
    hold(RP_CLAD, 12u, 235.0f);
    mock_sm_set_food_probe(true, 150.0f);
    TEST_ASSERT_TRUE(asks_within(1810.0f));
    sm_get_context()->use_probe = true;
    sm_get_context()->probe.used_ms = PROBE_COOK_MAX_MS - 300000u;
    const uint32_t b = mock_sm_get_buzzer_beeps();
    run_s(30.0f);
    STATE(STATE_HEATING);
    TEST_ASSERT_TRUE(it_asks());
    TEST_ASSERT_TRUE(mock_sm_get_buzzer_beeps() - b <= 12u);
    answer();
    run_s(6.0f);
    SAYS("SET TIMER: 4 H NEARLY");
}
static bool told_wet(void) { return !strcmp(mock_sm_get_last_display_message(), "BACK IS WET: WIPE IT"); }
/* A BACK pressed singly before it asks is believed; one that closes by itself while it asks is wet: it says so, and is not. */
static void test_a_restless_back(void)
{
    for (int wet = 0; wet < 2; wet++) {
        hold(RP_CLAD, 11u, 235.0f);
        run_s(1700.0f);
        for (int i = 0; i < 6; i++) { press(BUTTON_BACK); run_s(12.0f); }
        TEST_ASSERT_TRUE(asks_within(60.0f) && !told_wet());
        for (int i = 0; wet && i < 2; i++) { run_s(4.0f); press(BUTTON_BACK); }
        run_s(4.0f);
        TEST_ASSERT_EQUAL_INT(wet, told_wet());
        answer();
        TEST_ASSERT_EQUAL_INT(wet, told_wet() || cook_menu_showing(&sm_get_context()->menu));
        for (int i = 0; i < 12 && heating_state(); i++) { run_s(10.0f); if (wet) press(BUTTON_BACK); }
        TEST_ASSERT_EQUAL_INT(!wet, heating_state());
    }
}
/* While it asks the knob still turns the heat down: the first click is the answer's, the next ones set, and BACK answers all the same. A menu that
 * was open when it came goes on first. */
static void test_the_knob_still_sets(void)
{
    hold(RP_CLAD, 13u, 238.0f);
    TEST_ASSERT_TRUE(asks_within(1810.0f));
    click_knob(BUTTON_TEMP_DOWN);
    TEST_ASSERT_EQUAL_FLOAT(238.0f, sm_get_context()->target_temperature);
    SAYS("NOW PRESS BACK");
    run_s(1.0f);
    click_knob(BUTTON_TEMP_DOWN);
    TEST_ASSERT_EQUAL_FLOAT(237.0f, sm_get_context()->target_temperature);
    int set = 0, now = 0;
    for (int i = 0; i < 20; i++) {
        run_s(0.1f);
        set += !strcmp(mock_sm_get_last_display_message(), "SET 237 C");
        now += !strcmp(mock_sm_get_last_display_message(), "NOW PRESS BACK");
    }
    TEST_ASSERT_TRUE(set >= 8 && now >= 8);
    press_back();
    TEST_ASSERT_EQUAL_FLOAT(237.0f, sm_get_context()->target_temperature);
    TEST_ASSERT_TRUE(!it_asks());
    run_s(6.0f);
    run_s(1770.0f);
    const uint32_t b = mock_sm_get_buzzer_beeps();
    for (int i = 0; i < 6; i++) { press_back(); run_s(4.0f); } /* in the menu as it comes */
    TEST_ASSERT_TRUE(cook_menu_showing(&sm_get_context()->menu) && !it_asks());
    const int field = (int)sm_get_context()->menu.field;
    press_back();
    TEST_ASSERT_TRUE(field != (int)sm_get_context()->menu.field); /* BACK is still the menu's */
    TEST_ASSERT_TRUE(mock_sm_get_buzzer_beeps() > b); /* and it asks already */
    TEST_ASSERT_TRUE(asks_within(6.0f));
    answer();
    TEST_ASSERT_FALSE(asks_within(60.0f));
    STATE(STATE_HEATING);
}
/* Water that opens the menu again and again does not hide it for ever: 30 s, then it asks. */
static void test_a_menu_that_never_closes(void)
{
    hold(RP_CLAD, 14u, 235.0f);
    run_s(1770.0f);
    const uint32_t b = mock_sm_get_buzzer_beeps();
    int s = 0;
    for (; s < 60 && !it_asks() && !told_wet(); s++) { press(BUTTON_BACK); run_s(1.9f); }
    TEST_ASSERT_TRUE(mock_sm_get_buzzer_beeps() - b >= 8u && s < 40);
    for (; heating_state() && s < 200; s++) { press(BUTTON_BACK); run_s(1.9f); }
    TEST_ASSERT_FALSE(heating_state());
}

/* Contact fades from 170 C on, the alarm, the setting down to 150 C, the pan put back. stuck: from there on the stage stays on. */
static bool put_back(int kind, uint32_t seed, bool stuck, bool lies)
{
    hold(kind, seed, 170.0f);
    run_s(200.0f);
    if (!heating_state()) return false;
    const float good = P.h_c;
    for (int s = 0; s < 900 && strcmp(mock_sm_get_last_display_message(), "PAN MUST TOUCH SENSOR") != 0; s++) {
        P.h_c = good * powf(5.0f / good, fminf((float)s / 600.0f, 1.0f));
        run_s(1.0f);
    }
    run_s(10.0f);
    state_machine_set_target_temp(150.0f);
    run_s(50.0f);
    if (!heating_state()) return false;
    P.h_c = good;
    s_lies = lies;
    if (stuck) P.stuck_w = P.stage_w;
    for (int s = 0; s < 1200 && heating_state(); s++) run_s(0.1f);
    P.stuck_w = 0.0f; /* the fault takes the 24 V away */
    return state_machine_get_fault() == FAULT_THERMAL_RUNAWAY;
}
static void neutral(void)
{
    static const char *const W[] = {"TAKE THE PAN OFF", "OFF 10 S, THEN ON", "AGAIN? DO NOT USE IT"};
    TEST_ASSERT_EQUAL_STRING("READING WENT UP", mock_sm_get_fault_line());
    int seen = 0;
    for (int i = 0; i < 200; i++) {
        run_s(0.1f);
        const char *m = mock_sm_get_last_display_message();
        TEST_ASSERT_TRUE(strlen(m) <= 21u && strstr(m, "RUNAWAY") == NULL);
        for (int j = 0; j < 3; j++) if (strcmp(m, W[j]) == 0) seen |= 1 << j;
    }
    TEST_ASSERT_EQUAL_INT(7, seen);
    /* the stop itself is as it was: latched, no power, BACK does not end it */
    press(BUTTON_BACK);
    run_s(2.0f);
    STATE(STATE_FAULT);
    TEST_ASSERT_EQUAL_INT(FAULT_THERMAL_RUNAWAY, state_machine_get_fault());
    TEST_ASSERT_EQUAL_UINT32(0u, mock_sm_get_power_level());
}
static void test_the_words_fit_both(void)
{
    int falsely = 0, real = 0;
    for (int k = 0; k < RP_KINDS; k++) for (uint32_t seed = 0; seed < 4; seed++) {
        if (put_back(k, 20u + seed, false, false)) {
            falsely++;
            neutral();
        }
        if (put_back(k, 20u + seed, true, true)) {
            TEST_ASSERT_EQUAL_INT(2, pan_control_supervisor_latch()); /* by the same rule: nothing here tells the two apart */
            real++;
            neutral();
        }
    }
    printf("pan put back over a lowered setting: %d of 20 stopped; the stage stuck on as well, current reading as asked: %d of 20\n", falsely, real);
    TEST_ASSERT_TRUE(falsely >= 3 && real >= 15);
}
/* Where the current shows it, or the contact was never lost, it says what it is. */
static void test_a_plain_runaway_keeps_its_name(void)
{
    for (int k = 0; k < 2; k++) {
        if (k == 0) TEST_ASSERT_TRUE(put_back(RP_CLAD, 40u, true, false));
        else {
            hold(RP_CLAD, 42u, 170.0f);
            run_s(200.0f);
            state_machine_set_target_temp(150.0f);
            s_lies = true;
            P.stuck_w = P.stage_w;
            for (int s = 0; s < 1200 && heating_state(); s++) run_s(0.1f);
            P.stuck_w = 0.0f;
        }
        STATE(STATE_FAULT);
        TEST_ASSERT_EQUAL_INT(k == 0 ? 1 : 2, pan_control_supervisor_latch());
        TEST_ASSERT_EQUAL_STRING("THERMAL RUNAWAY", mock_sm_get_fault_line());
    }
}

int main(void)
{
    UnityBegin("test_sprung_says.c");
    RUN_TEST(test_the_top_setting);
    RUN_TEST(test_it_asks_after_30_minutes);
    RUN_TEST(test_a_restless_back);
    RUN_TEST(test_both_at_once);
    RUN_TEST(test_the_knob_still_sets);
    RUN_TEST(test_a_menu_that_never_closes);
    RUN_TEST(test_the_words_fit_both);
    RUN_TEST(test_a_plain_runaway_keeps_its_name);
    return UnityEnd();
}
