/* A START that jams or stays wet starts nothing by itself: the real state machine, handlers, panel logic and knob gate, on the modelled pan of
 * test_bench_cooker.c. Every way back to a start is tried: STOP, the timer's end, a cleared fault, power-up, the menu, a refused START. */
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

/* Two starts in a row by two presses: what a person does goes on working. */
static void test_two_presses_two_cooks(void)
{
    idle();
    for (int n = 0; n < 2; n++) {
        tap(UI_BIT_BTN_START);
        TEST_ASSERT_TRUE(heats());
        run(20);
        TEST_ASSERT_TRUE(heats());
        tap(UI_BIT_BTN_STOP);
        TEST_ASSERT_TRUE(until(STATE_IDLE, 5) && says("READY"));
    }
}

/* It jams at the press itself (k = 0), some time into the cook (1), or flickers there (2). Then the cook is stopped. */
static void test_stuck_start_after_stop(void)
{
    for (int k = 0; k < 3; k++) {
        idle();
        DOWN(UI_BIT_BTN_START);
        run(0.1);
        TEST_ASSERT_TRUE(heats());
        if (k) UP(UI_BIT_BTN_START);
        run(20);
        if (k == 1) DOWN(UI_BIT_BTN_START);
        run(10);
        TEST_ASSERT_TRUE(heats()); /* a jammed START does not disturb the cook */
        DOWN(UI_BIT_BTN_STOP);
        run(0.2);
        TEST_ASSERT_FALSE(heats());
        UP(UI_BIT_BTN_STOP);
        for (int n = 0; k == 2 && n < 2000; n++) { if (n % 25 < 7) DOWN(UI_BIT_BTN_START); else UP(UI_BIT_BTN_START); t10(); TEST_ASSERT_FALSE(heats()); }
        TEST_ASSERT_TRUE(never_heats(600));
        TEST_ASSERT_EQUAL_INT(STATE_IDLE, state_machine_get_state());
        if (k < 2) TEST_ASSERT_TRUE(says("START IS HELD OR WET"));
        UP(UI_BIT_BTN_START);
        run(0.5);
        TEST_ASSERT_TRUE(says("READY"));
        tap(UI_BIT_BTN_START);
        TEST_ASSERT_TRUE(heats());
    }
}

/* The timer ends the cook with nobody there. */
static void test_stuck_start_after_the_timer(void)
{
    for (int k = 0; k < 2; k++) {
        idle();
        mock_sm_set_heatsink_temperature(k ? 55.0f : 35.0f); /* straight to READY, or after a time in COOLING */
        state_machine_set_timer(true, 60000u);
        sm_get_context()->timer_end = COOK_END_STOP;
        DOWN(UI_BIT_BTN_START);
        run(0.1);
        TEST_ASSERT_TRUE(until(STATE_HEATING, 1200));
        run(59);
        TEST_ASSERT_TRUE(heats());
        TEST_ASSERT_TRUE(until(STATE_COOLDOWN, 10) || until(STATE_IDLE, 1));
        TEST_ASSERT_TRUE(never_heats(120));
        mock_sm_set_heatsink_temperature(35.0f);
        TEST_ASSERT_TRUE(never_heats(3600));
        TEST_ASSERT_EQUAL_INT(STATE_IDLE, state_machine_get_state());
    }
}

/* A fault ends the cook; it goes away and BACK clears it. The jammed START neither arms nor heats. */
static void test_stuck_start_after_a_fault(void)
{
    idle();
    DOWN(UI_BIT_BTN_START);
    run(20);
    mock_sm_set_fan_running(false);
    run(1);
    TEST_ASSERT_EQUAL_INT(FAULT_FAN_FAILURE, state_machine_get_fault());
    mock_sm_set_fan_running(true);
    mock_sm_set_arm(POWER_ARM_NEEDS_RESET, true);
    tap(UI_BIT_BTN_BACK);
    TEST_ASSERT_TRUE(never_heats(60));
    TEST_ASSERT_EQUAL_INT(FAULT_NONE, state_machine_get_fault());
    TEST_ASSERT_TRUE(state_machine_get_state() == STATE_INIT && says("START IS HELD OR WET"));
    mock_sm_set_arm(POWER_ARM_READY, false);
    TEST_ASSERT_TRUE(never_heats(600));
}

/* A wet START closes for 20 to 210 ms at random gaps, all through a cook and after its STOP. even: gaps from 20 ms to twice the mean; else any
 * length, mostly short. Returns how many of n cooks are followed by heat within 60 s of STOP; *said: the panel names it. */
