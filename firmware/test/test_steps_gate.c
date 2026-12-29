/* The START that lets a program go up a step, through the real panel logic and knob gate: a jammed or wet START, a lifted knob. */
/* The panel in front of the state machine, as in test_start_gate.c. */
#define main bench_main
#include "test_bench_cooker.c"
#undef main
#include "../main/platform/ui_board_map.h"
#include "../main/platform/ui_panel.h"

extern bool (*mock_sm_buttons)(button_id_t);
extern void (*mock_sm_enable)(button_id_t, bool);
extern const char *(*mock_sm_words)(void);

static ui_panel_t P;
static platform_debounce_t D;
static uint32_t U;            /* the panel's own clock, ms */
static uint8_t R = 0xFFu;     /* the expander's byte */
static bool pushed_, knob_ = true;
static int turn_;             /* clicks of the knob, in the next pass */
static bool on_button(button_id_t b) { return ui_panel_pressed(&P, b, U); }
static void on_enable(button_id_t b, bool on) { ui_panel_enable(&P, b, on); }
static const char *on_words(void) { return ui_panel_words(&P, U); }

static void t10(void)
{
    for (int k = 0; k < 10; k++) {
        U++;
        ui_panel_pass(&P, U, true, platform_debounce_step(&D, R, UI_DEBOUNCE_POLLS), U % 5u == 0u, knob_ ? KNOB_PRESENT : KNOB_ABSENT, pushed_, k ? 0 : turn_);
        turn_ = 0;
    }
    tick();
}
static void run(double s) { for (int n = (int)(s * 100); n > 0; n--) t10(); }
#define DOWN(bit) (R = (uint8_t)(R & ~(bit)))
#define UP(bit)   (R = (uint8_t)(R | (bit)))
static void tap(uint8_t bit) { DOWN(bit); run(0.1); UP(bit); run(0.4); }
static bool heats(void) { const system_state_t s = state_machine_get_state(); return s == STATE_PAN_DET || s == STATE_PREHEAT || s == STATE_HEATING || mock_sm_get_power_level() > 0u; }
static bool never_heats(double s) { for (int n = (int)(s * 100); n > 0; n--) { t10(); if (heats()) return false; } return true; }
static bool until(system_state_t s, double sec) { for (int n = (int)(sec * 100); n > 0; n--) { if (state_machine_get_state() == s) return true; t10(); } return false; }
static bool says(const char *w) /* over hot glass the words take turns with that */
{
    for (int n = 0; n < 210 && !strcmp(mock_sm_get_last_display_message(), "HOT GLASS"); n++) t10();
    const char *is = mock_sm_get_last_display_message();
    return !strcmp(is, w) || (!strcmp(w, "READY") && !strcmp(is, "READY - HOT GLASS"));
}
/* Within the next few seconds: the question and why START does nothing take turns. */
static bool shows(const char *w)
{
    for (int n = 0; n < 650; n++) { if (!strcmp(mock_sm_get_last_display_message(), w)) return true; t10(); }
    return false;
}

