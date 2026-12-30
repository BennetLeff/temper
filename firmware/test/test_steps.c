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
extern const char *mock_sm_get_fault_line(void);
extern bool mock_sm_fail_save;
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
    /* a word outside the limits is no memory, in both layouts */
    for (int layout = 0; layout < 2; layout++) {
        const uint32_t good = layout ? 3u << 30 | (uint32_t)COOK_END_M2 << 25 | 7u << 22 : 5u << 29 | 10u << 24;
        TEST_ASSERT_TRUE(cook_memory_unpack(good | 300u, &r) && cook_memory_unpack(good | COOK_TIMER_MAX_MIN << 9 | 1u, &r));
        TEST_ASSERT_FALSE(cook_memory_unpack(good | 301u, &r) || cook_memory_unpack(good | 511u, &r) || cook_memory_unpack(good, &r));
        TEST_ASSERT_FALSE(cook_memory_unpack(good | (COOK_TIMER_MAX_MIN + 1u) << 9 | 60u, &r) || cook_memory_unpack(good | 8191u << 9 | 60u, &r));
    }
    for (uint32_t sp = 0; sp < 16u; sp++) TEST_ASSERT_EQUAL_INT(sp >= 3u && sp <= 10u, cook_memory_unpack(5u << 29 | sp << 24 | 60u, &r));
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
    TEST_ASSERT_EQUAL_STRING("THEN M5 482F 72 H P", t);
    /* every time, by itself and asking, by the probe and in F: it has its unit and fits */
    for (uint32_t min = 0; min <= COOK_TIMER_MAX_MIN; min++)
        for (int ask = 0; ask < 2; ask++) {
            cook_settings_t next = {.target_c = 250.0f, .timer_min = min, .end = COOK_END_M5, .speed = (uint8_t)(9 + ask), .by_probe = true};
            slot[4] = cook_memory_pack(&next);
            s.speed = 9;
            cook_menu_text(&m, &s, t, sizeof t);
            TEST_ASSERT_TRUE(strlen(t) <= 21u && !strncmp(t, ask ? "M5 ASKS 482F" : "THEN M5 482F", 12));
            TEST_ASSERT_TRUE(strchr(t, ':') == NULL && (min == 0u || strstr(t, " MIN") != NULL || strchr(t + 12, 'H') != NULL));
            m.field = COOK_FIELD_MEMORY;
            m.slot = 5;
            m.full = true;
            for (int k = 0; k < 2; k++) {
                m.found = next;
                m.found.end = k ? COOK_END_M5 : COOK_END_STOP;
                cook_menu_text(&m, &s, t, sizeof t);
                TEST_ASSERT_TRUE(strlen(t) <= 21u && strchr(t, ':') == NULL);
            }
            m.field = COOK_FIELD_END;
        }
    static const struct { uint32_t min; const char *is; } T[] = {{0, "THEN M5 100C"}, {1, "THEN M5 100C 1 MIN"}, {59, "THEN M5 100C 59 MIN"},
        {60, "THEN M5 100C 1 H"}, {90, "THEN M5 100C 1H30"}, {65, "THEN M5 100C 1H05"}, {360, "THEN M5 100C 6 H"}, {4319, "THEN M5 100C 71H59"}};
    m.prefs = 0u;
    cook_settings_t from = S(100, 5, COOK_END_M5);
    for (unsigned k = 0; k < sizeof T / sizeof *T; k++) {
        cook_settings_t next = S(100, T[k].min, COOK_END_STOP);
        slot[4] = cook_memory_pack(&next);
        cook_menu_text(&m, &from, t, sizeof t);
        TEST_ASSERT_EQUAL_STRING(T[k].is, t);
    }
    from.target_c = 99.0f; /* hotter */
    cook_menu_text(&m, &from, t, sizeof t);
    TEST_ASSERT_EQUAL_STRING("M5 ASKS 100C 71H59", t);
    from = S(100, 0, COOK_END_M5); /* no time: it waits for the person, whichever way it goes */
    cook_menu_text(&m, &from, t, sizeof t);
    TEST_ASSERT_EQUAL_STRING("M5 ASKS 100C 71H59", t);
    m.showing = true;
    TEST_ASSERT_TRUE(cook_menu_asks(&m, &from));
    cook_waits_text(&from, t, sizeof t);
    TEST_ASSERT_EQUAL_STRING("M5 WAITS FOR START", t);
    from.timer_min = 1u;
    TEST_ASSERT_FALSE(cook_menu_asks(&m, &from));
    cook_low_text(65.0f, true, t, sizeof t);
    TEST_ASSERT_EQUAL_STRING("KEEP WARM 149 F", t);
    m.prefs = COOK_PREF_F;
    s.speed = 10;
    m.field = COOK_FIELD_MEMORY;
    m.slot = 5;
    m.full = true;
    m.found = s;
    cook_menu_text(&m, &s, t, sizeof t);
    TEST_ASSERT_EQUAL_STRING("M5 482F 72 H P>M5", t);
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
    a = S(95, 1, COOK_END_M1); /* faster: a slow first step may never have reached its 95 C */
    b = S(95, 1, COOK_END_STOP);
    a.speed = 3;
    for (b.speed = 3; b.speed <= 10; b.speed++) TEST_ASSERT_EQUAL_INT(b.speed > 3, cook_step_asks(&a, &b));
    b.target_c = 40;
    b.speed = 4;
    TEST_ASSERT_TRUE(cook_step_asks(&a, &b));
    a.speed = 10;
    TEST_ASSERT_FALSE(cook_step_asks(&a, &b));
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
    SAYS("M2 SAVED, TIMER ON");
    ticks(600);
    knob(42);
    SAYS("SET 85 C");
    back(1);
    knob(-1);
    back(1);
    knob(4);
    SAYS("THEN M1: EMPTY");
    knob(1);
    SAYS("THEN M2 43C 3 MIN");
    ticks(300);
    SAYS("THEN M2 43C 3 MIN"); /* it goes on by itself: nothing about START */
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

