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
static bool on_button(button_id_t b) { return ui_panel_pressed(&P, b, U); }
static void on_enable(button_id_t b, bool on) { ui_panel_enable(&P, b, on); }
static const char *on_words(void) { return ui_panel_words(&P, U); }

static void t10(void)
{
    for (int k = 0; k < 10; k++) {
        U++;
        ui_panel_pass(&P, U, true, platform_debounce_step(&D, R, UI_DEBOUNCE_POLLS), U % 5u == 0u, knob_ ? KNOB_PRESENT : KNOB_ABSENT, pushed_, 0);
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
    run(2);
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
    TEST_ASSERT_TRUE(says("START IS HELD OR WET"));
    UP(UI_BIT_BTN_START);
    run(60);
    TARGET(60.0f);
    TEST_ASSERT_TRUE(says("PRESS START FOR 95 C"));
    /* the knob comes off, and START is touched with it: that is a STOP */
    knob_ = false;
    run(0.02);
    DOWN(UI_BIT_BTN_START);
    run(0.3);
    TARGET(60.0f);
    TEST_ASSERT_FALSE(state_machine_get_state() == STATE_HEATING);
    knob_ = true;
}
/* Water on START since the timer ran: it closes and opens. It is named, and is no answer; wiped dry, a press is. */
static void test_a_wet_start_goes_up_no_step(void)
{
    near_the_step();
    sm_get_context()->cooking_time_ms = 20000u;
    for (int n = 0; n < 6000; n++) {
        if (n % 25 < 7) DOWN(UI_BIT_BTN_START); else UP(UI_BIT_BTN_START);
        t10();
        TARGET(60.0f);
    }
    TEST_ASSERT_TRUE(says("START IS WET: WIPE IT"));
    UP(UI_BIT_BTN_START);
    run(32);
    TEST_ASSERT_TRUE(says("PRESS START FOR 95 C"));
    tap(UI_BIT_BTN_START);
    TARGET(95.0f);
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
    return UnityEnd();
}
