/* Programs: a chain of memories (cook_menu.h), on the real state machine and the modelled pan of test_bench_cooker.c.
 * The rule under test: nothing gets hotter by itself. */
#define main bench_main
#include "test_bench_cooker.c"
#undef main
#include "../components/control/cook_notes.h"
extern uint32_t mock_sm_get_buzzer_beeps(void);
extern unsigned mock_sm_flash_writes;
extern unsigned mock_sm_armed_writes(void);
extern void mock_sm_set_armed(bool a);
extern uint32_t mock_sm_last_beep_ms;
extern void mock_sm_set_fault_cause(const char *w);
extern void mock_sm_set_stage_tripped(bool t);
extern const cook_memory_t *cook_memory_store(void);
#define SAYS(w) TEST_ASSERT_EQUAL_STRING(w, words())
#define STATE(s) TEST_ASSERT_EQUAL_INT(s, state_machine_get_state())
#define TARGET(c) TEST_ASSERT_EQUAL_FLOAT(c, sm_get_context()->target_temperature)
static cook_settings_t S(float c, uint32_t min, cook_end_t end) { return (cook_settings_t){.target_c = c, .timer_min = min, .end = end, .speed = 10}; }
static void keep(unsigned slot, cook_settings_t s) { (void)cook_memory_store()->save(slot, cook_memory_pack(&s)); }
static void keep_word(unsigned slot, uint32_t w) { (void)cook_memory_store()->save(slot, w); }
static void dial(cook_settings_t s) /* in READY, entered anew: the slots are read there */
{
    state_machine_force_state(STATE_IDLE);
    sm_context_t *c = sm_get_context();
    c->target_temperature = s.target_c;
    c->timer_end = s.end;
    c->intensity_level = s.speed;
    c->use_probe = s.by_probe;
    state_machine_set_timer(s.timer_min > 0u, s.timer_min * 60000u);
}
/* The target as it is now; every tick checks that it only rises in the tick of a START. */
static float s_top;
static void watch(int n)
{
    while (n-- > 0) {
        cook(1);
        TEST_ASSERT_TRUE(sm_get_context()->target_temperature <= s_top);
        s_top = sm_get_context()->target_temperature;
    }
}
static void watch_until_timer_is(uint32_t below_ms, int most)
{
    while (most-- > 0 && !(sm_get_context()->cooking_timer_enabled && sm_get_context()->cooking_time_ms < below_ms)) watch(1);
    TEST_ASSERT_TRUE(most > 0);
}
static void begin(cook_settings_t first)
{
    dial(first);
    s_top = first.target_c;
    start_and_reach();
}
static void clear_slots(void) { for (unsigned k = 1; k <= COOK_MEMORY_SLOTS; k++) keep_word(k, 0u); }
static void cool_pot(float c) { s_pan.t_pan = s_pan.t_water = s_pan.t_read = s_pan.t_under = c; } /* stood in cold water */