/* A save that fails is said, and no step goes there. */
static void test_a_save_that_fails(void)
{
    ready();
    clear_slots();
    dial(S(60, 1, COOK_END_STOP));
    ticks(200); /* all slots read */
    back(6);
    knob(2);
    SAYS("M2 EMPTY: HOLD BACK");
    mock_sm_fail_save = true;
    hold_back(200);
    mock_sm_fail_save = false;
    SAYS("M2 NOT SAVED");
    ticks(600);
    sm_get_context()->timer_end = COOK_END_M2;
    back(3);
    SAYS("THEN M2: EMPTY");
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
            TEST_ASSERT_EQUAL_FLOAT(60.0f, sm_get_context()->warm_c); /* under keep warm already: it stays there */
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
    SAYS("M1 ASKS 95C");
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
    watch(59000);
    TARGET(80.0f);
    TEST_ASSERT_FALSE(sm_get_context()->keep_warm);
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

/* A step up that the stage cannot reach (too much in the pot): the cook ends after 45 min, as while heating up. Its timer never runs, or food that
 * it was to make safe would look done. */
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
    STATE(STATE_HEATING);
    for (int i = 0; i < 2 * 6000 && state_machine_get_state() == STATE_HEATING; i++) {
        TEST_ASSERT_TRUE(strstr(words(), " LEFT") == NULL);
        cook(1);
    }
    TEST_ASSERT_EQUAL_INT(FAULT_THERMAL_RUNAWAY, state_machine_get_fault());
    TEST_ASSERT_EQUAL_STRING("TARGET NOT REACHED", mock_sm_get_fault_line());
    TEST_ASSERT_EQUAL_UINT32(0u, mock_sm_get_power_level());
}
/* The same by the probe: far off after 45 min ends it. Within 10 K, as water that boils lower or a probe that reads low, its timer runs. */
static void test_a_probe_that_never_gets_there(void)
{
    for (int k = 0; k < 2; k++) {
        ready();
        clear_slots();
        cook_settings_t a = S(50, 1, COOK_END_M1), b = S(90, 2, COOK_END_STOP);
        a.by_probe = b.by_probe = true;
        keep(1, b);
        ready();
        cook(1);
        begin(a);
        for (int i = 0; i < 400000 && strcmp(words(), "PRESS START FOR 90 C"); i++) watch(1);
        watch(200);
        s_top = 90.0f;
        press(BUTTON_START);
        cook(5);
        TARGET(90.0f);
        int t = 0;
        for (; t < 46 * 6000 && state_machine_get_state() == STATE_HEATING && sm_get_context()->cooking_time_ms == 120000u; t++) {
            /* the food rises, as the probe loop wants to see, and then stays where it is */
            const float to = k ? 83.0f : 76.0f;
            const float at = 50.0f + (float)t / 6000.0f;
            s_pan.t_water = fminf(s_pan.t_water, to);
            s_probe_c = fminf(at, to);
            mock_sm_set_food_probe(true, s_probe_c);
            tick();
        }
        if (state_machine_get_state() != STATE_HEATING) printf("probe step, %d: %s after %.1f min\n", k, mock_sm_get_last_display_message(), t / 6000.0);
        if (k) TEST_ASSERT_TRUE(t >= 45 * 6000 - 100 && state_machine_get_state() == STATE_HEATING && sm_get_context()->cooking_time_ms < 120000u);
        else TEST_ASSERT_TRUE(state_machine_get_state() != STATE_HEATING && t <= 45 * 6000 && mock_sm_get_power_level() == 0u);
    }
}