static void on(void)
{
    R = 0xFFu; pushed_ = false; knob_ = true;
    platform_debounce_init(&D);
    ui_panel_init(&P, U, true);
    power_up(1.0f, 1800.0f, 0.0f, 1000.0f);
    mock_sm_set_heatsink_temperature(35.0f);
}
/* Armed by BACK, in READY, nothing pressed. */
static void idle(void)
{
    on();
    run(0.5);
    tap(UI_BIT_BTN_BACK);
    mock_sm_set_arm(POWER_ARM_READY, false);
    run(10); /* the first START after the switch-on needs it (KNOB_FIRST_MS) */
    TEST_ASSERT_EQUAL_INT(STATE_IDLE, state_machine_get_state());
}
extern const cook_memory_t *cook_memory_store(void);
#define TARGET(c) TEST_ASSERT_EQUAL_FLOAT(c, sm_get_context()->target_temperature)
/* 60 C for a minute, then 95 C: up to the moment when the minute is nearly over. */
static void near_the_step(void)
{
    const cook_settings_t s = {.target_c = 95.0f, .timer_min = 1u, .speed = 10};
    (void)cook_memory_store()->save(1u, cook_memory_pack(&s));
    mock_sm_buttons = on_button;
    mock_sm_enable = on_enable;
    mock_sm_words = on_words;
    idle();
    sm_get_context()->target_temperature = 60.0f;
    sm_get_context()->timer_end = COOK_END_M1;
    state_machine_set_timer(true, 60000u);
    tap(UI_BIT_BTN_START);
    TEST_ASSERT_TRUE(until(STATE_HEATING, 1200));
    for (int i = 0; i < 100000 && sm_get_context()->cooking_time_ms > 900u; i++) t10();
    TARGET(60.0f);
}
static void test_a_jammed_start_goes_up_no_step(void)
{
    /* down before the question, held for a minute, let go: answers nothing */
    near_the_step();
    DOWN(UI_BIT_BTN_START);
    run(60);
    TARGET(60.0f);
    TEST_ASSERT_TRUE(shows("START IS HELD OR WET") && shows("PRESS START FOR 95 C"));
    UP(UI_BIT_BTN_START);
    run(60);
    TARGET(60.0f);
    TEST_ASSERT_TRUE(shows("TURN KNOB, THEN START") && shows("PRESS START FOR 95 C"));
    /* the knob comes off, and START is touched with it: that is a STOP */
    knob_ = false;
    run(0.02);
    DOWN(UI_BIT_BTN_START);
    run(0.3);
    TARGET(60.0f);
    TEST_ASSERT_FALSE(state_machine_get_state() == STATE_HEATING);
    knob_ = true;
}
/* Water on START since the timer ran: it closes and opens. It is named, and is no answer; wiped dry and a click of the knob later, a press is. */
static void test_a_wet_start_goes_up_no_step(void)
{
    near_the_step();
    sm_get_context()->cooking_time_ms = 20000u;
    for (int n = 0; n < 6000; n++) {
        if (n % 25 < 7) DOWN(UI_BIT_BTN_START); else UP(UI_BIT_BTN_START);
        t10();
        TARGET(60.0f);
    }
    TEST_ASSERT_TRUE(shows("START IS WET: WIPE IT"));
    UP(UI_BIT_BTN_START);
    run(32);
    TEST_ASSERT_TRUE(shows("TURN KNOB, THEN START") && shows("PRESS START FOR 95 C"));
    tap(UI_BIT_BTN_START);
    TARGET(60.0f);
    run(32); /* that was one more for nothing */
    turn_ = 1;
    run(0.1);
    TARGET(60.0f);
    tap(UI_BIT_BTN_START);
    TARGET(95.0f);
}

/* A person who presses too early, while the timer still runs or in the question's first moment: one click, one START, and the click is no setting.
 * It neither moves the target nor covers the question (review of the programs, 2026-12-29: 60 became 61 C). */