/* ---- the plain parts */
static void test_words_and_storage(void)
{
    char t[40];
    uint32_t slot[COOK_MEMORY_SLOTS] = {0};
    cook_settings_t s, r;
    int n = 0;
    for (int end = 0; end < COOK_END_COUNT; end++)
        for (unsigned sp = COOK_SPEED_MIN; sp <= COOK_SPEED_MAX; sp++)
            for (int k = 0; k < 8; k++, n++) {
                s = (cook_settings_t){.target_c = k & 1 ? 30.0f : 250.0f, .timer_min = k & 2 ? COOK_TIMER_MAX_MIN : 0u, .end = (cook_end_t)end,
                                      .speed = (uint8_t)sp, .by_probe = (k & 4) != 0};
                TEST_ASSERT_TRUE(cook_memory_unpack(cook_memory_pack(&s), &r));
                TEST_ASSERT_TRUE(r.target_c == s.target_c && r.timer_min == s.timer_min && r.end == s.end && r.speed == s.speed && r.by_probe == s.by_probe);
                TEST_ASSERT_TRUE((cook_memory_pack(&s) >> 29 == 5u) == (end < COOK_END_M1)); /* the four old endings: the old word */
                uint32_t left;
                TEST_ASSERT_TRUE(cook_cut_unpack(cook_cut_pack(&s, 61000u), &r, &left) && r.end == s.end && left == 61000u);
            }
    TEST_ASSERT_EQUAL_INT(9 * 8 * 8, n);
    for (uint32_t e = 0; e < 16u; e++) /* a word gone bad: an ending that is none, or an old one in the new layout */
        TEST_ASSERT_EQUAL_INT(e >= COOK_END_M1 && e < COOK_END_COUNT, cook_memory_unpack(3u << 30 | e << 25 | 7u << 22 | 60u, &r));
    /* every text fits the panel's 21 characters, at its longest */
    cook_menu_t m;
    cook_menu_init(&m);
    cook_menu_steps(&m, slot);
    m.prefs = COOK_PREF_F;
    s = (cook_settings_t){.target_c = 250.0f, .timer_min = COOK_TIMER_MAX_MIN, .end = COOK_END_M5, .speed = 10, .by_probe = true};
    m.field = COOK_FIELD_END;
    cook_menu_text(&m, &s, t, sizeof t);
    TEST_ASSERT_EQUAL_STRING("THEN M5: EMPTY", t);
    slot[4] = cook_memory_pack(&s);
    cook_menu_text(&m, &s, t, sizeof t);
    TEST_ASSERT_EQUAL_STRING("THEN M5: 482F 72:00 P", t);
    TEST_ASSERT_TRUE(strlen(t) <= 21u);
    m.field = COOK_FIELD_MEMORY;
    m.slot = 5;
    m.full = true;
    m.found = s;
    cook_menu_text(&m, &s, t, sizeof t);
    TEST_ASSERT_EQUAL_STRING("M5 482F 72:00 P>M5", t);
    cook_then_text(72u * 3600000u, 250.0f, true, t, sizeof t);
    TEST_ASSERT_EQUAL_STRING("72:00:00 THEN 482 F", t);
    cook_ask_text(250.0f, true, t, sizeof t);
    TEST_ASSERT_EQUAL_STRING("PRESS START FOR 482 F", t);
    TEST_ASSERT_TRUE(strlen(t) <= 21u);
    cook_going_text(false, 43.0f, false, t, sizeof t);
    TEST_ASSERT_EQUAL_STRING("COOLING TO 43 C", t);
}
static void test_which_steps_ask(void)
{
    cook_settings_t a = S(60, 1, COOK_END_M1), b = S(60, 1, COOK_END_STOP);
    TEST_ASSERT_FALSE(cook_step_asks(&a, &b));
    b.target_c = 61;
    TEST_ASSERT_TRUE(cook_step_asks(&a, &b));
    b.target_c = 40;
    TEST_ASSERT_FALSE(cook_step_asks(&a, &b));
    b.by_probe = true; /* the pan may then be 50 K over the food's target */
    TEST_ASSERT_TRUE(cook_step_asks(&a, &b));
    a.by_probe = true;
    b.by_probe = false;
    TEST_ASSERT_TRUE(cook_step_asks(&a, &b));
    b.by_probe = true;
    b.target_c = NAN;
    TEST_ASSERT_TRUE(cook_step_asks(&a, &b));
}
static void test_where_a_chain_goes(void)
{
    uint32_t slot[COOK_MEMORY_SLOTS] = {0};
    unsigned gap = 0;
    cook_settings_t s = S(90, 10, COOK_END_M2), m;
#define PUT(k, set) do { m = set; slot[(k) - 1] = cook_memory_pack(&m); } while (0)
    TEST_ASSERT_EQUAL_INT(COOK_CHAIN_GAP, cook_chain(slot, &s, &gap));
    TEST_ASSERT_EQUAL_UINT32(2, gap);
    PUT(2, S(50, 10, COOK_END_M3));
    TEST_ASSERT_EQUAL_INT(COOK_CHAIN_GAP, cook_chain(slot, &s, &gap));
    TEST_ASSERT_EQUAL_UINT32(3, gap);
    PUT(3, S(40, 10, COOK_END_STOP));
    TEST_ASSERT_EQUAL_INT(COOK_CHAIN_ENDS, cook_chain(slot, &s, &gap));
    PUT(3, S(40, 10, COOK_END_REPEAT));
    TEST_ASSERT_EQUAL_INT(COOK_CHAIN_ROUND, cook_chain(slot, &s, &gap));
    PUT(3, S(40, 10, COOK_END_M2));
    TEST_ASSERT_EQUAL_INT(COOK_CHAIN_ROUND, cook_chain(slot, &s, &gap));
    PUT(3, S(40, 72 * 60 - 20, COOK_END_KEEP_WARM));
    TEST_ASSERT_EQUAL_INT(COOK_CHAIN_ENDS, cook_chain(slot, &s, &gap));
    PUT(3, S(40, 72 * 60 - 19, COOK_END_KEEP_WARM));
    TEST_ASSERT_EQUAL_INT(COOK_CHAIN_LONG, cook_chain(slot, &s, &gap));
    /* all five and the dialled one: six steps */
    for (unsigned k = 1; k <= 5; k++) PUT(k, S(40, 1, k < 5 ? (cook_end_t)(COOK_END_M1 + k) : COOK_END_STOP));
    s.end = COOK_END_M1;
    TEST_ASSERT_EQUAL_INT(COOK_CHAIN_ENDS, cook_chain(slot, &s, &gap));
}