/* Slow, then fast at the same target: a pot that never got there. Nothing changes until a START. Finding 1 of the review of 2026-12-29. */
static void test_a_faster_step_asks(void)
{
    ready();
    clear_slots();
    keep(1, S(60, 1, COOK_END_STOP)); /* speed 10 */
    cook_settings_t slow = S(60, 1, COOK_END_M1);
    slow.speed = 5;
    begin(slow);
    TEST_ASSERT_EQUAL_UINT32(5u, sm_get_context()->intensity_level);
    watch_until_timer_is(500u, 200000);
    for (int i = 0; i < 12000; i++) {
        watch(1);
        TEST_ASSERT_EQUAL_UINT32(5u, sm_get_context()->intensity_level);
        TEST_ASSERT_TRUE(mock_sm_get_power_level() <= 50u);
    }
    SAYS("PRESS START FOR 60 C");
    press(BUTTON_START);
    watch(5);
    TEST_ASSERT_EQUAL_UINT32(10u, sm_get_context()->intensity_level);
    /* and a slower one goes on by itself, at its own speed */
    ready();
    clear_slots();
    cook_settings_t next = S(60, 1, COOK_END_STOP);
    next.speed = 4;
    keep(1, next);
    begin(S(60, 1, COOK_END_M1));
    watch(6300);
    TEST_ASSERT_EQUAL_UINT32(4u, sm_get_context()->intensity_level);
    TEST_ASSERT_TRUE(sm_get_context()->timer_end == COOK_END_STOP);
}