static int wet_cooks(int mean_ms, bool even, int n, bool *said)
{
    int again = 0;
    for (int seed = 1; seed <= n; seed++) {
        srand((unsigned)seed);
        idle();
        tap(UI_BIT_BTN_START);
        run(5);
        TEST_ASSERT_TRUE(heats());
        int left = 0;
        bool stopped = false;
        for (int t = 0; t < 90000; t += 10) {
            if ((left -= 10) <= 0) {
                if (R & UI_BIT_BTN_START) { DOWN(UI_BIT_BTN_START); left = 20 + 10 * (rand() % 20); }
                else { UP(UI_BIT_BTN_START); left = even ? 20 + rand() % (2 * mean_ms) : 20 + (int)(-mean_ms * log((rand() + 1.0) / (RAND_MAX + 2.0))); }
            }
            if (t == 30000) DOWN(UI_BIT_BTN_STOP);
            if (t == 30200) { UP(UI_BIT_BTN_STOP); stopped = true; }
            t10();
            if (stopped && heats()) { again++; break; }
        }
        *said = says("START IS WET: WIPE IT") || says("START IS HELD OR WET");
    }
    return again;
}
static void test_wet_start_after_stop(void)
{
    static const int MEAN[] = {100, 200, 400, 800, 1600, 3000, 5000, 10000};
    for (int even = 1; even >= 0; even--) for (int m = 0; m < 8; m++) {
        bool said = false;
        const int again = wet_cooks(MEAN[m], even, 20, &said);
        printf("START wet all along, %s, mean %.1f s: heat again within 60 s of STOP in %d of 20\n", even ? "even gaps" : "gaps of any length", MEAN[m] * 1e-3, again);
        if (MEAN[m] <= (even ? 10000 : 3000)) TEST_ASSERT_EQUAL_INT(0, again);
        else TEST_ASSERT_TRUE(MEAN[m] > 5000 || again <= 3); /* a gap of 30 s now and then: a person, as far as anything can tell */
        if (MEAN[m] <= 5000 && again == 0) TEST_ASSERT_TRUE(said);
    }
}
/* What people do goes on working, and where it does not, the panel says why and it comes back by itself. */
static void test_honest_presses_still_start(void)
{
    /* START, STOP, START again within seconds, twice */
    idle();
    for (int k = 0; k < 3; k++) {
        if (k) { tap(UI_BIT_BTN_STOP); TEST_ASSERT_TRUE(until(STATE_IDLE, 5)); run(1); }
        tap(UI_BIT_BTN_START);
        TEST_ASSERT_TRUE(heats());
        run(3);
    }
    /* a double press starts, and so does the next one after STOP */
    for (int k = 0; k < 2; k++) {
        idle();
        DOWN(UI_BIT_BTN_START); run(0.08); UP(UI_BIT_BTN_START); run(0.15 + 0.2 * k); DOWN(UI_BIT_BTN_START); run(0.08); UP(UI_BIT_BTN_START);
        run(2);
        TEST_ASSERT_TRUE(heats());
        tap(UI_BIT_BTN_STOP);
        TEST_ASSERT_TRUE(until(STATE_IDLE, 5));
        tap(UI_BIT_BTN_START);
        TEST_ASSERT_TRUE(heats());
    }
    /* once every 20 s, for as long as it takes; START without the knob, twice, and then with it */
    idle();
    for (int k = 0; k < 12; k++) { run(20); tap(UI_BIT_BTN_START); TEST_ASSERT_TRUE(k > 2 || heats()); tap(UI_BIT_BTN_STOP); (void)until(STATE_IDLE, 5); }
    idle();
    knob_ = false;
    run(0.5);
    tap(UI_BIT_BTN_START); tap(UI_BIT_BTN_START);
    knob_ = true;
    run(1);
    tap(UI_BIT_BTN_START);
    TEST_ASSERT_TRUE(heats());
    /* START twice in the cook, STOP, START: refused, named, and right again after 30 s of rest */
    idle();
    tap(UI_BIT_BTN_START);
    run(3);
    tap(UI_BIT_BTN_START); tap(UI_BIT_BTN_START);
    tap(UI_BIT_BTN_STOP);
    TEST_ASSERT_TRUE(until(STATE_IDLE, 5));
    tap(UI_BIT_BTN_START);
    TEST_ASSERT_FALSE(heats());
    TEST_ASSERT_TRUE(says("START IS WET: WIPE IT"));
    run(25);
    TEST_ASSERT_TRUE(says("START IS WET: WIPE IT"));
    run(5);
    TEST_ASSERT_TRUE(says("READY"));
    tap(UI_BIT_BTN_START);
    TEST_ASSERT_TRUE(heats());
}