/* ---- entered at the panel, as a cook would: the second step first, into M2; then the first; START */
static void hold_back(int n) { mock_sm_press_button(BUTTON_BACK); ticks(n); mock_sm_release_button(BUTTON_BACK); ticks(20); }
static void test_entered_at_the_panel(void)
{
    ready();
    clear_slots();
    knob(-57);
    SAYS("SET 43 C");
    back(1);
    knob(3);
    SAYS("TIMER 3 MIN");
    back(4);
    SAYS("MEMORY: TURN KNOB");
    knob(2);
    SAYS("M2 EMPTY: HOLD BACK");
    hold_back(200);
    SAYS("M2 SAVED");
    ticks(600);
    knob(42);
    SAYS("SET 85 C");
    back(1);
    knob(-1);
    back(1);
    knob(4);
    SAYS("THEN M1: EMPTY");
    knob(1);
    SAYS("THEN M2: 43C 0:03");
    ticks(600);
    s_top = 85.0f;
    start_and_reach();
    TARGET(85.0f);
    watch(200);
    TEST_ASSERT_TRUE(strstr(words(), " THEN 43 C") != NULL);
    watch_until_timer_is(1000u, 100000);
    watch(150);
    TARGET(43.0f);
    SAYS("COOLING TO 43 C");
    TEST_ASSERT_EQUAL_UINT32(180000u, sm_get_context()->cooking_time_ms); /* stands still */
    TEST_ASSERT_EQUAL_UINT32(BEEP_STAGE_CHANGE_MS, mock_sm_last_beep_ms);
    watch(60000);
    TEST_ASSERT_EQUAL_UINT32(180000u, sm_get_context()->cooking_time_ms);
    TEST_ASSERT_EQUAL_UINT32(0u, mock_sm_get_power_level());
    cool_pot(44.0f);
    watch(100);
    TEST_ASSERT_EQUAL_UINT32(BEEP_ARRIVED_MS, mock_sm_last_beep_ms); /* put the yoghurt in */
    TEST_ASSERT_TRUE(strstr(words(), " LEFT") != NULL);
    watch(17600);
    STATE(STATE_HEATING);
    watch(700);
    TEST_ASSERT_TRUE(state_machine_get_state() != STATE_HEATING);
    TEST_ASSERT_EQUAL_INT(FAULT_NONE, state_machine_get_fault());
    TEST_ASSERT_EQUAL_UINT32(0u, mock_sm_get_power_level());
    ticks(1000);
    TARGET(43.0f); /* the first step's heat does not come back: load the memory for it */
}

/* A step up waits for START: the present target stays, for hours; then the cook is over by itself. */
static void test_a_step_up_asks(void)
{
    for (int k = 0; k < 3; k++) {
        ready();
        clear_slots();
        keep(1, S(90, 2, COOK_END_STOP));
        begin(S(60, 1, COOK_END_M1));
        watch_until_timer_is(500u, 200000);
        const uint32_t b = mock_sm_get_buzzer_beeps();
        watch(200);
        SAYS("PRESS START FOR 90 C");
        TARGET(60.0f);
        watch(1000);
        TEST_ASSERT_TRUE(mock_sm_get_buzzer_beeps() - b >= 3u); /* it calls */
        if (k == 0) { /* nobody comes */
            watch(4 * 360000 - 3000);
            STATE(STATE_HEATING);
            TARGET(60.0f);
            watch(6000);
            TEST_ASSERT_TRUE(state_machine_get_state() != STATE_HEATING);
            TARGET(60.0f);
            continue;
        }
        if (k == 1) { /* STOP and START down together: STOP wins */
            mock_sm_press_button(BUTTON_STOP);
            press(BUTTON_START);
            mock_sm_release_button(BUTTON_STOP);
            watch(300);
            STATE(STATE_IDLE);
            TARGET(60.0f);
            continue;
        }
        s_top = 90.0f;
        press(BUTTON_START);
        cook(20);
        TARGET(90.0f);
        SAYS("HEATING TO 90 C");
        for (int i = 0; i < 300000 && sm_get_context()->cooking_time_ms == 120000u; i++) watch(1);
        TEST_ASSERT_TRUE(s_pan.t_read >= 79.0f); /* the timer starts there, or after 45 min */
        watch(200);
        TEST_ASSERT_TRUE(strstr(words(), " LEFT") != NULL);
        watch(12500);
        TEST_ASSERT_TRUE(state_machine_get_state() != STATE_HEATING);
        TEST_ASSERT_EQUAL_INT(FAULT_NONE, state_machine_get_fault());
    }
}