/* Nobody answers: ten minutes at the old target, then keep warm. It says so, in turn with the question; the 4 h still end it; START still goes on. */
static void test_nobody_answers(void)
{
    for (int k = 0; k < 3; k++) {
        ready();
        clear_slots();
        keep(1, S(95, 1, COOK_END_STOP));
        begin(S(85, 1, COOK_END_M1));
        watch_until_timer_is(500u, 200000);
        watch(60); /* the question comes in here */
        const uint32_t b = mock_sm_get_buzzer_beeps();
        if (k == 2) { /* somebody plays with the menu, for ever: it falls all the same */
            for (int i = 0; i < 59; i++) { back(3); watch(960); }
            watch(1500);
        } else {
            for (int i = 0; i < 59500; i++) { watch(1); TEST_ASSERT_FALSE(sm_get_context()->keep_warm); }
            watch(600);
        }
        TEST_ASSERT_TRUE(sm_get_context()->keep_warm && mock_sm_get_buzzer_beeps() > b);
        TEST_ASSERT_EQUAL_FLOAT(65.0f, sm_get_context()->warm_c);
        int ask = 0, warm = 0, other = 0;
        if (k == 2) watch(600);
        for (int i = 0; i < 4000; i++) {
            watch(1);
            if (!strcmp(words(), "PRESS START FOR 95 C")) ask++;
            else if (!strcmp(words(), "KEEP WARM 65 C")) warm++;
            else other++;
        }
        TEST_ASSERT_TRUE(ask > 1500 && warm > 1500 && other == 0);
        TEST_ASSERT_TRUE(mock_sm_get_power_level() == 0u); /* on its way down */
        if (k == 0) {
            knob(30); /* it can be turned down, not up */
            TEST_ASSERT_EQUAL_FLOAT(65.0f, sm_get_context()->warm_c);
            watch(700);
            int here = 0, start = 0; /* before the 4 h are over it asks for a person too, in turn with the step's question */
            for (int i = 0; i < 5 * 360000 && state_machine_get_state() == STATE_HEATING; i++) {
                watch(1);
                if (!strcmp(words(), "TURN KNOB, THEN BACK")) here++;
                else if (here > 0) start += !strcmp(words(), "PRESS START FOR 95 C");
                TEST_ASSERT_TRUE(sm_get_context()->warm_c <= 65.0f && sm_get_context()->keep_warm);
            }
            TEST_ASSERT_TRUE(state_machine_get_state() != STATE_HEATING);
            TEST_ASSERT_EQUAL_INT(FAULT_NONE, state_machine_get_fault());
            TEST_ASSERT_TRUE(here > 12000 && here < 25000 && start > 6000);
            continue;
        }
        cool_pot(66.0f);
        watch(6000);
        s_top = 95.0f;
        press(BUTTON_START);
        cook(5);
        TARGET(95.0f);
        TEST_ASSERT_FALSE(sm_get_context()->keep_warm);
        SAYS("HEATING TO 95 C");
        /* If it gets there is the empty-pan guard's to say: after a long wait it may keep the power low, and then the 45 min end the cook
         * (OPEN.md R27). The knob in a plain cook does no better. */
        for (int i = 0; i < 300000 && state_machine_get_state() == STATE_HEATING; i++) watch(1);
        TEST_ASSERT_TRUE(state_machine_get_state() != STATE_HEATING);
    }
}

/* At the question another ending is chosen: the timer is over, so it is due. The knob passes others on its way; the one that stays counts, when
 * the setting leaves the screen. After the fall to keep warm nothing brings the old heat back. */