static void test_the_click_is_no_setting(void)
{
    for (int early = 0; early < 2; early++) for (int dir = -1; dir < 2; dir += 2) {
        near_the_step();
        if (early) {
            tap(UI_BIT_BTN_START);
            run(1.5);
        } else {
            for (int n = 0; n < 400 && strcmp(mock_sm_get_last_display_message(), "PRESS START FOR 95 C"); n++) t10();
            tap(UI_BIT_BTN_START);
        }
        TARGET(60.0f);
        TEST_ASSERT_TRUE(shows("TURN KNOB, THEN START"));
        turn_ = dir;
        for (int n = 0; n < 60; n++) {
            t10();
            TARGET(60.0f);
            TEST_ASSERT_FALSE(cook_menu_showing(&sm_get_context()->menu));
        }
        TEST_ASSERT_TRUE(says("PRESS START FOR 95 C") || says("HOT GLASS"));
        tap(UI_BIT_BTN_START); /* at once: the question has stood there before */
        TARGET(95.0f);
        TEST_ASSERT_TRUE(state_machine_get_state() == STATE_HEATING);
    }
    /* nothing asked for a click: the knob is a setting, as ever */
    near_the_step();
    run(5);
    turn_ = 1;
    run(0.1);
    TARGET(61.0f);
    /* in the cook a useless START asks for nothing yet: the click is a setting there and frees nothing */
    near_the_step();
    sm_get_context()->cooking_time_ms = 20000u;
    tap(UI_BIT_BTN_START);
    turn_ = 1;
    run(0.1);
    TARGET(61.0f);
    run(26);
    TEST_ASSERT_TRUE(shows("TURN KNOB, THEN START"));
}
/* The same in READY after a cook: that click only frees START, the next ones set. */
static void test_the_click_in_ready(void)
{
    near_the_step();
    tap(UI_BIT_BTN_START);
    tap(UI_BIT_BTN_STOP);
    TEST_ASSERT_TRUE(until(STATE_IDLE, 60));
    TEST_ASSERT_TRUE(shows("TURN KNOB, THEN START"));
    turn_ = 1;
    run(0.5);
    TARGET(60.0f);
    TEST_ASSERT_TRUE(!says("TURN KNOB, THEN START"));
    turn_ = 1;
    run(0.5);
    TARGET(61.0f);
    turn_ = -1;
    run(0.5);
    TARGET(60.0f);
    tap(UI_BIT_BTN_START);
    TEST_ASSERT_TRUE(heats());
}
/* Ten minutes and nobody, then keep warm: START is held then, or wet. All three lines come, and START goes on after the click. */
static void test_the_question_after_the_fall(void)
{
    near_the_step();
    run(595);
    TEST_ASSERT_FALSE(sm_get_context()->keep_warm);
    run(10);
    TEST_ASSERT_TRUE(sm_get_context()->keep_warm);
    TEST_ASSERT_EQUAL_FLOAT(60.0f, sm_get_context()->warm_c); /* never up to 65 */
    TEST_ASSERT_TRUE(shows("KEEP WARM 60 C") && shows("PRESS START FOR 95 C"));
    DOWN(UI_BIT_BTN_START);
    DOWN(UI_BIT_BTN_BACK); /* not a press: BACK is down too */
    run(0.1);
    UP(UI_BIT_BTN_START);
    UP(UI_BIT_BTN_BACK);
    run(8);
    TEST_ASSERT_TRUE(shows("TURN KNOB, THEN START") && shows("KEEP WARM 60 C") && shows("PRESS START FOR 95 C") && shows("TURN KNOB, THEN START"));
    TEST_ASSERT_EQUAL_FLOAT(60.0f, sm_get_context()->warm_c);
    turn_ = 1;
    run(0.5);
    TEST_ASSERT_EQUAL_FLOAT(60.0f, sm_get_context()->warm_c);
    tap(UI_BIT_BTN_START);
    TARGET(95.0f);
    TEST_ASSERT_FALSE(sm_get_context()->keep_warm);
}
static void test_stop_with_start_ends_it(void)
{
    near_the_step();
    run(5);
    DOWN(UI_BIT_BTN_START);
    DOWN(UI_BIT_BTN_STOP);
    run(0.2);
    UP(UI_BIT_BTN_START);
    UP(UI_BIT_BTN_STOP);
    TARGET(60.0f);
    TEST_ASSERT_TRUE(never_heats(600));
    TARGET(60.0f);
}
int main(void)
{
    UnityBegin("test_steps_gate.c");
    RUN_TEST(test_a_jammed_start_goes_up_no_step);
    RUN_TEST(test_a_wet_start_goes_up_no_step);
    RUN_TEST(test_stop_with_start_ends_it);
    RUN_TEST(test_the_click_is_no_setting);
    RUN_TEST(test_the_click_in_ready);
    RUN_TEST(test_the_question_after_the_fall);
    return UnityEnd();
}