/* Every START before the screen asked counts for nothing: in PREHEAT, while the timer runs, on the way, in the first second of the asking. */
static void test_a_start_too_early_is_none(void)
{
    ready();
    clear_slots();
    keep(1, S(95, 0, COOK_END_STOP));
    dial(S(60, 1, COOK_END_M1));
    s_top = 60.0f;
    press(BUTTON_START);
    watch(500);
    press(BUTTON_START);
    for (int i = 0; i < 200000 && state_machine_get_state() != STATE_HEATING; i++) watch(1);
    for (int i = 0; i < 80; i++) { press(BUTTON_START); watch(50); }
    watch_until_timer_is(300u, 200000);
    mock_sm_press_button(BUTTON_START); /* down as the timer runs out */
    watch(100);
    TEST_ASSERT_FALSE(sm_get_context()->cooking_timer_enabled);
    mock_sm_release_button(BUTTON_START);
    watch(300);
    TARGET(60.0f);
    SAYS("PRESS START FOR 95 C");
}

/* A setting over the question: START then answers nothing, nor in the first second and a half after it. */
static void test_a_question_that_is_covered(void)
{
    ready();
    clear_slots();
    keep(1, S(95, 0, COOK_END_STOP));
    begin(S(60, 1, COOK_END_M1));
    watch(6400);
    SAYS("PRESS START FOR 95 C");
    back(3);
    SAYS("THEN M1: 95C");
    press(BUTTON_START);
    TARGET(60.0f);
    for (int i = 0; i < 2000 && strcmp(words(), "PRESS START FOR 95 C"); i++) watch(1);
    press(BUTTON_START);
    TARGET(60.0f);
    watch(200);
    s_top = 95.0f;
    press(BUTTON_START);
    cook(5);
    TARGET(95.0f);
}

/* A step without a time: "wait for me". Down too. */
static void test_a_step_without_a_time_waits(void)
{
    ready();
    clear_slots();
    keep(3, S(50, 0, COOK_END_M4));
    keep(4, S(45, 1, COOK_END_KEEP_WARM));
    begin(S(80, 0, COOK_END_M3));
    watch(100);
    SAYS("PRESS START FOR 50 C");
    watch(60000);
    TARGET(80.0f);
    press(BUTTON_START);
    watch(20);
    TARGET(50.0f);
    SAYS("COOLING TO 50 C");
    press(BUTTON_START); /* not asked yet */
    watch(20);
    TARGET(50.0f);
    cool_pot(50.0f);
    watch(100);
    SAYS("PRESS START FOR 45 C");
    watch(200);
    press(BUTTON_START);
    watch(20);
    TARGET(45.0f);
    cool_pot(45.0f);
    watch(6500);
    STATE(STATE_HEATING);
    SAYS("KEEP WARM");
    TEST_ASSERT_TRUE(sm_get_context()->warm_c <= 45.0f);
}