static void end_chosen(cook_end_t e, uint32_t timer_min, bool fell)
{
    ready();
    clear_slots();
    keep(1, S(95, 1, COOK_END_STOP));
    begin(S(85, timer_min, COOK_END_M1));
    for (int i = 0; i < 200000 && strcmp(words(), "PRESS START FOR 95 C"); i++) watch(1);
    watch(fell ? 60200 : 300);
    TEST_ASSERT_EQUAL_INT(fell, sm_get_context()->keep_warm);
    back(3);
    knob(-(int)(COOK_END_M1 - e));
    TEST_ASSERT_TRUE(sm_get_context()->timer_end == e);
    STATE(STATE_HEATING);
    watch(300); /* the setting still shows */
    TEST_ASSERT_TRUE(cook_menu_showing(&sm_get_context()->menu) && state_machine_get_state() == STATE_HEATING);
    watch(600);
}
static void test_another_ending_at_the_question(void)
{
    for (uint32_t min = 0; min < 2; min++)
        for (int fell = 0; fell < 2; fell++) {
            end_chosen(COOK_END_STOP, min, fell);
            TEST_ASSERT_TRUE(state_machine_get_state() != STATE_HEATING && mock_sm_get_power_level() == 0u);
            TEST_ASSERT_EQUAL_INT(FAULT_NONE, state_machine_get_fault());
            end_chosen(COOK_END_KEEP_WARM, min, fell);
            STATE(STATE_HEATING);
            TEST_ASSERT_TRUE(sm_get_context()->keep_warm);
            TEST_ASSERT_EQUAL_FLOAT(65.0f, sm_get_context()->warm_c);
            SAYS("KEEP WARM");
            end_chosen(COOK_END_CONTINUE, min, fell);
            STATE(STATE_HEATING);
            TEST_ASSERT_EQUAL_INT(fell, sm_get_context()->keep_warm);
            TEST_ASSERT_FALSE(sm_get_context()->cooking_timer_enabled);
            TARGET(85.0f);
            watch(70000); /* it was answered: no ten minutes any more */
            TEST_ASSERT_EQUAL_INT(fell, sm_get_context()->keep_warm);
            end_chosen(COOK_END_REPEAT, min, fell);
            STATE(STATE_HEATING);
            TEST_ASSERT_EQUAL_INT(fell, sm_get_context()->keep_warm);
            TEST_ASSERT_EQUAL_INT(!fell && min > 0u, sm_get_context()->cooking_timer_enabled);
        }
    /* looked at only: a cook without a timer, the knob to M1 and back to STOP before any question stood there. It cooks on */
    ready();
    clear_slots();
    keep(1, S(95, 1, COOK_END_STOP));
    begin(S(85, 0, COOK_END_STOP));
    back(3);
    knob(4);
    TEST_ASSERT_TRUE(sm_get_context()->timer_end == COOK_END_M1);
    knob(-4);
    watch(2000);
    STATE(STATE_HEATING);
    /* a timer set by hand at the question runs, and its own end counts; taken away again, the cook goes on */
    end_chosen(COOK_END_M1, 1u, false);
    SAYS("PRESS START FOR 95 C");
    back(2);
    knob(1);
    TEST_ASSERT_TRUE(sm_get_context()->cooking_timer_enabled);
    knob(-2);
    TEST_ASSERT_FALSE(sm_get_context()->cooking_timer_enabled);
    back(1);
    knob(-4);
    watch(600);
    STATE(STATE_HEATING);
    TEST_ASSERT_FALSE(sm_get_context()->keep_warm);
    /* and while it runs the ten minutes of the question are over: no fall, and the question again at its end, for ten new ones */
    end_chosen(COOK_END_M1, 1u, false);
    back(2);
    knob(12);
    TEST_ASSERT_TRUE(sm_get_context()->timer_set_ms >= 11u * 60000u && sm_get_context()->cooking_timer_enabled);
    watch(64000);
    TEST_ASSERT_TRUE(!sm_get_context()->keep_warm && sm_get_context()->cooking_timer_enabled);
    TARGET(85.0f);
    for (int i = 0; i < 100000 && sm_get_context()->cooking_timer_enabled; i++) watch(1);
    watch(59000);
    TEST_ASSERT_FALSE(sm_get_context()->keep_warm);
    watch(1500);
    TEST_ASSERT_TRUE(sm_get_context()->keep_warm);
    /* kept warm because the cook chose it: a memory chosen now is no step, START or not */
    end_chosen(COOK_END_KEEP_WARM, 1u, false);
    back(3);
    knob((int)(COOK_END_M1 - COOK_END_KEEP_WARM));
    TEST_ASSERT_TRUE(sm_get_context()->timer_end == COOK_END_M1);
    watch(700);
    SAYS("KEEP WARM");
    press(BUTTON_START);
    watch(100);
    TEST_ASSERT_TRUE(sm_get_context()->keep_warm);
    TARGET(85.0f);
    /* the menu open on the ending while the timer runs out: the question never showed, and STOP still ends it */
    ready();
    keep(1, S(95, 1, COOK_END_STOP));
    begin(S(60, 1, COOK_END_M1));
    watch_until_timer_is(600u, 200000);
    back(3);
    knob(-1);
    knob(1);
    watch(100);
    TEST_ASSERT_FALSE(sm_get_context()->cooking_timer_enabled);
    knob(-4);
    watch(900);
    TEST_ASSERT_TRUE(state_machine_get_state() != STATE_HEATING);
}