/* Held at power-up, by a power dip in the middle of a cook too. */
static void test_stuck_start_at_power_up(void)
{
    on();
    DOWN(UI_BIT_BTN_START);
    TEST_ASSERT_TRUE(never_heats(60));
    TEST_ASSERT_TRUE(state_machine_get_state() == STATE_INIT && says("START IS HELD OR WET"));
    UP(UI_BIT_BTN_START);
    run(0.5);
    TEST_ASSERT_TRUE(says("PRESS START"));
    tap(UI_BIT_BTN_START);
    mock_sm_set_arm(POWER_ARM_READY, false);
    run(1);
    TEST_ASSERT_TRUE(heats()); /* one press arms and heats, as before */
}

/* The arming press itself stays down: one cook, no second. STOP right after it still cancels. */
static void test_the_arming_press_jams(void)
{
    on();
    run(1);
    DOWN(UI_BIT_BTN_START);
    run(0.1);
    mock_sm_set_arm(POWER_ARM_READY, false);
    run(20);
    TEST_ASSERT_TRUE(heats());
    tap(UI_BIT_BTN_STOP);
    TEST_ASSERT_TRUE(never_heats(600));
}

/* A START refused for want of the probe, and held: plugging the probe in does not start it. */
static void test_a_refused_start_is_used_up(void)
{
    idle();
    sm_get_context()->use_probe = true;
    mock_sm_set_food_probe(false, NAN);
    DOWN(UI_BIT_BTN_START);
    run(2);
    TEST_ASSERT_TRUE(says("PLUG IN THE PROBE")); /* not covered while it is being read */
    mock_sm_set_food_probe(true, 22.0f);
    TEST_ASSERT_TRUE(never_heats(120));
    UP(UI_BIT_BTN_START);
    run(0.5);
    tap(UI_BIT_BTN_START);
    TEST_ASSERT_TRUE(heats());
}

/* STOP, BACK or the knob's push stuck: no heat, and the panel says which. A STOP that jams in a cook ends it. */
static void test_other_controls_stuck(void)
{
    static const char *const W[3] = {"STOP IS HELD OR WET", "BACK IS HELD OR WET", "KNOB IS PRESSED DOWN"};
    for (int k = 0; k < 3; k++) {
        idle();
        if (k == 2) pushed_ = true; else DOWN(k ? UI_BIT_BTN_BACK : UI_BIT_BTN_STOP);
        run(30);
        if (k != 1) TEST_ASSERT_TRUE(says(W[k]));
        for (int n = 0; n < 5; n++) { tap(UI_BIT_BTN_START); TEST_ASSERT_TRUE(never_heats(8)); }
        pushed_ = false; UP(UI_BIT_BTN_BACK | UI_BIT_BTN_STOP);
        run(31); /* five STARTs for nothing: they look wet, and need a rest */
        tap(UI_BIT_BTN_START);
        TEST_ASSERT_TRUE(heats());
        if (k == 0) { DOWN(UI_BIT_BTN_STOP); run(0.2); TEST_ASSERT_TRUE(never_heats(600) && says(W[0])); }
        if (k == 1) {
            DOWN(UI_BIT_BTN_BACK);
            run(20);
            tap(UI_BIT_BTN_STOP);
            TEST_ASSERT_TRUE(until(STATE_IDLE, 5) && never_heats(60) && says(W[1]));
        }
    }
}

/* The knob lifted in a cook and put back, with START jammed. */
static void test_knob_back_with_start_stuck(void)
{
    idle();
    DOWN(UI_BIT_BTN_START);
    run(20);
    knob_ = false;
    run(0.2);
    TEST_ASSERT_FALSE(heats());
    run(5);
    TEST_ASSERT_TRUE(says("PUT THE KNOB ON"));
    knob_ = true;
    TEST_ASSERT_TRUE(never_heats(600));
}

int main(void)
{
    mock_sm_buttons = on_button; mock_sm_enable = on_enable; mock_sm_words = on_words;
    UnityBegin("test_start_gate.c");
    RUN_TEST(test_two_presses_two_cooks);
    RUN_TEST(test_stuck_start_after_stop);
    RUN_TEST(test_stuck_start_after_the_timer);
    RUN_TEST(test_stuck_start_after_a_fault);
    RUN_TEST(test_wet_start_after_stop);
    RUN_TEST(test_honest_presses_still_start);
    RUN_TEST(test_stuck_start_at_power_up);
    RUN_TEST(test_the_arming_press_jams);
    RUN_TEST(test_a_refused_start_is_used_up);
    RUN_TEST(test_other_controls_stuck);
    RUN_TEST(test_knob_back_with_start_stuck);
    return UnityEnd();
}