/* An empty slot, or more than 72 h in all: no start, and it says why. An empty one named during the cook ends it. */
static void test_what_cannot_start(void)
{
    ready();
    clear_slots();
    keep(1, S(80, 10, COOK_END_M2));
    ready();
    dial(S(90, 1, COOK_END_M1));
    press(BUTTON_START);
    ticks(200);
    SAYS("M2 IS EMPTY");
    STATE(STATE_IDLE);
    keep(2, S(70, COOK_TIMER_MAX_MIN, COOK_END_STOP));
    state_machine_force_state(STATE_IDLE);
    press(BUTTON_START);
    ticks(200);
    SAYS("OVER 72 H IN ALL");
    STATE(STATE_IDLE);
    TEST_ASSERT_EQUAL_UINT32(0u, mock_sm_get_power_level());
    ready();
    begin(S(80, 1, COOK_END_STOP));
    sm_get_context()->timer_end = COOK_END_M5;
    watch(6300);
    TEST_ASSERT_TRUE(state_machine_get_state() != STATE_HEATING);
}

/* The memories may have changed since they were read: a START in the first moment of READY looks at all of them. */
static void test_a_start_at_once(void)
{
    ready();
    clear_slots();
    for (unsigned k = 1; k <= 5; k++) keep(k, S(80, 1, k < 5 ? (cook_end_t)(COOK_END_M1 + k) : COOK_END_STOP));
    dial(S(80, 1, COOK_END_M1));
    ticks(50);
    keep_word(5, 0u);
    state_machine_force_state(STATE_IDLE);
    press(BUTTON_START);
    ticks(20);
    SAYS("M5 IS EMPTY");
    STATE(STATE_IDLE);
}

/* A step up that the stage cannot reach (too much in the pot): its timer starts after 45 min, or it would wait for ever. */
static void test_a_heat_that_never_comes(void)
{
    ready();
    clear_slots();
    keep(1, S(95, 5, COOK_END_STOP));
    begin(S(60, 1, COOK_END_M1));
    watch(6500);
    SAYS("PRESS START FOR 95 C");
    s_pan.water_kg = 4.0f;
    s_pan.stage_w = 200.0f;
    s_top = 95.0f;
    press(BUTTON_START);
    watch(44 * 6000);
    SAYS("HEATING TO 95 C");
    TEST_ASSERT_EQUAL_UINT32(300000u, sm_get_context()->cooking_time_ms);
    TEST_ASSERT_TRUE(s_pan.t_read < 80.0f);
    watch(2 * 6000);
    TEST_ASSERT_TRUE(strstr(words(), " LEFT") != NULL);
    watch(5 * 6000);
    TEST_ASSERT_TRUE(state_machine_get_state() != STATE_HEATING);
    TEST_ASSERT_EQUAL_INT(FAULT_NONE, state_machine_get_fault());
}

/* STOP on the way to a step: the next cook knows nothing of it. */
static void test_a_new_cook_starts_clean(void)
{
    ready();
    clear_slots();
    keep(1, S(45, 5, COOK_END_STOP));
    begin(S(90, 1, COOK_END_M1));
    watch(6200);
    SAYS("COOLING TO 45 C");
    press(BUTTON_STOP);
    cook(100);
    cool_pot(25.0f);
    for (int i = 0; i < 400000 && state_machine_get_state() != STATE_IDLE; i++) tick();
    STATE(STATE_IDLE);
    begin(S(60, 3, COOK_END_STOP));
    watch(1000);
    TEST_ASSERT_TRUE(sm_get_context()->cooking_time_ms < 175000u);
    TEST_ASSERT_TRUE(strstr(words(), " LEFT") != NULL);
    TEST_ASSERT_EQUAL_UINT32(0u, sm_get_context()->probe.timer_ms); /* a pan cook has none */
    /* and by the probe: its own limit is 4 h and this cook's timer, not the last program's too */
    press(BUTTON_STOP);
    for (int i = 0; i < 400000 && state_machine_get_state() != STATE_IDLE; i++) tick();
    cool_pot(25.0f);
    s_probe_c = 25.0f;
    cook(1);
    cook_settings_t p = S(50, 3, COOK_END_STOP);
    p.by_probe = true;
    begin(p);
    TEST_ASSERT_EQUAL_UINT32(180000u, sm_get_context()->probe.timer_ms);
}