/* What the first step's screen says before START: this one will stop and wait. */
static void test_the_entry_says_that_it_waits(void)
{
    ready();
    clear_slots();
    keep(1, S(95, 10, COOK_END_STOP));
    dial(S(60, 10, COOK_END_CONTINUE));
    ticks(20);
    back(3);
    knob(2);
    SAYS("M1 ASKS 95C 10 MIN");
    ticks(150);
    SAYS("M1 ASKS 95C 10 MIN");
    ticks(80);
    SAYS("M1 WAITS FOR START");
    ticks(400);
    TEST_ASSERT_TRUE(!strncmp(words(), "READY", 5));
}

/* Pan, probe, pan, probe: the 4 h beyond the timers are one sum. Before, 10 h by the pan lent the probe 10 h more. Review, finding 2. */
static void test_the_probes_four_hours(void)
{
    ready();
    clear_slots();
    cook_settings_t p = S(50, 1, COOK_END_M2);
    p.by_probe = true;
    keep(1, p);
    keep(2, S(50, 1, COOK_END_M1));
    ready();
    cook(1);
    begin(S(50, 600, COOK_END_M1));
    probe_loop_t *q = &sm_get_context()->probe;
    sm_get_context()->cooking_time_ms = 500u; /* its ten hours are over */
    uint32_t sum = 0;
    for (int leg = 0; leg < 6 && state_machine_get_state() == STATE_HEATING; leg++) {
        for (int i = 0; i < 100000 && strncmp(words(), "PRESS START", 11) && state_machine_get_state() == STATE_HEATING; i++) cook(1);
        cook(200);
        press(BUTTON_START);
        cook(5);
        TEST_ASSERT_EQUAL_INT(leg % 2 == 0, sm_get_context()->use_probe);
        TEST_ASSERT_TRUE(!sm_get_context()->use_probe || q->timer_ms == 60000u); /* its own minute, never the pan's ten hours */
        TEST_ASSERT_TRUE(q->used_ms >= sum);
        sum = q->used_ms;
        if (leg % 2) TEST_ASSERT_TRUE(sum > 0u);
    }
    /* what is left is all it gets */
    TEST_ASSERT_TRUE(sum > 0u && sm_get_context()->use_probe == false);
    q->used_ms = 4u * 3600000u - 100000u;
    for (int i = 0; i < 100000 && strncmp(words(), "PRESS START", 11); i++) cook(1);
    cook(200);
    press(BUTTON_START);
    int t = 0;
    for (; t < 60000 && state_machine_get_state() == STATE_HEATING; t++) cook(1);
    TEST_ASSERT_TRUE(t > 15000 && t < 16500); /* 100 s, and the timer's minute */
    ready(); /* the next cook has its own */
    cook(1);
    cook_settings_t n = S(50, 3, COOK_END_STOP);
    n.by_probe = true;
    begin(n);
    TEST_ASSERT_TRUE(q->used_ms == 0u);
}

