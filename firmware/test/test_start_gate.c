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
extern void (*mock_sm_hold_start)(void);
extern void power_set_level(uint8_t level);
extern unsigned mock_sm_get_arm_requests(void);
extern void mock_sm_set_arm_reason(const char *r);

static ui_panel_t P;
static platform_debounce_t D;
static uint32_t U;            /* the panel's own clock, ms */
static uint8_t R = 0xFFu;     /* the expander's byte */
static bool pushed_, knob_ = true;
static int turn_;             /* clicks of the knob, in the next pass */
static bool on_button(button_id_t b) { return ui_panel_pressed(&P, b, U); }
static void on_enable(button_id_t b, bool on) { ui_panel_enable(&P, b, on); }
static const char *on_words(void) { return ui_panel_words(&P, U); }
static void on_hold(void) { ui_panel_hold_start(&P); }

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

/* Three STARTs or more for nothing: a click does nothing until START has been quiet for 30 s. */
static void quiet_if_wet(void)
{
    if (!says("START IS WET: WIPE IT")) return;
    turn_ = 1;
    run(8);
    TEST_ASSERT_TRUE(says("START IS WET: WIPE IT"));
    tap(UI_BIT_BTN_START);
    TEST_ASSERT_FALSE(heats());
    run(26); /* says() may take 2 s itself */
    TEST_ASSERT_TRUE(says("START IS WET: WIPE IT"));
    run(4);
}
/* After a START that did nothing: it says what to do, nothing else helps, and then a press heats. */
static void click_and_start(void)
{
    quiet_if_wet();
    TEST_ASSERT_TRUE(says("TURN KNOB, THEN START"));
    tap(UI_BIT_BTN_START);
    TEST_ASSERT_FALSE(heats());
    quiet_if_wet();
    TEST_ASSERT_TRUE(says("TURN KNOB, THEN START"));
    turn_ = 1;
    run(0.5);
    TEST_ASSERT_TRUE(!heats() && !says("TURN KNOB, THEN START"));
    tap(UI_BIT_BTN_START);
    TEST_ASSERT_TRUE(heats());
}