/* The probe's limit, 4 h and the timer, counts the steps before: 4 h 50 at the food's 50 C, then 5 min more. */
static void test_a_long_program_by_the_probe(void)
{
    ready();
    clear_slots();
    cook_settings_t a = S(50, 290, COOK_END_M1), b = S(50, 5, COOK_END_STOP);
    a.by_probe = b.by_probe = true;
    keep(1, b);
    ready();
    cook(1);
    begin(a);
    for (int i = 0; i < 400000 && !sm_get_context()->probe.reached; i++) watch(1);
    watch(290 * 6000 - 1000);
    STATE(STATE_HEATING);
    TEST_ASSERT_TRUE(sm_get_context()->timer_end == COOK_END_M1);
    watch(4000);
    STATE(STATE_HEATING);
    TEST_ASSERT_TRUE(sm_get_context()->timer_end == COOK_END_STOP);
    TEST_ASSERT_EQUAL_UINT32(295u * 60000u, sm_get_context()->probe.timer_ms);
    watch(30000);
    TEST_ASSERT_TRUE(state_machine_get_state() != STATE_HEATING);
    TEST_ASSERT_EQUAL_INT(FAULT_NONE, state_machine_get_fault());
}

/* A program that goes round is a REPEAT: 4 h without a touch and it is over. One that ends is left alone. */
static void test_a_program_that_goes_round_ends(void)
{
    for (int k = 0; k < 2; k++) {
        ready();
        clear_slots();
        s_pan.water_kg = 2.0f;
        keep(1, S(80, 50, k ? COOK_END_M2 : COOK_END_M1));
        for (unsigned n = 2; n <= 5; n++) keep(n, S(80, 50, n < 5 ? (cook_end_t)(COOK_END_M1 + n) : COOK_END_STOP));
        begin(S(80, 50, COOK_END_M1));
        watch(4 * 360000 - 150000); /* the 4 h run from the START */
        STATE(STATE_HEATING);
        watch(156000);
        if (k == 0) TEST_ASSERT_TRUE(state_machine_get_state() != STATE_HEATING);
        else {
            STATE(STATE_HEATING);
            watch(380000); /* 5 h in all, and the cook is over */
            TEST_ASSERT_TRUE(state_machine_get_state() != STATE_HEATING);
        }
        TEST_ASSERT_EQUAL_INT(FAULT_NONE, state_machine_get_fault());
    }
}

/* A fault in a program: nothing of it comes back. Taking the pan off ends the cook, and it does not go on by itself. */
static void test_nothing_goes_on_after_a_fault(void)
{
    for (int k = 0; k < 2; k++) {
        ready();
        clear_slots();
        keep(1, S(90, 1, COOK_END_M2));
        keep(2, S(95, 1, COOK_END_STOP));
        begin(S(60, 1, COOK_END_M1));
        watch(6200);
        SAYS("PRESS START FOR 90 C");
        if (k == 1) {
            mock_sm_set_pan_refused(true);
            watch(400);
            mock_sm_set_pan_refused(false);
            watch(30000);
            STATE(STATE_IDLE);
            TEST_ASSERT_EQUAL_UINT32(0u, mock_sm_get_power_level());
            continue;
        }
        mock_sm_set_fault_cause("MAINS DIPPED");
        mock_sm_set_stage_tripped(true);
        watch(10);
        STATE(STATE_FAULT);
        mock_sm_set_stage_tripped(false);
        mock_sm_set_arm(POWER_ARM_NEEDS_RESET, true);
        state_machine_init();
        ticks(50);
        press(BUTTON_START);
        mock_sm_set_arm(POWER_ARM_READY, false);
        for (int i = 0; i < 6000; i++) { tick(); TEST_ASSERT_EQUAL_UINT32(0u, mock_sm_get_power_level()); }
        TARGET(100.0f);
        TEST_ASSERT_EQUAL_INT(COOK_END_STOP, sm_get_context()->timer_end);
        press(BUTTON_START); /* the first target, no program */
        for (int i = 0; i < 20000; i++) { cook(1); TARGET(100.0f); }
    }
}

/* From the pan's temperature to the food's: asks, wants the probe, and the probe's timer counts at the food's target. */
static void test_a_step_by_the_probe(void)
{
    ready();
    clear_slots();
    cook_settings_t p = S(40, 1, COOK_END_STOP);
    p.by_probe = true;
    keep(1, p);
    begin(S(60, 1, COOK_END_M1));
    watch(6300);
    SAYS("PRESS START FOR 40 C"); /* lower, but the pan may get hotter */
    mock_sm_set_food_probe(false, NAN);
    ticks(200);
    press(BUTTON_START);
    SAYS("PLUG IN THE PROBE");
    TARGET(60.0f);
    TEST_ASSERT_FALSE(sm_get_context()->use_probe);
    watch(800);
    press(BUTTON_START);
    watch(50);
    TARGET(40.0f);
    TEST_ASSERT_TRUE(sm_get_context()->use_probe);
    SAYS("COOLING TO 40 C");
    cool_pot(39.0f);
    watch(10000);
    TEST_ASSERT_TRUE(state_machine_get_state() != STATE_HEATING);
}