/* What the review planted and no test saw. */
static void test_a_program_uses_its_copy(void)
{
    ready();
    clear_slots();
    keep(1, S(50, 1, COOK_END_STOP));
    begin(S(60, 1, COOK_END_M1));
    keep(1, S(55, 7, COOK_END_CONTINUE)); /* another hand on the memory during the cook */
    watch(6300);
    TARGET(50.0f);
    TEST_ASSERT_TRUE(sm_get_context()->timer_end == COOK_END_STOP);
    /* a START under a notice is no answer, though the question stood there */
    ready();
    clear_slots();
    keep(1, S(95, 1, COOK_END_STOP));
    begin(S(60, 1, COOK_END_M1));
    watch(6500);
    SAYS("PRESS START FOR 95 C");
    state_handlers_notice("LOW HEAT: SEE WATER");
    watch(200);
    press(BUTTON_START);
    watch(20);
    TARGET(60.0f);
    watch(700);
    SAYS("PRESS START FOR 95 C");
    /* the time counted up begins anew with a step that has none */
    ready();
    clear_slots();
    keep(1, S(60, 0, COOK_END_STOP));
    begin(S(60, 3, COOK_END_M1));
    watch(18200);
    TEST_ASSERT_TRUE(sm_get_context()->timer_end == COOK_END_STOP && !sm_get_context()->cooking_timer_enabled);
    watch(4000);
    SAYS("HEATING");
    watch(2600);
    TEST_ASSERT_TRUE(!strncmp(words(), "0:01:", 5) && strstr(words(), " COOKING") != NULL);
    ready();
    clear_slots();
    keep(1, S(95, 1, COOK_END_STOP));
    begin(S(60, 1, COOK_END_M1));
    watch(6500);
    SAYS("PRESS START FOR 95 C");
    /* STOP there; the next cook has the same first step and is not asked before its own time */
    watch(700);
    SAYS("PRESS START FOR 95 C");
    press(BUTTON_STOP);
    for (int i = 0; i < 400000 && state_machine_get_state() != STATE_IDLE; i++) tick();
    begin(S(60, 2, COOK_END_M1));
    watch(700);
    press(BUTTON_START);
    watch(5);
    TARGET(60.0f);
    TEST_ASSERT_TRUE(sm_get_context()->cooking_timer_enabled);
    /* STOP at the question again, then a plain cook: the question of the last one does not end it */
    watch(13000);
    SAYS("PRESS START FOR 95 C");
    press(BUTTON_STOP);
    for (int i = 0; i < 400000 && state_machine_get_state() != STATE_IDLE; i++) tick();
    begin(S(60, 0, COOK_END_STOP));
    watch(2000);
    STATE(STATE_HEATING);
    TEST_ASSERT_FALSE(sm_get_context()->keep_warm);
    /* a way down that never comes to its end: the 4 h end it, although a timer is set */
    ready();
    clear_slots();
    keep(1, S(45, 5, COOK_END_STOP));
    begin(S(60, 1, COOK_END_M1));
    watch(6200);
    SAYS("COOLING TO 45 C");
    int t = 0;
    for (; t < 5 * 360000 && state_machine_get_state() == STATE_HEATING; t++) { cool_pot(60.0f); watch(1); }
    TEST_ASSERT_TRUE(t > 3 * 360000 && t < 4 * 360000 + 6000);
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

/* In the last 10 minutes of the 4 h a program's own question is still seen and answered: with BACK wet, and what is wrong with START is said, wherever
 * the turns begin. */
extern void mock_sm_set_panel_words(const char *w);
static int seconds_of(const char *what, int n)
{
    int k = 0;
    for (int i = 0; i < n * 100; i++) { cook(1); k += !strcmp(words(), what); }
    return k / 100;
}
static void test_a_program_in_the_last_ten_minutes(void)
{
    for (int k = 0; k < 6; k++) {
        ready();
        clear_slots();
        keep(1, S(95, 10, COOK_END_STOP));
        ready();
        cook(k * 100);
        begin(S(80, 30, COOK_END_M1));
        for (int i = 0; i < 5 * 360000 && strcmp(words(), "TURN KNOB, THEN BACK") != 0; i++) cook(1); /* the 4 h count from the step's own question */
        STATE(STATE_HEATING);
        mock_sm_set_panel_words("START IS HELD OR WET");
        TEST_ASSERT_TRUE(seconds_of("START IS HELD OR WET", 60) >= 8);
        TEST_ASSERT_TRUE(seconds_of("TURN KNOB, THEN BACK", 60) >= 15);
        mock_sm_set_panel_words(NULL);
        for (int i = 0; i < 6; i++) { mock_sm_press_button(BUTTON_BACK); cook(20); mock_sm_release_button(BUTTON_BACK); cook(400); } /* water */
        TEST_ASSERT_TRUE(seconds_of("BACK IS WET: WIPE IT", 60) >= 25);
        TEST_ASSERT_TRUE(seconds_of("PRESS START FOR 95 C", 60) >= 12);
        TEST_ASSERT_EQUAL_FLOAT(80.0f, sm_get_context()->target_temperature);
        cook(k * 200);
        press(BUTTON_START);
        cook(100);
        TEST_ASSERT_EQUAL_FLOAT(95.0f, sm_get_context()->target_temperature);
        STATE(STATE_HEATING);
    }
}

/* A program that goes round is a REPEAT: after 4 h it is over, unless somebody answers. One that ends is left alone. */
static void test_a_program_that_goes_round_ends(void)
{
    for (int k = 0; k < 3; k++) {
        ready();
        clear_slots();
        s_pan.water_kg = 2.0f;
        keep(1, S(80, 50, k == 1 ? COOK_END_M2 : COOK_END_M1));
        for (unsigned n = 2; n <= 5; n++) keep(n, S(80, 50, n < 5 ? (cook_end_t)(COOK_END_M1 + n) : COOK_END_STOP));
        begin(S(80, 50, COOK_END_M1));
        watch(4 * 360000 - 150000); /* the 4 h run from the START */
        STATE(STATE_HEATING);
        for (int i = 0, said = 0; i < 156000; i++) {
            watch(1);
            if (!strcmp(words(), "TURN KNOB, THEN BACK") && ++said == 6000 && k == 2) {
                mock_sm_press_button(BUTTON_TEMP_DOWN); watch(1); mock_sm_release_button(BUTTON_TEMP_DOWN); watch(40);
                mock_sm_press_button(BUTTON_BACK); watch(20); mock_sm_release_button(BUTTON_BACK); watch(30);
            }
            TEST_ASSERT_TRUE(k != 1 || said == 0);
        }
        if (k == 0) TEST_ASSERT_TRUE(state_machine_get_state() != STATE_HEATING);
        else if (k == 2) STATE(STATE_HEATING);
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
    RUN_TEST(test_a_save_that_fails);
    RUN_TEST(test_a_step_up_asks);
    RUN_TEST(test_a_start_too_early_is_none);
    RUN_TEST(test_a_question_that_is_covered);
    RUN_TEST(test_a_step_without_a_time_waits);
    RUN_TEST(test_what_cannot_start);
    RUN_TEST(test_a_start_at_once);
    RUN_TEST(test_a_heat_that_never_comes);
    RUN_TEST(test_a_probe_that_never_gets_there);
    RUN_TEST(test_a_faster_step_asks);
    RUN_TEST(test_nobody_answers);
    RUN_TEST(test_another_ending_at_the_question);
    RUN_TEST(test_the_entry_says_that_it_waits);
    RUN_TEST(test_the_probes_four_hours);
    RUN_TEST(test_a_program_uses_its_copy);
    RUN_TEST(test_a_new_cook_starts_clean);
    RUN_TEST(test_a_long_program_by_the_probe);
    RUN_TEST(test_a_program_in_the_last_ten_minutes);
    RUN_TEST(test_a_program_that_goes_round_ends);
    RUN_TEST(test_nothing_goes_on_after_a_fault);
    RUN_TEST(test_a_step_by_the_probe);
    RUN_TEST(test_limits_and_flash);
    RUN_TEST(test_nobody_there);
    return UnityEnd();
}