static void on(void)
{
    R = 0xFFu; turn_ = 0; pushed_ = false; knob_ = true;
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
        if (k == 0) { TEST_ASSERT_TRUE(says("READY")); tap(UI_BIT_BTN_START); TEST_ASSERT_TRUE(heats()); } /* that press had started a cook */
        else click_and_start();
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

/* A wet START closes for 20 to 210 ms at random gaps, from 5 s into a cook on and after its STOP. even: gaps from 20 ms to twice the mean;
 * else any length, mostly short. back: BACK is as wet. turn: somebody turns the knob twice a minute in the cook, and right before STOP. lift:
 * the cook is ended by lifting the knob, which is put back 2 s later. Returns how many of n cooks are followed by heat within 60 s; *said: the
 * panel says what to do. */
typedef struct { int mean_ms, cook_s; bool even, back, turn, lift; } wet_t;
static void wet(uint8_t bit, const wet_t *w, int *left)
{
    if ((*left -= 10) > 0) return;
    if (R & bit) { DOWN(bit); *left = 20 + 10 * (rand() % 20); }
    else { UP(bit); *left = w->even ? 20 + rand() % (2 * w->mean_ms) : 20 + (int)(-w->mean_ms * log((rand() + 1.0) / (RAND_MAX + 2.0))); }
}
static int wet_cooks(wet_t w, int n, bool *said)
{
    int again = 0;
    for (int seed = 1; seed <= n; seed++) {
        srand((unsigned)(seed * 7 + w.mean_ms));
        idle();
        tap(UI_BIT_BTN_START);
        run(5);
        TEST_ASSERT_TRUE(heats());
        int left = 0, left_back = 0;
        const int stop = 1000 * w.cook_s;
        for (int t = 0; t < stop + 60000; t += 10) {
            wet(UI_BIT_BTN_START, &w, &left);
            if (w.back) wet(UI_BIT_BTN_BACK, &w, &left_back);
            if (w.turn && t < stop && t % 30000 == 29900) turn_ = 1;
            if (w.lift) knob_ = t < stop || t >= stop + 2000;
            else if (t == stop) DOWN(UI_BIT_BTN_STOP);
            if (t == stop + 200) UP(UI_BIT_BTN_STOP);
            t10();
            TEST_ASSERT_TRUE(t >= stop || heats());
            if (t > stop + 200 && heats()) { again++; break; }
        }
        *said = says("TURN KNOB, THEN START") || says("START IS WET: WIPE IT") || says("START IS HELD OR WET");
    }
    return again;
}
static void test_wet_start_after_stop(void)
{
    static const int MEAN[] = {100, 400, 1600, 5000, 10000, 20000, 40000};
    static const char *const K[] = {"START wet", "START wet, even gaps", "START and BACK wet", "START wet, the knob turned in the cook", "START wet, the knob lifted and put back"};
    for (int k = 0; k < 5; k++) for (int c = 0; c < (k ? 1 : 2); c++) for (int m = 0; m < 7; m++) {
        bool said = false;
        const int again = wet_cooks((wet_t){MEAN[m], c ? 300 : 30, k == 1, k == 2, k == 3, k == 4}, 40, &said);
        printf("%s, mean gap %.1f s, cook %d s: heat again within 60 s of its end in %d of 40\n", K[k], MEAN[m] * 1e-3, c ? 300 : 30, again);
        TEST_ASSERT_EQUAL_INT(0, again);
        TEST_ASSERT_TRUE(said || k == 2); /* a wet BACK opens the menu over it */
    }
}
/* The click that sets the next temperature, with START still wet: 15 s after STOP, and 15 s after a switch-on with a wet START that has closed at
 * once. Without the click the switch-on stays cold. The most of 40 that may heat within 60 s: never more than in the program before 2026-12-29's
 * second change (its own count of closures: 0 0 0 4 30 50 54 of 80 after STOP, 0 8 33 53 72 75 66 at the switch-on). */
static int wet_and_clicked(int mean_ms, bool switch_on, bool click, int n)
{
    const wet_t w = {mean_ms, 0, false, false, false, false};
    int again = 0;
    for (int seed = 1; seed <= n; seed++) {
        int left = 0, asked = -1;
        const int from = switch_on ? 0 : 30300, at = switch_on ? 15000 : 45000;
        srand((unsigned)(seed * 13 + mean_ms));
        for (int k = 0; k < 20; k++) (void)rand(); /* the first ones of neighbouring seeds are alike */
        if (switch_on) { on(); mock_sm_set_arm(POWER_ARM_WAITING, true); run(1); }
        else { idle(); tap(UI_BIT_BTN_START); run(5); }
        const unsigned asked0 = mock_sm_get_arm_requests();
        for (int t = 0; t < at + 60000; t += 10) {
            wet(UI_BIT_BTN_START, &w, &left);
            if (!switch_on && t == 30000) DOWN(UI_BIT_BTN_STOP);
            if (!switch_on && t == 30200) UP(UI_BIT_BTN_STOP);
            if (click && t >= at && t <= at + 400 && t % 200 == 0) turn_ = 1;
            if (switch_on && t == 6000) mock_sm_set_arm(POWER_ARM_NEEDS_RESET, true); /* relay K2 takes so long */
            if (switch_on && asked < 0 && mock_sm_get_arm_requests() != asked0) asked = t;
            if (asked >= 0 && t == asked + 1000) mock_sm_set_arm(POWER_ARM_READY, false);
            t10();
            if (t >= from && heats()) { again++; break; }
        }
    }
    return again;
}
static void test_wet_start_and_a_click(void)
{
    static const struct { int mean_ms, most[3]; } M[] = {{400, {0, 0, 0}}, {1600, {0, 0, 2}}, {3000, {0, 0, 6}}, {5000, {2, 0, 13}}, {10000, {8, 0, 28}}, {20000, {17, 0, 35}}, {40000, {23, 0, 33}}};
    static const char *const K[3] = {"STOP, click", "switch-on", "switch-on, click"};
    for (int m = 0; m < 7; m++) for (int k = 0; k < 3; k++) {
        const int again = wet_and_clicked(M[m].mean_ms, k > 0, k != 1, 40);
        printf("START wet, mean gap %.1f s, %s: heats in %d of 40\n", M[m].mean_ms * 1e-3, K[k], again);
        TEST_ASSERT_TRUE(again <= M[m].most[k]);
    }
}
/* A dry START after the switch-on: from 10 s on one press is all, as before. A press before that costs one click. */
static void test_the_first_start_after_the_switch_on(void)
{
    for (int k = 0; k < 4; k++) {
        on();
        run(k == 0 ? 10.2 : k == 1 ? 9.0 : 7.0);
        if (k == 3) { tap(UI_BIT_BTN_BACK); mock_sm_set_arm(POWER_ARM_READY, false); run(1); TEST_ASSERT_EQUAL_INT(STATE_IDLE, state_machine_get_state()); }
        TEST_ASSERT_TRUE(says(k ? "WAIT, THEN START" : "PRESS START"));
        tap(UI_BIT_BTN_START);
        if (k) {
            TEST_ASSERT_TRUE(!heats() && says("TURN KNOB, THEN START"));
            if (k == 2) { run(60); TEST_ASSERT_TRUE(says("TURN KNOB, THEN START")); }
            turn_ = 1;
            run(0.1);
            tap(UI_BIT_BTN_START);
        }
        mock_sm_set_arm(POWER_ARM_READY, false);
        run(1);
        TEST_ASSERT_TRUE(heats());
    }
}
/* While it waits, what is missing for arming is said, and said again when the waiting is over. */
static void test_the_wait_hides_no_reason(void)
{
    on();
    mock_sm_set_arm(POWER_ARM_WAITING, true);
    mock_sm_set_arm_reason("NO MAINS AT THE BOARD");
    run(7);
    TEST_ASSERT_TRUE(says("NO MAINS AT THE BOARD"));
    run(5);
    TEST_ASSERT_TRUE(says("NO MAINS AT THE BOARD"));
    run(300); /* the glass is cold: nothing takes turns with it any more, so nothing brings it back by itself */
    TEST_ASSERT_TRUE(says("NO MAINS AT THE BOARD"));
    DOWN(UI_BIT_BTN_BACK);
    run(6);
    TEST_ASSERT_TRUE(says("BACK IS HELD OR WET"));
    UP(UI_BIT_BTN_BACK);
    run(1);
    TEST_ASSERT_TRUE(says("NO MAINS AT THE BOARD"));
    mock_sm_set_arm_reason(NULL);
}
/* START, or START and BACK, wet for an hour after the cook: still nothing. Then one click of the knob, and a press heats. */
static void test_wet_for_an_hour(void)
{
    for (int k = 0; k < 2; k++) {
        const wet_t w = {20000, 0, false, k == 1, false, false};
        int left = 0, left_back = 0;
        srand(11u);
        idle();
        tap(UI_BIT_BTN_START);
        run(5);
        for (int t = 0; t < 3600000; t += 10) {
            wet(UI_BIT_BTN_START, &w, &left);
            if (k) wet(UI_BIT_BTN_BACK, &w, &left_back);
            if (t == 30000) DOWN(UI_BIT_BTN_STOP);
            if (t == 30200) UP(UI_BIT_BTN_STOP);
            t10();
            if (t > 30200) TEST_ASSERT_FALSE(heats());
        }
        R = 0xFFu;
        run(31); /* the menu that BACK opened closes, and START has been quiet */
        TEST_ASSERT_TRUE(says("TURN KNOB, THEN START"));
        click_and_start();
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
    /* a double press starts; the second one did nothing, so after STOP it takes the click */
    for (int k = 0; k < 2; k++) {
        idle();
        DOWN(UI_BIT_BTN_START); run(0.08); UP(UI_BIT_BTN_START); run(0.15 + 0.2 * k); DOWN(UI_BIT_BTN_START); run(0.08); UP(UI_BIT_BTN_START);
        run(2);
        TEST_ASSERT_TRUE(heats());
        tap(UI_BIT_BTN_STOP);
        TEST_ASSERT_TRUE(until(STATE_IDLE, 5));
        click_and_start();
    }
    /* once every 20 s, for as long as it takes; START without the knob, twice, and then with it: the click */
    idle();
    for (int k = 0; k < 12; k++) { run(20); tap(UI_BIT_BTN_START); TEST_ASSERT_TRUE(heats()); tap(UI_BIT_BTN_STOP); (void)until(STATE_IDLE, 5); }
    idle();
    knob_ = false;
    run(0.5);
    tap(UI_BIT_BTN_START); tap(UI_BIT_BTN_START);
    run(10);
    TEST_ASSERT_TRUE(says("PUT THE KNOB ON"));
    turn_ = 1; /* a click that cannot be: no knob */
    run(0.1);
    knob_ = true;
    run(1);
    click_and_start();
}

/* START where it does nothing: in a cook, without a pan, while COOLING, during a fault, beside a held STOP. The screen goes on saying what it said, and
 * asks for the click as soon as a START would be right. A click before that, or BACK, does not do. */
static void test_a_start_that_did_nothing(void)
{
    for (int k = 0; k < 5; k++) {
        idle();
        if (k != 4) { tap(UI_BIT_BTN_START); run(3); TEST_ASSERT_TRUE(heats()); }
        if (k == 1) { mock_sm_set_pan_status(0); TEST_ASSERT_TRUE(until(STATE_NO_PAN, 20)); }
        if (k == 2) { mock_sm_set_heatsink_temperature(55.0f); tap(UI_BIT_BTN_STOP); TEST_ASSERT_TRUE(until(STATE_COOLDOWN, 5)); }
        if (k == 3) { mock_sm_set_fan_running(false); TEST_ASSERT_TRUE(until(STATE_FAULT, 5)); }
        if (k == 4) DOWN(UI_BIT_BTN_STOP);
        run(1);
        tap(UI_BIT_BTN_START);
        TEST_ASSERT_FALSE(says("TURN KNOB, THEN START") && k != 4);
        if (k != 4) { turn_ = 1; run(0.5); } /* there it has been asked for already */
        if (k < 2) { tap(UI_BIT_BTN_STOP); mock_sm_set_pan_status(MOCK_PAN_PRESENT); }
        mock_sm_set_heatsink_temperature(35.0f);
        if (k == 3) {
            mock_sm_set_fan_running(true);
            mock_sm_set_arm(POWER_ARM_NEEDS_RESET, true);
            tap(UI_BIT_BTN_BACK);
            TEST_ASSERT_EQUAL_INT(STATE_INIT, state_machine_get_state());
            tap(UI_BIT_BTN_START); /* does not even arm */
            TEST_ASSERT_EQUAL_INT(STATE_INIT, state_machine_get_state());
            bool stopped = false, prompt = false;
            for (int n = 0; n < 1000; n++) {
                t10();
                stopped = stopped || !strncmp(mock_sm_get_last_display_message(), "STOPPED: WAS", 12);
                prompt = prompt || !strcmp(mock_sm_get_last_display_message(), "TURN KNOB, THEN START");
            }
            TEST_ASSERT_TRUE(stopped && prompt); /* in turn */
            tap(UI_BIT_BTN_BACK); /* arms: in READY it is the same */
            mock_sm_set_arm(POWER_ARM_READY, false);
            TEST_ASSERT_TRUE(until(STATE_IDLE, 10) && never_heats(1));
            stopped = prompt = false;
            for (int n = 0; n < 1000; n++) {
                t10();
                stopped = stopped || !strncmp(mock_sm_get_last_display_message(), "STOPPED: WAS", 12);
                prompt = prompt || !strcmp(mock_sm_get_last_display_message(), "TURN KNOB, THEN START");
            }
            TEST_ASSERT_TRUE(stopped && prompt);
            turn_ = 1;
            run(0.5);
            tap(UI_BIT_BTN_START);
            TEST_ASSERT_TRUE(heats());
            continue;
        }
        UP(UI_BIT_BTN_STOP);
        TEST_ASSERT_TRUE(until(STATE_IDLE, 5));
        tap(UI_BIT_BTN_BACK);
        run(8);
        click_and_start();
        /* and the next cook asks anew: that click was for the last time only */
        mock_sm_set_pan_status(MOCK_PAN_PRESENT);
        run(3);
        tap(UI_BIT_BTN_START);
        turn_ = 1;
        run(0.5);
        tap(UI_BIT_BTN_STOP);
        TEST_ASSERT_TRUE(until(STATE_IDLE, 5));
        run(8); /* the setting that the click showed goes away */
        click_and_start();
    }
}

/* The processor starts again in the middle of a cook, START wet: no heat for an hour, and the panel says that a cook was stopped. */
static void test_wet_start_over_a_restart(void)
{
    const wet_t w = {5000, 0, false, false, false, false};
    int left = 0;
    srand(5u);
    idle();
    tap(UI_BIT_BTN_START);
    TEST_ASSERT_TRUE(until(STATE_HEATING, 1200));
    platform_debounce_init(&D);
    ui_panel_init(&P, U, true);
    power_set_level(0); /* a reset drops the request */
    state_machine_init();
    mock_sm_set_arm(POWER_ARM_NEEDS_RESET, true);
    bool stopped = false;
    for (int t = 0; t < 3600000; t += 10) {
        wet(UI_BIT_BTN_START, &w, &left);
        t10();
        TEST_ASSERT_FALSE(heats());
        stopped = stopped || !strncmp(mock_sm_get_last_display_message(), "STOPPED: WAS", 12);
        if (t == 60000) mock_sm_set_arm(POWER_ARM_READY, false);
    }
    TEST_ASSERT_TRUE(stopped);
}

/* The same with START quiet for longer than the first 10 s: its first closure after that does not even arm. The cook that was cut off holds it. */
static void test_a_cut_off_cook_holds_start(void)
{
    idle();
    tap(UI_BIT_BTN_START);
    TEST_ASSERT_TRUE(until(STATE_HEATING, 1200));
    platform_debounce_init(&D);
    ui_panel_init(&P, U, true);
    power_set_level(0);
    state_machine_init();
    mock_sm_set_arm(POWER_ARM_NEEDS_RESET, true);
    run(15);
    const unsigned asked = mock_sm_get_arm_requests();
    tap(UI_BIT_BTN_START);
    run(1);
    TEST_ASSERT_TRUE(mock_sm_get_arm_requests() == asked && state_machine_get_state() == STATE_INIT);
    turn_ = 1;
    run(1);
    tap(UI_BIT_BTN_START);
    TEST_ASSERT_TRUE(mock_sm_get_arm_requests() == asked + 1u);
}

/* Held at power-up, by a power dip in the middle of a cook too. */
static void test_stuck_start_at_power_up(void)
{
    on();
    DOWN(UI_BIT_BTN_START);
    TEST_ASSERT_TRUE(never_heats(60));
    TEST_ASSERT_TRUE(state_machine_get_state() == STATE_INIT && says("START IS HELD OR WET"));
    UP(UI_BIT_BTN_START);
    run(9.5);
    TEST_ASSERT_TRUE(says("WAIT, THEN START")); /* it asked for nothing, so no click is asked for */
    run(1);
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
    run(11);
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
        run(8);
        click_and_start();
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
    mock_sm_buttons = on_button; mock_sm_enable = on_enable; mock_sm_words = on_words; mock_sm_hold_start = on_hold;
    UnityBegin("test_start_gate.c");
    RUN_TEST(test_two_presses_two_cooks);
    RUN_TEST(test_stuck_start_after_stop);
    RUN_TEST(test_stuck_start_after_the_timer);
    RUN_TEST(test_stuck_start_after_a_fault);
    RUN_TEST(test_wet_start_after_stop);
    RUN_TEST(test_wet_for_an_hour);
    RUN_TEST(test_wet_start_and_a_click);
    RUN_TEST(test_the_first_start_after_the_switch_on);
    RUN_TEST(test_the_wait_hides_no_reason);
    RUN_TEST(test_honest_presses_still_start);
    RUN_TEST(test_a_start_that_did_nothing);
    RUN_TEST(test_wet_start_over_a_restart);
    RUN_TEST(test_a_cut_off_cook_holds_start);
    RUN_TEST(test_stuck_start_at_power_up);
    RUN_TEST(test_the_arming_press_jams);
    RUN_TEST(test_a_refused_start_is_used_up);
    RUN_TEST(test_other_controls_stuck);
    RUN_TEST(test_knob_back_with_start_stuck);
    return UnityEnd();
}