/* A stored target over this build's limit is cut to it. And flash is left alone while the stage is armed. */
static void test_limits_and_flash(void)
{
    ready();
    clear_slots();
    keep(1, S(300, 1, COOK_END_M2));
    keep(2, S(20, 1, COOK_END_STOP));
    ready();
    mock_sm_set_armed(true);
    begin(S(70, 1, COOK_END_M1));
    const unsigned w = mock_sm_flash_writes;
    watch(6300);
    s_top = COOK_MAX_TARGET_C;
    press(BUTTON_START);
    watch(20);
    TARGET(COOK_MAX_TARGET_C);
    for (int i = 0; i < 600000 && sm_get_context()->target_temperature > 50.0f; i++) watch(1);
    TARGET(MIN_TEMP);
    TEST_ASSERT_EQUAL_UINT32(w, mock_sm_flash_writes);
    TEST_ASSERT_EQUAL_UINT32(0u, mock_sm_armed_writes());
}

/* Any five slots, any dialled first step, nobody there after the START: the target never rises, and the heat is over within the program's own
 * time, the ways up and down, and 4 h. (From 46 C: a hold at 36 to 43 C ends in a false ADC STUCK after 2 to 7 h, without a program too:
 * the empty-pan guard, OPEN.md R13.) */
static void test_nobody_there(void)
{
    uint32_t r = 12345u;
    int ran = 0, asked = 0;
    for (int n = 0; n < 60; n++) {
        ready();
        cook_settings_t s[6];
        for (int i = 0; i < 6; i++) {
            r = r * 1664525u + 1013904223u;
            s[i] = S(46.0f + (float)((r >> 8 & 63u) % 55u), (r >> 14 & 3u) * 7u, (cook_end_t)((r >> 16 & 15u) % (r >> 20 & 1u ? 9u : 5u)));
            if (i < 5) keep((unsigned)i + 1u, s[i]);
        }
        ready();
        dial(s[5]);
        s_top = s[5].target_c;
        press(BUTTON_START);
        ticks(100);
        if (state_machine_get_state() == STATE_IDLE) continue; /* an empty slot: there is none here; over 72 h: nor that */
        ran++;
        int t = 0;
        bool alone = false;
        for (; t < 12 * 360000 && state_machine_get_state() != STATE_COOLDOWN && state_machine_get_state() != STATE_IDLE && state_machine_get_state() != STATE_FAULT; t++) {
            tick();
            TEST_ASSERT_TRUE(sm_get_context()->target_temperature <= s_top);
            s_top = sm_get_context()->target_temperature;
            alone = alone || !strcmp(mock_sm_get_last_display_message(), "4 H WITHOUT TIMER");
        }
        asked += alone;
        TEST_ASSERT_TRUE(t < 12 * 360000);
        TEST_ASSERT_EQUAL_INT(FAULT_NONE, state_machine_get_fault());
    }
    printf("nobody there: %d programs, %d ended by the 4 h\n", ran, asked);
    TEST_ASSERT_TRUE(ran == 60 && asked > 10);
}

int main(void)
{
    UnityBegin("test_steps.c");
    RUN_TEST(test_words_and_storage);
    RUN_TEST(test_which_steps_ask);
    RUN_TEST(test_where_a_chain_goes);
    RUN_TEST(test_entered_at_the_panel);
    RUN_TEST(test_a_step_up_asks);
    RUN_TEST(test_a_start_too_early_is_none);
    RUN_TEST(test_a_question_that_is_covered);
    RUN_TEST(test_a_step_without_a_time_waits);
    RUN_TEST(test_what_cannot_start);
    RUN_TEST(test_a_start_at_once);
    RUN_TEST(test_a_heat_that_never_comes);
    RUN_TEST(test_a_new_cook_starts_clean);
    RUN_TEST(test_a_long_program_by_the_probe);
    RUN_TEST(test_a_program_that_goes_round_ends);
    RUN_TEST(test_nothing_goes_on_after_a_fault);
    RUN_TEST(test_a_step_by_the_probe);
    RUN_TEST(test_limits_and_flash);
    RUN_TEST(test_nobody_there);
    return UnityEnd();
}
